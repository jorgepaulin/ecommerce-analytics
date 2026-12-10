"""Optimización prescriptiva de inventario.

2A. Política (s, Q) por categoría con simulación Monte Carlo: cuándo pedir (punto de reorden s) y cuánto (Q).
2B. Reparto de un presupuesto de compra mensual entre categorías con programación lineal estocástica.
"""
import duckdb
import numpy as np
import pandas as pd
from scipy import sparse
from scipy.optimize import linprog
from scipy.stats import norm

from src.config import DATA_PROCESSED, load_assumptions


# ---------------------------------------------------------------- insumos
def load_inputs(a: dict | None = None) -> pd.DataFrame:
    """Una fila por categoría: precio, margen, costo, volumen, demanda semanal pronosticada y su incertidumbre."""
    a = a or load_assumptions()
    fc = pd.read_csv(DATA_PROCESSED / "forecast_weekly.csv")
    demand = fc.groupby("category").agg(mu_week=("forecast_units", "mean"), sd_week=("error_sd", "first"))
    p = lambda t: (DATA_PROCESSED / f"{t}.parquet").as_posix()
    prod = duckdb.connect().sql(f"""
        SELECT i.category, AVG(i.price) AS price, MEDIAN(d.volume_m3) AS volume_m3
        FROM '{p("fct_order_items")}' i JOIN '{p("dim_product")}' d USING (product_id)
        WHERE NOT i.is_canceled AND i.purchase_date >= DATE '2018-01-01'
        GROUP BY 1
    """).df().set_index("category")
    df = demand.join(prod)
    margins = a["margen_bruto"]["por_categoria"] or {}
    df["margin"] = [margins.get(c, a["margen_bruto"]["default"]) for c in df.index]
    df["unit_cost"] = df["price"] * (1 - df["margin"])
    df["unit_margin"] = df["price"] * df["margin"]
    df["holding_week"] = df["unit_cost"] * a["inventario"]["costo_anual_mantener"] / 52
    return df.sort_values("mu_week", ascending=False)


# ---------------------------------------------------------------- 2A. Monte Carlo (s, Q)
def simulate_policy(mu, sd, s, Q, unit_margin, holding_week, order_cost, lead_time=2,
                    weeks=52, n=2000, seed=42):
    """Simula `n` años de 52 semanas con demanda Normal(mu, sd) truncada en 0 y ventas perdidas.
    Política: al cierre de cada semana, si la posición de inventario (a mano + en camino) <= s, se piden Q unidades,
    que llegan `lead_time` semanas después. Devuelve promedios por año."""
    rng = np.random.default_rng(seed)
    demand = np.maximum(rng.normal(mu, sd, size=(n, weeks)), 0).round()
    on_hand = np.full(n, s + Q / 2)           # arranque en un nivel típico
    pipeline = np.zeros((n, lead_time + 1))   # pedidos por llegar, por semanas restantes
    sold_total = np.zeros(n); demand_total = demand.sum(axis=1)
    inv_total = np.zeros(n); orders = np.zeros(n)
    for t in range(weeks):
        on_hand += pipeline[:, 0]
        pipeline = np.roll(pipeline, -1, axis=1); pipeline[:, -1] = 0
        sold = np.minimum(on_hand, demand[:, t])
        on_hand -= sold
        sold_total += sold; inv_total += on_hand
        position = on_hand + pipeline.sum(axis=1)
        place = position <= s
        pipeline[place, lead_time - 1] += Q
        orders += place
    profit = unit_margin * sold_total - holding_week * inv_total - order_cost * orders
    return {"profit": profit.mean(), "profit_p5": np.percentile(profit, 5),
            "fill_rate": sold_total.sum() / demand_total.sum(),
            "avg_inventory": inv_total.mean() / weeks, "orders_per_year": orders.mean()}


def classic_policy(mu, sd, holding_week, order_cost, lead_time=2, service=0.95):
    """Referencia de libro de texto: EOQ y punto de reorden con stock de seguridad."""
    annual = mu * 52
    eoq = np.sqrt(2 * annual * order_cost / (holding_week * 52))
    s = mu * lead_time + norm.ppf(service) * sd * np.sqrt(lead_time)
    return round(s), round(eoq)


def optimize_policies(inputs: pd.DataFrame, a: dict | None = None, n: int = 2000, grid: int = 12) -> pd.DataFrame:
    a = a or load_assumptions()
    L = a["inventario"]["lead_time_semanas"]; K = a["inventario"]["costo_fijo_por_pedido"]
    svc = a["inventario"]["nivel_servicio_objetivo"]
    rows = []
    for cat, r in inputs.iterrows():
        s_classic, q_classic = classic_policy(r.mu_week, r.sd_week, r.holding_week, K, L, svc)
        s_grid = np.linspace(r.mu_week * L, r.mu_week * L + 3 * r.sd_week * np.sqrt(L), grid).round()
        q_grid = np.linspace(0.5 * r.mu_week, 6 * r.mu_week, grid).round()
        best = None
        for s in s_grid:
            for Q in q_grid:
                res = simulate_policy(r.mu_week, r.sd_week, s, Q, r.unit_margin, r.holding_week, K, L, n=n)
                if best is None or res["profit"] > best[2]["profit"]:
                    best = (s, Q, res)
        classic = simulate_policy(r.mu_week, r.sd_week, s_classic, q_classic, r.unit_margin, r.holding_week, K, L, n=n)
        s, Q, res = best
        rows.append({"category": cat, "s_opt": int(s), "Q_opt": int(Q),
                     "fill_rate_opt": res["fill_rate"], "profit_opt": res["profit"],
                     "avg_inv_value_opt": res["avg_inventory"] * r.unit_cost,
                     "s_classic": s_classic, "Q_classic": q_classic,
                     "fill_rate_classic": classic["fill_rate"], "profit_classic": classic["profit"]})
    return pd.DataFrame(rows).set_index("category")


# ---------------------------------------------------------------- 2B. LP de presupuesto
def budget_lp(inputs: pd.DataFrame, budget: float, volume_m3: float, weeks: int = 4,
              n_scen: int = 300, holding_rate_year: float = 0.22, seed: int = 7):
    """Programa lineal estocástico (aproximación por escenarios), resuelto con HiGHS (scipy).
    Variables: x_c unidades a comprar por categoría; y_cs unidades vendidas en el escenario s.
    max  (1/S) Σ_s Σ_c margen_c · y_cs  −  Σ_c costo_mantener_c · x_c
    s.a. y_cs ≤ x_c,  0 ≤ y_cs ≤ demanda_cs,  Σ costo_c · x_c ≤ presupuesto,  Σ volumen_c · x_c ≤ bodega.
    Devuelve la asignación, el margen esperado, los precios sombra (BRL de margen por unidad extra de recurso)
    y el estado del solver."""
    rng = np.random.default_rng(seed)
    cats = list(inputs.index); C, S = len(cats), n_scen
    D = np.vstack([np.maximum(rng.normal(inputs.loc[c, "mu_week"] * weeks,
                                         inputs.loc[c, "sd_week"] * np.sqrt(weeks), S), 0) for c in cats])
    margin = inputs["unit_margin"].values
    cost = inputs["unit_cost"].values
    vol = inputs["volume_m3"].fillna(0).values
    hold = cost * holding_rate_year * weeks / 52

    # vector de variables: [x_0..x_{C-1}, y_00..y_0(S-1), y_10, ...]
    obj = np.concatenate([hold, -(np.repeat(margin, S) / S)])         # linprog minimiza
    rows, cols, vals = [], [], []
    for c in range(C):                                                 # y_cs - x_c <= 0
        for s_ in range(S):
            r = c * S + s_
            rows += [r, r]; cols += [c, C + c * S + s_]; vals += [-1.0, 1.0]
    A_link = sparse.csr_matrix((vals, (rows, cols)), shape=(C * S, C + C * S))
    A_res = sparse.csr_matrix(np.vstack([np.concatenate([cost, np.zeros(C * S)]),
                                         np.concatenate([vol, np.zeros(C * S)])]))
    A_ub = sparse.vstack([A_link, A_res]).tocsr()
    b_ub = np.concatenate([np.zeros(C * S), [budget, volume_m3]])
    bounds = [(0, None)] * C + [(0, d) for d in D.ravel()]
    res = linprog(obj, A_ub=A_ub, b_ub=b_ub, bounds=bounds, method="highs")

    x = res.x[:C]; y = res.x[C:].reshape(C, S)
    alloc = pd.DataFrame({"units": x, "expected_demand": D.mean(axis=1)}, index=cats)
    alloc["coverage"] = alloc["units"] / alloc["expected_demand"]
    alloc["spend"] = alloc["units"] * cost
    alloc["volume_m3"] = alloc["units"] * vol
    alloc["exp_margin"] = y.mean(axis=1) * margin
    duals = {"budget": -res.ineqlin.marginals[-2], "warehouse": -res.ineqlin.marginals[-1]}
    return alloc, -res.fun, duals, res.message


def evaluate_allocation(inputs: pd.DataFrame, units: pd.Series, weeks: int = 4, n_scen: int = 5000,
                        holding_rate_year: float = 0.22, seed: int = 99) -> float:
    """Margen esperado de cualquier asignación, evaluado en escenarios nuevos (fuera de muestra)."""
    rng = np.random.default_rng(seed)
    total = 0.0
    for c in inputs.index:
        d = np.maximum(rng.normal(inputs.loc[c, "mu_week"] * weeks, inputs.loc[c, "sd_week"] * np.sqrt(weeks), n_scen), 0)
        sold = np.minimum(units[c], d).mean()
        total += sold * inputs.loc[c, "unit_margin"] - units[c] * inputs.loc[c, "unit_cost"] * holding_rate_year * weeks / 52
    return total


def naive_allocation(inputs: pd.DataFrame, budget: float, volume_m3: float, weeks: int = 4):
    """Lo que haría una PYME sin modelo: repartir el presupuesto en proporción a las ventas esperadas."""
    need = inputs["mu_week"] * weeks
    scale = min(budget / (need * inputs["unit_cost"]).sum(), volume_m3 / (need * inputs["volume_m3"]).sum(), 1)
    return need * scale

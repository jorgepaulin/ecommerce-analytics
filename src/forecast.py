"""Pronóstico de demanda semanal por categoría: datos, modelos y backtesting.

Todos los modelos comparten la misma firma: fit_predict(train: pd.Series, horizon: int) -> np.ndarray
"""
import logging
import warnings

import duckdb
import numpy as np
import pandas as pd

from src.config import DATA_PROCESSED

START_WEEK = "2017-01-02"   # primera semana completa con volumen estable
END_WEEK = "2018-08-13"     # última semana completa (las siguientes están truncadas)
TOP_N = 10

warnings.filterwarnings("ignore")
logging.getLogger("prophet").setLevel(logging.ERROR)
logging.getLogger("cmdstanpy").setLevel(logging.ERROR)


# ---------------------------------------------------------------- datos
def weekly_units(top_n: int = TOP_N) -> pd.DataFrame:
    """Unidades vendidas por semana (lunes) y categoría, formato ancho."""
    con = duckdb.connect()
    df = con.sql(f"""
        WITH items AS (
            SELECT category, CAST(DATE_TRUNC('week', purchase_date) AS DATE) AS week
            FROM '{(DATA_PROCESSED / 'fct_order_items.parquet').as_posix()}'
            WHERE NOT is_canceled
              AND purchase_date >= DATE '{START_WEEK}'
              AND purchase_date <  DATE '{END_WEEK}' + INTERVAL 7 DAY
        ), top AS (
            SELECT category FROM items GROUP BY 1 ORDER BY COUNT(*) DESC LIMIT {top_n}
        )
        SELECT week, category, COUNT(*) AS units
        FROM items JOIN top USING (category)
        GROUP BY 1, 2
    """).df()
    wide = df.pivot(index="week", columns="category", values="units").fillna(0)
    wide.index = pd.DatetimeIndex(wide.index, freq="W-MON")
    return wide[wide.sum().sort_values(ascending=False).index]


# ---------------------------------------------------------------- modelos
def naive(train: pd.Series, horizon: int) -> np.ndarray:
    """Línea base: la próxima semana será igual al promedio de las últimas 4."""
    return np.repeat(train.iloc[-4:].mean(), horizon)


def holt_winters(train: pd.Series, horizon: int) -> np.ndarray:
    """Suavizamiento exponencial con tendencia amortiguada (sin estacionalidad anual: hay < 2 años)."""
    from statsmodels.tsa.holtwinters import ExponentialSmoothing
    model = ExponentialSmoothing(train, trend="add", damped_trend=True).fit()
    return np.clip(model.forecast(horizon).values, 0, None)


def sarima(train: pd.Series, horizon: int) -> np.ndarray:
    """ARIMA(1,1,1) con estacionalidad mensual aproximada (4 semanas)."""
    from statsmodels.tsa.statespace.sarimax import SARIMAX
    model = SARIMAX(train, order=(1, 1, 1), seasonal_order=(1, 0, 0, 4),
                    enforce_stationarity=False, enforce_invertibility=False).fit(disp=False)
    return np.clip(model.forecast(horizon).values, 0, None)


BLACK_FRIDAY = pd.DataFrame({
    "holiday": "black_friday",
    "ds": pd.to_datetime(["2017-11-20", "2018-11-19"]),  # semanas de Black Friday
    "lower_window": 0, "upper_window": 0,
})


def prophet(train: pd.Series, horizon: int) -> np.ndarray:
    """Prophet con Black Friday como evento especial."""
    from prophet import Prophet
    logging.getLogger("cmdstanpy").setLevel(logging.ERROR)
    m = Prophet(weekly_seasonality=False, daily_seasonality=False, yearly_seasonality=False,
                holidays=BLACK_FRIDAY, changepoint_prior_scale=0.1)
    m.fit(pd.DataFrame({"ds": train.index, "y": train.values}))
    future = m.make_future_dataframe(periods=horizon, freq="W-MON")
    return np.clip(m.predict(future)["yhat"].values[-horizon:], 0, None)


def _features(frame: pd.DataFrame) -> pd.DataFrame:
    out = frame.copy()
    for lag in (1, 2, 3, 4, 8):
        out[f"lag_{lag}"] = out.groupby("category")["units"].shift(lag)
    out["roll_4"] = out.groupby("category")["units"].transform(lambda s: s.shift(1).rolling(4).mean())
    out["week_of_year"] = out["week"].dt.isocalendar().week.astype(int)
    out["month"] = out["week"].dt.month
    out["black_friday"] = out["week"].isin(BLACK_FRIDAY["ds"]).astype(int)
    out["cat_code"] = out["category"].astype("category").cat.codes
    return out


FEATURES = ["lag_1", "lag_2", "lag_3", "lag_4", "lag_8", "roll_4",
            "week_of_year", "month", "black_friday", "cat_code"]


def lightgbm_global(train_wide: pd.DataFrame, horizon: int) -> pd.DataFrame:
    """Un solo modelo LightGBM para todas las categorías, pronóstico recursivo semana a semana."""
    import lightgbm as lgb
    long = train_wide.reset_index(names="week").melt(id_vars="week", var_name="category", value_name="units")
    long["category"] = pd.Categorical(long["category"], categories=train_wide.columns)
    feats = _features(long).dropna()
    model = lgb.LGBMRegressor(n_estimators=300, learning_rate=0.05, num_leaves=15,
                              min_child_samples=10, verbose=-1, random_state=42)
    model.fit(feats[FEATURES], feats["units"])

    history = long.copy()
    preds = {}
    for step in range(horizon):
        week = train_wide.index[-1] + pd.Timedelta(weeks=step + 1)
        new = pd.DataFrame({"week": week, "category": train_wide.columns, "units": np.nan})
        new["category"] = pd.Categorical(new["category"], categories=train_wide.columns)
        history = pd.concat([history, new], ignore_index=True)
        f = _features(history)
        mask = history["week"] == week
        yhat = np.clip(model.predict(f.loc[mask, FEATURES]), 0, None)
        history.loc[mask, "units"] = yhat
        preds[week] = yhat
    return pd.DataFrame(preds, index=train_wide.columns).T


SERIES_MODELS = {"Naive (4-week avg)": naive, "Holt-Winters": holt_winters,
                 "SARIMA": sarima, "Prophet": prophet}


# ---------------------------------------------------------------- evaluación
def wape(actual: np.ndarray, pred: np.ndarray) -> float:
    """Error porcentual absoluto ponderado: suma |error| / suma real."""
    return float(np.abs(actual - pred).sum() / np.abs(actual).sum())


def backtest(wide: pd.DataFrame, horizon: int = 8, folds: int = 3) -> pd.DataFrame:
    """Backtesting con origen móvil: entrena con el pasado y predice las siguientes `horizon` semanas."""
    rows = []
    n = len(wide)
    for k in range(folds, 0, -1):
        cut = n - k * horizon
        train, test = wide.iloc[:cut], wide.iloc[cut:cut + horizon]
        for name, fn in SERIES_MODELS.items():
            for cat in wide.columns:
                pred = fn(train[cat], len(test))
                rows.append({"fold": folds - k + 1, "model": name, "category": cat,
                             "actual": test[cat].values, "pred": pred})
        gbm = lightgbm_global(train, len(test))
        for cat in wide.columns:
            rows.append({"fold": folds - k + 1, "model": "LightGBM", "category": cat,
                         "actual": test[cat].values, "pred": gbm[cat].values})
    return pd.DataFrame(rows)


def summarize(results: pd.DataFrame) -> pd.DataFrame:
    """WAPE total por modelo (todas las categorías y folds juntos)."""
    def agg(g):
        a = np.concatenate(g["actual"].values)
        p = np.concatenate(g["pred"].values)
        return pd.Series({"WAPE": wape(a, p), "bias_%": (p.sum() - a.sum()) / a.sum()})
    return results.groupby("model").apply(agg).sort_values("WAPE")


def final_forecast(wide: pd.DataFrame, results: pd.DataFrame, model: str, horizon: int = 8) -> pd.DataFrame:
    """Pronóstico de las próximas semanas con el modelo ganador, más la desviación del error por categoría
    (del backtesting), que la simulación Monte Carlo usa como incertidumbre."""
    fn = SERIES_MODELS.get(model)
    rows = []
    for cat in wide.columns:
        if fn is not None:
            pred = fn(wide[cat], horizon)
        else:
            pred = lightgbm_global(wide, horizon)[cat].values
        g = results[(results["model"] == model) & (results["category"] == cat)]
        err = np.concatenate(g["actual"].values) - np.concatenate(g["pred"].values)
        weeks = pd.date_range(wide.index[-1] + pd.Timedelta(weeks=1), periods=horizon, freq="W-MON")
        for w, p in zip(weeks, pred):
            rows.append({"week": w.date(), "category": cat, "forecast_units": round(float(p), 1),
                         "error_sd": round(float(err.std(ddof=1)), 1)})
    return pd.DataFrame(rows)

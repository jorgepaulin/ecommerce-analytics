"""Clasificador de reseñas negativas (1 o 2 estrellas) con información disponible al momento de la entrega."""
import duckdb
import numpy as np
import pandas as pd

from src.config import DATA_PROCESSED

SPLIT_DATE = "2018-04-01"   # entrena con compras anteriores, prueba con las posteriores

NUMERIC = ["delivery_days", "delay_days", "days_to_ship", "n_items", "items_value", "freight_value",
           "freight_ratio", "installments", "n_sellers", "photos_qty", "is_interstate", "is_late"]
CATEGORICAL = ["main_payment_type", "customer_region", "main_category"]

REGION = {  # regiones de Brasil por estado
    **dict.fromkeys(["SP", "RJ", "MG", "ES"], "Southeast"),
    **dict.fromkeys(["PR", "SC", "RS"], "South"),
    **dict.fromkeys(["DF", "GO", "MT", "MS"], "Center-West"),
    **dict.fromkeys(["BA", "SE", "AL", "PE", "PB", "RN", "CE", "PI", "MA"], "Northeast"),
    **dict.fromkeys(["AM", "PA", "AC", "RO", "RR", "AP", "TO"], "North"),
}


def load_dataset() -> pd.DataFrame:
    p = lambda t: (DATA_PROCESSED / f"{t}.parquet").as_posix()
    df = duckdb.connect().sql(f"""
        WITH items AS (
            SELECT i.order_id,
                   COUNT(DISTINCT i.seller_id)                 AS n_sellers,
                   MAX(i.is_interstate::INT)                   AS is_interstate,
                   AVG(p.photos_qty)                           AS photos_qty,
                   ARG_MAX(i.category, i.price)                AS main_category
            FROM '{p("fct_order_items")}' i JOIN '{p("dim_product")}' p USING (product_id)
            GROUP BY 1
        )
        SELECT o.order_id, o.purchase_date, o.customer_state,
               o.delivery_days, o.delay_days, o.days_to_ship, o.n_items, o.items_value,
               o.freight_value, o.freight_value / NULLIF(o.items_value, 0) AS freight_ratio,
               o.installments, o.main_payment_type, o.is_late::INT AS is_late,
               i.n_sellers, i.is_interstate, i.photos_qty, i.main_category,
               (o.review_score <= 2)::INT AS negative_review
        FROM '{p("fct_orders")}' o JOIN items i USING (order_id)
        WHERE o.order_status = 'delivered' AND o.delivery_days IS NOT NULL AND o.review_score IS NOT NULL
    """).df()
    df["customer_region"] = df["customer_state"].map(REGION).fillna("Other")
    top_cats = df["main_category"].value_counts().index[:15]
    df["main_category"] = df["main_category"].where(df["main_category"].isin(top_cats), "other")
    return df


def split(df: pd.DataFrame):
    train = df[df["purchase_date"] < pd.Timestamp(SPLIT_DATE)]
    test = df[df["purchase_date"] >= pd.Timestamp(SPLIT_DATE)]
    return train, test


def make_models() -> dict:
    from sklearn.compose import ColumnTransformer
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.impute import SimpleImputer
    from sklearn.linear_model import LogisticRegression
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.pipeline import Pipeline, make_pipeline
    from sklearn.preprocessing import OneHotEncoder, StandardScaler
    from sklearn.tree import DecisionTreeClassifier
    from xgboost import XGBClassifier

    def prep(scale: bool):
        num = make_pipeline(SimpleImputer(strategy="median"), *( [StandardScaler()] if scale else []))
        cat = OneHotEncoder(handle_unknown="ignore", min_frequency=50)
        return ColumnTransformer([("num", num, NUMERIC), ("cat", cat, CATEGORICAL)])

    return {
        "Logistic regression": Pipeline([("prep", prep(True)),
                                         ("clf", LogisticRegression(max_iter=2000, class_weight="balanced"))]),
        "KNN (k=50)": Pipeline([("prep", prep(True)),
                                ("clf", KNeighborsClassifier(n_neighbors=50, weights="distance"))]),
        "Decision tree": Pipeline([("prep", prep(False)),
                                   ("clf", DecisionTreeClassifier(max_depth=5, min_samples_leaf=200,
                                                                  class_weight="balanced", random_state=42))]),
        "Random forest": Pipeline([("prep", prep(False)),
                                   ("clf", RandomForestClassifier(n_estimators=300, min_samples_leaf=20,
                                                                  class_weight="balanced", n_jobs=-1,
                                                                  random_state=42))]),
        "XGBoost": Pipeline([("prep", prep(False)),
                             ("clf", XGBClassifier(n_estimators=400, max_depth=4, learning_rate=0.05,
                                                   subsample=0.8, colsample_bytree=0.8,
                                                   eval_metric="logloss", random_state=42))]),
    }


def evaluate(models: dict, train: pd.DataFrame, test: pd.DataFrame, target: str = "negative_review"):
    from sklearn.metrics import average_precision_score, f1_score, roc_auc_score
    X_tr, y_tr = train[NUMERIC + CATEGORICAL], train[target]
    X_te, y_te = test[NUMERIC + CATEGORICAL], test[target]
    rows, probs = [], {}
    for name, model in models.items():
        model.fit(X_tr, y_tr)
        p = model.predict_proba(X_te)[:, 1]
        probs[name] = p
        thr = np.quantile(p, 1 - y_te.mean())          # marca como riesgo la misma proporción que la tasa real
        rows.append({"model": name, "ROC-AUC": roc_auc_score(y_te, p),
                     "PR-AUC": average_precision_score(y_te, p),
                     "F1": f1_score(y_te, (p >= thr).astype(int))})
    return pd.DataFrame(rows).set_index("model").sort_values("PR-AUC", ascending=False), probs

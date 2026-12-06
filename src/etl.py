"""ETL del proyecto: CSV de Olist -> modelo estrella en DuckDB -> archivos para Tableau y modelos.

Uso:
    python -m src.etl
"""
from pathlib import Path

import duckdb

from src.config import DATA_PROCESSED, DATA_RAW, ROOT, SQL_DIR

DB_PATH = DATA_PROCESSED / "olist.duckdb"

# Tablas que se exportan para Tableau (CSV) y para los notebooks (Parquet).
EXPORT_TABLES = [
    "dim_customer",
    "dim_product",
    "dim_seller",
    "dim_date",
    "fct_orders",
    "fct_order_items",
    "customer_segments",
    "tableau_pedidos",
    "tableau_articulos",
]


def run_sql_file(con: duckdb.DuckDBPyConnection, path: Path, raw_dir: Path) -> None:
    sql = path.read_text(encoding="utf-8").replace("{raw}", raw_dir.as_posix())
    con.execute(sql)


def build(raw_dir: Path = DATA_RAW, out_dir: Path = DATA_PROCESSED,
          db_path: Path | None = DB_PATH) -> duckdb.DuckDBPyConnection:
    """Construye el modelo y devuelve la conexión abierta."""
    out_dir.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(db_path) if db_path else ":memory:")
    for sql_file in sorted(SQL_DIR.glob("*.sql")):
        run_sql_file(con, sql_file, raw_dir)
    return con


def export(con: duckdb.DuckDBPyConnection, out_dir: Path = DATA_PROCESSED) -> None:
    for table in EXPORT_TABLES:
        con.execute(f"COPY {table} TO '{(out_dir / table).as_posix()}.csv' (HEADER, DELIMITER ',')")
        con.execute(f"COPY {table} TO '{(out_dir / table).as_posix()}.parquet' (FORMAT PARQUET)")


def main() -> None:
    con = build()
    export(con)
    for table in EXPORT_TABLES:
        n = con.sql(f"SELECT COUNT(*) FROM {table}").fetchall()[0][0]
        print(f"{table:<20} {n:>8,} filas")
    print(f"Listo: {DATA_PROCESSED.relative_to(ROOT)}")
    con.close()


if __name__ == "__main__":
    main()

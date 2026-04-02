"""ETL pipeline: Excel → SQLite."""
import sqlite3
import pandas as pd
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import EXCEL_PATH, DB_PATH
from data.schema import ALL_DDL


WEEK_RENAME_METRICS = {f"L{i}W_ROLL": f"l{i}w" for i in range(9)}
WEEK_RENAME_ORDERS = {f"L{i}W": f"l{i}w" for i in range(9)}


def run_etl(excel_path=None, db_path=None, force=False):
    excel_path = Path(excel_path or EXCEL_PATH)
    db_path = Path(db_path or DB_PATH)

    if db_path.exists() and not force:
        print(f"Database already exists at {db_path}. Use force=True to rebuild.")
        return

    print(f"Running ETL: {excel_path} → {db_path}")

    # Read sheets
    df_metrics = pd.read_excel(excel_path, sheet_name="RAW_INPUT_METRICS")
    df_orders = pd.read_excel(excel_path, sheet_name="RAW_ORDERS")

    # Normalize input_metrics columns
    df_metrics.columns = [c.strip() for c in df_metrics.columns]
    df_metrics.rename(columns=WEEK_RENAME_METRICS, inplace=True)
    # Lowercase remaining columns
    col_map = {
        "COUNTRY": "country", "CITY": "city", "ZONE": "zone",
        "ZONE_TYPE": "zone_type", "ZONE_PRIORITIZATION": "zone_prioritization",
        "METRIC": "metric",
    }
    df_metrics.rename(columns=col_map, inplace=True)
    df_metrics = df_metrics[["country", "city", "zone", "zone_type",
                              "zone_prioritization", "metric",
                              "l8w", "l7w", "l6w", "l5w", "l4w", "l3w", "l2w", "l1w", "l0w"]]

    # Normalize orders columns
    df_orders.columns = [c.strip() for c in df_orders.columns]
    df_orders.rename(columns=WEEK_RENAME_ORDERS, inplace=True)
    col_map_orders = {
        "COUNTRY": "country", "CITY": "city", "ZONE": "zone", "METRIC": "metric",
    }
    df_orders.rename(columns=col_map_orders, inplace=True)
    df_orders = df_orders[["country", "city", "zone", "metric",
                            "l8w", "l7w", "l6w", "l5w", "l4w", "l3w", "l2w", "l1w", "l0w"]]

    # Ensure l0w not null in metrics
    df_metrics = df_metrics[df_metrics["l0w"].notna()]

    # Write to SQLite
    conn = sqlite3.connect(db_path)
    try:
        for ddl in ALL_DDL:
            conn.execute(ddl)
        conn.commit()

        df_metrics.to_sql("input_metrics", conn, if_exists="replace", index=False)
        df_orders.to_sql("orders", conn, if_exists="replace", index=False)
        conn.commit()

        # Recreate views (to_sql may drop them via replace)
        for ddl in ALL_DDL:
            if "VIEW" in ddl:
                conn.execute(ddl)
        conn.commit()

        # Validate
        metrics_count = conn.execute("SELECT COUNT(*) FROM input_metrics").fetchone()[0]
        orders_count = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
        print(f"Loaded {metrics_count} rows into input_metrics")
        print(f"Loaded {orders_count} rows into orders")

    finally:
        conn.close()

    print("ETL complete.")


if __name__ == "__main__":
    run_etl(force=True)

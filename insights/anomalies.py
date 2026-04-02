"""Week-over-week anomaly detection."""
import sqlite3
import pandas as pd
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import DB_PATH, WOW_ANOMALY_THRESHOLD


def detect_anomalies(db_path=None) -> list[dict]:
    db_path = str(db_path or DB_PATH)
    conn = sqlite3.connect(db_path)
    query = f"""
        SELECT country, city, zone, zone_type, zone_prioritization,
               metric, current_value, previous_value, wow_change_pct
        FROM v_wow_change
        WHERE ABS(wow_change_pct) > {WOW_ANOMALY_THRESHOLD}
        ORDER BY ABS(wow_change_pct) DESC
    """
    df = pd.read_sql_query(query, conn)
    conn.close()

    results = []
    for _, row in df.iterrows():
        direction = "mejora" if row["wow_change_pct"] > 0 else "deterioro"
        severity = "critica" if abs(row["wow_change_pct"]) > 30 else \
                   "alta" if abs(row["wow_change_pct"]) > 20 else "media"
        results.append({
            "country": row["country"],
            "city": row["city"],
            "zone": row["zone"],
            "zone_type": row["zone_type"],
            "zone_prioritization": row["zone_prioritization"],
            "metric": row["metric"],
            "current_value": row["current_value"],
            "previous_value": row["previous_value"],
            "change_pct": round(row["wow_change_pct"], 2),
            "direction": direction,
            "severity": severity,
        })
    return results

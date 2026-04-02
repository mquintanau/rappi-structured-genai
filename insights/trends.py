"""Consistent deterioration detection (3+ consecutive declining weeks)."""
import sqlite3
import pandas as pd
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import DB_PATH, TREND_MIN_WEEKS


def detect_trends(db_path=None) -> list[dict]:
    db_path = str(db_path or DB_PATH)
    conn = sqlite3.connect(db_path)
    query = """
        SELECT country, city, zone, zone_type, zone_prioritization, metric,
               l0w, l1w, l2w, l3w, l4w
        FROM v_all_metrics
        WHERE l0w IS NOT NULL AND l1w IS NOT NULL AND l2w IS NOT NULL AND l3w IS NOT NULL
    """
    df = pd.read_sql_query(query, conn)
    conn.close()

    results = []
    for _, row in df.iterrows():
        weeks = [row["l0w"], row["l1w"], row["l2w"], row["l3w"]]
        # Check monotonic decline: each week worse than the next (older)
        declining_weeks = 0
        for i in range(len(weeks) - 1):
            if weeks[i] < weeks[i + 1]:
                declining_weeks += 1
            else:
                break

        if declining_weeks >= TREND_MIN_WEEKS:
            oldest = weeks[declining_weeks]
            if oldest and oldest != 0:
                total_pct = round((weeks[0] - oldest) / abs(oldest) * 100, 2)
            else:
                total_pct = None
            results.append({
                "country": row["country"],
                "city": row["city"],
                "zone": row["zone"],
                "zone_type": row["zone_type"],
                "zone_prioritization": row["zone_prioritization"],
                "metric": row["metric"],
                "weeks_declining": declining_weeks,
                "total_decline_pct": total_pct,
                "current_value": round(row["l0w"], 4),
            })
    return sorted(results, key=lambda x: x.get("total_decline_pct") or 0)

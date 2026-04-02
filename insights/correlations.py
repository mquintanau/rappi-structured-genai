"""Cross-metric Pearson correlation analysis."""
import sqlite3
import pandas as pd
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import DB_PATH, CORRELATION_THRESHOLD


def find_correlations(db_path=None) -> list[dict]:
    db_path = str(db_path or DB_PATH)
    conn = sqlite3.connect(db_path)
    df = pd.read_sql_query("""
        SELECT country, city, zone, metric, l0w
        FROM input_metrics
        WHERE l0w IS NOT NULL
    """, conn)
    conn.close()

    # Pivot: rows = zones, columns = metrics
    pivot = df.pivot_table(index=["country", "city", "zone"], columns="metric", values="l0w")
    pivot = pivot.dropna(thresh=2)

    metrics = pivot.columns.tolist()
    results = []
    seen = set()

    for i, m1 in enumerate(metrics):
        for m2 in metrics[i+1:]:
            pair = tuple(sorted([m1, m2]))
            if pair in seen:
                continue
            seen.add(pair)

            valid = pivot[[m1, m2]].dropna()
            if len(valid) < 10:
                continue

            corr = valid[m1].corr(valid[m2])
            if pd.isna(corr) or abs(corr) < CORRELATION_THRESHOLD:
                continue

            direction = "positiva" if corr > 0 else "negativa"
            strength = "muy fuerte" if abs(corr) > 0.8 else "fuerte"
            results.append({
                "metric_a": m1,
                "metric_b": m2,
                "correlation": round(corr, 3),
                "direction": direction,
                "strength": strength,
                "n_zones": len(valid),
                "interpretation": f"Correlación {strength} {direction} entre {m1} y {m2}",
            })

    return sorted(results, key=lambda x: -abs(x["correlation"]))

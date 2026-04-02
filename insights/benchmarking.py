"""Peer zone benchmarking (same country + zone_type)."""
import sqlite3
import pandas as pd
import numpy as np
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import DB_PATH, BENCHMARK_STD_THRESHOLD


def benchmark_peers(db_path=None) -> list[dict]:
    db_path = str(db_path or DB_PATH)
    conn = sqlite3.connect(db_path)
    df = pd.read_sql_query("""
        SELECT country, city, zone, zone_type, zone_prioritization, metric, l0w
        FROM input_metrics
        WHERE l0w IS NOT NULL
    """, conn)
    conn.close()

    results = []
    for (country, zone_type, metric), group in df.groupby(["country", "zone_type", "metric"]):
        if len(group) < 3:
            continue
        peer_mean = group["l0w"].mean()
        peer_std = group["l0w"].std()
        if peer_std == 0 or pd.isna(peer_std):
            continue
        threshold = peer_mean - BENCHMARK_STD_THRESHOLD * peer_std

        underperformers = group[group["l0w"] < threshold]
        for _, row in underperformers.iterrows():
            gap = round(row["l0w"] - peer_mean, 4)
            results.append({
                "country": country,
                "city": row["city"],
                "zone": row["zone"],
                "zone_type": zone_type,
                "zone_prioritization": row["zone_prioritization"],
                "metric": metric,
                "value": round(row["l0w"], 4),
                "peer_mean": round(peer_mean, 4),
                "peer_std": round(peer_std, 4),
                "gap": gap,
                "peer_group": f"{country}/{zone_type}",
            })
    return sorted(results, key=lambda x: x["gap"])

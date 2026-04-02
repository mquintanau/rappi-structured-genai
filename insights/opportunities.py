"""Growth opportunity identification."""
import sqlite3
import pandas as pd
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import DB_PATH


def find_opportunities(db_path=None) -> list[dict]:
    db_path = str(db_path or DB_PATH)
    conn = sqlite3.connect(db_path)

    # High order growth zones
    orders_df = pd.read_sql_query("""
        SELECT country, city, zone,
               l0w, l4w,
               CASE WHEN l4w IS NOT NULL AND l4w > 0
                    THEN ROUND((l0w - l4w) / ABS(l4w) * 100, 2)
                    ELSE NULL END AS growth_4w_pct
        FROM orders
        WHERE l4w IS NOT NULL AND l4w > 0 AND l0w IS NOT NULL
        ORDER BY growth_4w_pct DESC
        LIMIT 50
    """, conn)

    # High priority underperformers
    priority_df = pd.read_sql_query("""
        SELECT im.country, im.city, im.zone, im.metric, im.l0w,
               im.zone_prioritization
        FROM input_metrics im
        JOIN (
            SELECT metric, AVG(l0w) AS avg_val
            FROM input_metrics WHERE l0w IS NOT NULL
            GROUP BY metric
        ) avgs ON im.metric = avgs.metric
        WHERE im.zone_prioritization = 'High Priority'
          AND im.l0w < avgs.avg_val * 0.85
          AND im.l0w IS NOT NULL
        ORDER BY (im.l0w / avgs.avg_val) ASC
        LIMIT 30
    """, conn)

    conn.close()

    results = []

    for _, row in orders_df.head(20).iterrows():
        if row["growth_4w_pct"] and row["growth_4w_pct"] > 15:
            results.append({
                "country": row["country"],
                "city": row["city"],
                "zone": row["zone"],
                "opportunity_type": "alto_crecimiento_ordenes",
                "evidence": f"Órdenes crecieron {row['growth_4w_pct']}% en 4 semanas",
                "recommended_action": "Reforzar oferta y cobertura en esta zona de alto crecimiento",
            })

    for _, row in priority_df.iterrows():
        results.append({
            "country": row["country"],
            "city": row["city"],
            "zone": row["zone"],
            "opportunity_type": "zona_prioritaria_bajo_desempeño",
            "evidence": f"{row['metric']} = {round(row['l0w'], 3)} (>15% bajo el promedio)",
            "recommended_action": f"Intervención urgente en {row['metric']} para zona de Alta Prioridad",
        })

    return results

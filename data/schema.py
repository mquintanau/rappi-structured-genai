"""SQLite DDL for tables, indexes, and views."""

CREATE_INPUT_METRICS = """
CREATE TABLE IF NOT EXISTS input_metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    country TEXT NOT NULL,
    city TEXT NOT NULL,
    zone TEXT NOT NULL,
    zone_type TEXT NOT NULL,
    zone_prioritization TEXT NOT NULL,
    metric TEXT NOT NULL,
    l8w REAL,
    l7w REAL,
    l6w REAL,
    l5w REAL,
    l4w REAL,
    l3w REAL,
    l2w REAL,
    l1w REAL,
    l0w REAL NOT NULL
);
"""

CREATE_ORDERS = """
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    country TEXT NOT NULL,
    city TEXT NOT NULL,
    zone TEXT NOT NULL,
    metric TEXT NOT NULL DEFAULT 'Orders',
    l8w REAL,
    l7w REAL,
    l6w REAL,
    l5w REAL,
    l4w REAL,
    l3w REAL,
    l2w REAL,
    l1w REAL,
    l0w REAL
);
"""

INDEXES = [
    "CREATE INDEX IF NOT EXISTS idx_metrics_country ON input_metrics(country);",
    "CREATE INDEX IF NOT EXISTS idx_metrics_zone ON input_metrics(zone);",
    "CREATE INDEX IF NOT EXISTS idx_metrics_metric ON input_metrics(metric);",
    "CREATE INDEX IF NOT EXISTS idx_metrics_country_metric ON input_metrics(country, metric);",
    "CREATE INDEX IF NOT EXISTS idx_metrics_zone_metric ON input_metrics(zone, metric);",
    "CREATE INDEX IF NOT EXISTS idx_orders_country ON orders(country);",
    "CREATE INDEX IF NOT EXISTS idx_orders_zone ON orders(zone);",
]

CREATE_VIEW_ALL_METRICS = """
CREATE VIEW IF NOT EXISTS v_all_metrics AS
SELECT
    m.country, m.city, m.zone, m.zone_type, m.zone_prioritization,
    m.metric, m.l8w, m.l7w, m.l6w, m.l5w, m.l4w, m.l3w, m.l2w, m.l1w, m.l0w
FROM input_metrics m
UNION ALL
SELECT
    o.country, o.city, o.zone,
    COALESCE(im.zone_type, 'Unknown') as zone_type,
    COALESCE(im.zone_prioritization, 'Unknown') as zone_prioritization,
    o.metric, o.l8w, o.l7w, o.l6w, o.l5w, o.l4w, o.l3w, o.l2w, o.l1w, o.l0w
FROM orders o
LEFT JOIN (
    SELECT DISTINCT country, city, zone, zone_type, zone_prioritization
    FROM input_metrics
) im ON o.country = im.country AND o.city = im.city AND o.zone = im.zone;
"""

CREATE_VIEW_WOW_CHANGE = """
CREATE VIEW IF NOT EXISTS v_wow_change AS
SELECT
    country, city, zone, zone_type, zone_prioritization, metric,
    l0w AS current_value,
    l1w AS previous_value,
    CASE WHEN l1w != 0 AND l1w IS NOT NULL
         THEN ROUND((l0w - l1w) / ABS(l1w) * 100, 2)
         ELSE NULL
    END AS wow_change_pct
FROM v_all_metrics
WHERE l1w IS NOT NULL;
"""

ALL_DDL = [
    CREATE_INPUT_METRICS,
    CREATE_ORDERS,
    *INDEXES,
    CREATE_VIEW_ALL_METRICS,
    CREATE_VIEW_WOW_CHANGE,
]

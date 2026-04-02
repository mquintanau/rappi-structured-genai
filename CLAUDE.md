# CLAUDE.md — Rappi Intelligent Operations Analysis System

## Project Overview

Technical case for AI Engineer role at Rappi. Build an AI-powered system that democratizes access to operational data and automates insight generation across 9 countries and hundreds of geographic zones.

**Two deliverables:**
1. **Conversational Data Bot** (70% weight) — Natural language interface over operational metrics
2. **Automatic Insights System** (30% weight) — Automated executive report with anomalies, trends, benchmarking, correlations, and opportunities

## Architecture

Monolithic Python application with the following stack:

| Component | Technology | Purpose |
|-----------|------------|---------|
| Orchestration | LangGraph | Agent workflow, tool routing, conversational memory |
| LLM | Ollama (local model) | Natural language understanding and generation |
| UI | Streamlit | Chat interface + insights dashboard |
| Database | SQLite | Persistent structured storage, SQL query generation |
| Data Processing | Pandas | ETL from Excel to SQLite, analysis helpers |
| Visualization | Matplotlib / Plotly | Charts for trends, comparisons, distributions |
| Export | CSV / PDF generation | Optional result export |

### Why This Stack

- **LangGraph over raw LangChain**: Explicit state machine for the agent — cleaner control flow, easier debugging, supports cycles (e.g., tool retry, clarification loops).
- **Ollama local**: Zero API cost, full privacy, reproducible without keys. Swap to OpenAI/Claude API by changing one config.
- **SQLite over raw Pandas**: The LLM generates SQL queries instead of Pandas code — SQL is more deterministic, auditable, and the LLM has stronger SQL generation capabilities than arbitrary Python. SQLite is zero-config, single-file, no server needed.
- **Monolith**: Two-day timeline. No microservices overhead. Single `streamlit run` to demo.

## Project Structure

```
rappi-ai-ops/
├── CLAUDE.md                  # This file
├── README.md                  # User-facing setup & usage instructions
├── requirements.txt           # Python dependencies
├── .env.example               # Environment variables template
├── app.py                     # Streamlit entrypoint
├── config.py                  # Global configuration (model, paths, thresholds)
│
├── data/
│   ├── rappi_ops.xlsx          # Source Excel with 3 sheets
│   ├── rappi_ops.db            # Generated SQLite database (gitignored, rebuilt on init)
│   ├── etl.py                  # Excel → SQLite ETL pipeline
│   ├── schema.py               # Table schemas and column definitions
│   └── dictionaries.py         # JSON data dictionaries for LLM context
│
├── agent/
│   ├── graph.py               # LangGraph workflow definition
│   ├── state.py               # Agent state schema
│   ├── nodes.py               # Graph nodes (router, sql_generator, executor, visualizer, responder)
│   ├── tools.py               # SQL execution tools + result formatters
│   └── prompts.py             # System prompts with embedded JSON dictionaries
│
├── insights/
│   ├── engine.py              # Automatic insights orchestrator
│   ├── anomalies.py           # Week-over-week anomaly detection (>10% change)
│   ├── trends.py              # Consistent deterioration detection (3+ weeks)
│   ├── benchmarking.py        # Peer zone comparison (same country/type)
│   ├── correlations.py        # Cross-metric correlation analysis
│   ├── opportunities.py       # Growth opportunity identification
│   └── report.py              # Executive report generator (Markdown/HTML/PDF)
│
├── ui/
│   ├── chat.py                # Chat interface component
│   ├── dashboard.py           # Insights dashboard component
│   └── charts.py              # Chart generation utilities
│
└── tests/
    ├── test_tools.py           # Tool output validation
    ├── test_insights.py        # Insights engine tests
    └── test_queries.py         # End-to-end query tests
```

---

## Source Data: Excel Structure

The source file `rappi_ops.xlsx` contains **3 sheets**:

### Sheet 1: `RAW_INPUT_METRICS` (12,573 rows × 15 columns)

Operational metrics per zone, with rolling weekly values.

| Column | Type | Description |
|--------|------|-------------|
| COUNTRY | string | Country code: AR, BR, CL, CO, CR, EC, MX, PE, UY |
| CITY | string | City name (270 unique cities) |
| ZONE | string | Operational zone/neighborhood (964 unique zones) |
| ZONE_TYPE | string | `Wealthy` or `Non Wealthy` |
| ZONE_PRIORITIZATION | string | `High Priority`, `Prioritized`, `Not Prioritized` |
| METRIC | string | Metric name (13 unique metrics) |
| L8W_ROLL | float | Value 8 weeks ago (nullable — 113 nulls) |
| L7W_ROLL | float | Value 7 weeks ago (nullable — 107 nulls) |
| L6W_ROLL | float | Value 6 weeks ago (nullable — 111 nulls) |
| L5W_ROLL | float | Value 5 weeks ago (nullable — 106 nulls) |
| L4W_ROLL | float | Value 4 weeks ago (nullable — 98 nulls) |
| L3W_ROLL | float | Value 3 weeks ago (nullable — 72 nulls) |
| L2W_ROLL | float | Value 2 weeks ago (nullable — 55 nulls) |
| L1W_ROLL | float | Value 1 week ago (nullable — 43 nulls) |
| L0W_ROLL | float | Current week value (0 nulls) |

**IMPORTANT**: Week columns have suffix `_ROLL` (rolling values), not plain `L8W`.

**Available metrics (13):**
- `% PRO Users Who Breakeven`
- `% Restaurants Sessions With Optimal Assortment`
- `Gross Profit UE`
- `Lead Penetration`
- `MLTV Top Verticals Adoption`
- `Non-Pro PTC > OP`
- `Perfect Orders`
- `Pro Adoption (Last Week Status)` ← Note: in the brief it's called "Pro Adoption"
- `Restaurants Markdowns / GMV`
- `Restaurants SS > ATC CVR`
- `Restaurants SST > SS CVR`
- `Retail SST > SS CVR`
- `Turbo Adoption`

### Sheet 2: `RAW_ORDERS` (1,242 rows × 13 columns)

Order volumes per zone with weekly values.

| Column | Type | Description |
|--------|------|-------------|
| COUNTRY | string | Country code |
| CITY | string | City name (342 unique cities) |
| ZONE | string | Zone name (1,188 unique zones) |
| METRIC | string | Always `"Orders"` |
| L8W | float | Orders 8 weeks ago |
| L7W | float | Orders 7 weeks ago |
| ... | ... | ... |
| L0W | float | Orders current week |

**IMPORTANT**: Week columns do NOT have `_ROLL` suffix — just `L8W`, `L7W`, etc.

**Data mismatch**: 226 zones in RAW_ORDERS have no matching zone in RAW_INPUT_METRICS. The join key is `(COUNTRY, CITY, ZONE)`. RAW_ORDERS also has NO `ZONE_TYPE` or `ZONE_PRIORITIZATION` columns — these must be joined from RAW_INPUT_METRICS.

### Sheet 3: `RAW_SUMMARY` (15 rows × 4 columns)

Data dictionary / column documentation. Columns: `Column`, `Type`, `Examples`, `Description (inferred)`. This sheet is metadata — not loaded into the database, but used to build the JSON dictionaries.

---

## Database: SQLite Schema

### ETL Pipeline (`data/etl.py`)

On application startup, the ETL script:

1. Reads the Excel file using `pandas.read_excel()` for each sheet
2. Normalizes week columns:
   - **RAW_INPUT_METRICS**: Rename `L8W_ROLL` → `L8W`, `L7W_ROLL` → `L7W`, ..., `L0W_ROLL` → `L0W`
   - **RAW_ORDERS**: Already named `L8W`...`L0W` — no renaming needed
3. Lowercases all column names for SQLite consistency
4. Creates SQLite tables with proper types and indexes
5. Loads data via `df.to_sql()`
6. Creates views for common query patterns
7. Validates row counts match source

### Table: `input_metrics`

```sql
CREATE TABLE input_metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    country TEXT NOT NULL,
    city TEXT NOT NULL,
    zone TEXT NOT NULL,
    zone_type TEXT NOT NULL,          -- 'Wealthy' | 'Non Wealthy'
    zone_prioritization TEXT NOT NULL, -- 'High Priority' | 'Prioritized' | 'Not Prioritized'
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

-- Performance indexes
CREATE INDEX idx_metrics_country ON input_metrics(country);
CREATE INDEX idx_metrics_zone ON input_metrics(zone);
CREATE INDEX idx_metrics_metric ON input_metrics(metric);
CREATE INDEX idx_metrics_country_metric ON input_metrics(country, metric);
CREATE INDEX idx_metrics_zone_metric ON input_metrics(zone, metric);
```

### Table: `orders`

```sql
CREATE TABLE orders (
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

CREATE INDEX idx_orders_country ON orders(country);
CREATE INDEX idx_orders_zone ON orders(zone);
```

### Useful Views (pre-created)

```sql
-- Combined view: metrics + orders with zone attributes
CREATE VIEW v_all_metrics AS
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

-- Week-over-week change view
CREATE VIEW v_wow_change AS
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
```

---

## LLM Context Strategy: JSON Data Dictionary + SQL Tool

### Core Idea

The LLM receives two types of context to generate accurate SQL:

1. **JSON Data Dictionary** — Schema, column descriptions, valid values, metric semantics. Injected into the system prompt so the LLM knows *what* to query.
2. **SQL Tool** — Executes generated SQL against SQLite and returns results as formatted text. The LLM uses tool calling to *run* the query.

### JSON Data Dictionary (`data/dictionaries.py`)

This JSON is injected into the system prompt so the LLM knows the exact schema, valid values, and business meaning of every column and metric.

```python
DATA_DICTIONARY = {
    "tables": {
        "input_metrics": {
            "description": "Métricas operacionales por zona geográfica, con valores semanales rolling (últimas 9 semanas)",
            "row_count": 12573,
            "columns": {
                "country": {
                    "type": "TEXT",
                    "description": "Código de país de 2 letras",
                    "valid_values": ["AR", "BR", "CL", "CO", "CR", "EC", "MX", "PE", "UY"],
                    "examples": ["CO", "MX", "BR"]
                },
                "city": {
                    "type": "TEXT",
                    "description": "Nombre de la ciudad",
                    "unique_count": 270,
                    "examples": ["Bogota", "Quito", "Mexicali", "Lima"]
                },
                "zone": {
                    "type": "TEXT",
                    "description": "Zona operacional o barrio dentro de la ciudad",
                    "unique_count": 964,
                    "examples": ["Chapinero", "Miraflores", "San Martin de Porras"]
                },
                "zone_type": {
                    "type": "TEXT",
                    "description": "Segmentación de la zona por nivel de riqueza",
                    "valid_values": ["Wealthy", "Non Wealthy"]
                },
                "zone_prioritization": {
                    "type": "TEXT",
                    "description": "Nivel de priorización estratégica de la zona",
                    "valid_values": ["High Priority", "Prioritized", "Not Prioritized"]
                },
                "metric": {
                    "type": "TEXT",
                    "description": "Nombre de la métrica medida en esta fila",
                    "valid_values": [
                        "% PRO Users Who Breakeven",
                        "% Restaurants Sessions With Optimal Assortment",
                        "Gross Profit UE",
                        "Lead Penetration",
                        "MLTV Top Verticals Adoption",
                        "Non-Pro PTC > OP",
                        "Perfect Orders",
                        "Pro Adoption (Last Week Status)",
                        "Restaurants Markdowns / GMV",
                        "Restaurants SS > ATC CVR",
                        "Restaurants SST > SS CVR",
                        "Retail SST > SS CVR",
                        "Turbo Adoption"
                    ]
                },
                "l8w": {"type": "REAL", "description": "Valor hace 8 semanas (puede ser NULL)", "nullable": True},
                "l7w": {"type": "REAL", "description": "Valor hace 7 semanas (puede ser NULL)", "nullable": True},
                "l6w": {"type": "REAL", "description": "Valor hace 6 semanas (puede ser NULL)", "nullable": True},
                "l5w": {"type": "REAL", "description": "Valor hace 5 semanas (puede ser NULL)", "nullable": True},
                "l4w": {"type": "REAL", "description": "Valor hace 4 semanas (puede ser NULL)", "nullable": True},
                "l3w": {"type": "REAL", "description": "Valor hace 3 semanas (puede ser NULL)", "nullable": True},
                "l2w": {"type": "REAL", "description": "Valor hace 2 semanas (puede ser NULL)", "nullable": True},
                "l1w": {"type": "REAL", "description": "Valor hace 1 semana (puede ser NULL)", "nullable": True},
                "l0w": {"type": "REAL", "description": "Valor de la semana actual (nunca NULL)", "nullable": False}
            }
        },
        "orders": {
            "description": "Volumen de órdenes por zona geográfica, con valores semanales (últimas 9 semanas)",
            "row_count": 1242,
            "columns": {
                "country": {"type": "TEXT", "description": "Código de país"},
                "city": {"type": "TEXT", "description": "Nombre de la ciudad", "unique_count": 342},
                "zone": {"type": "TEXT", "description": "Zona operacional", "unique_count": 1188},
                "metric": {"type": "TEXT", "description": "Siempre 'Orders'", "valid_values": ["Orders"]},
                "l8w": {"type": "REAL", "description": "Órdenes hace 8 semanas"},
                "l7w": {"type": "REAL", "description": "Órdenes hace 7 semanas"},
                "l6w": {"type": "REAL", "description": "Órdenes hace 6 semanas"},
                "l5w": {"type": "REAL", "description": "Órdenes hace 5 semanas"},
                "l4w": {"type": "REAL", "description": "Órdenes hace 4 semanas"},
                "l3w": {"type": "REAL", "description": "Órdenes hace 3 semanas"},
                "l2w": {"type": "REAL", "description": "Órdenes hace 2 semanas"},
                "l1w": {"type": "REAL", "description": "Órdenes hace 1 semana"},
                "l0w": {"type": "REAL", "description": "Órdenes de la semana actual"}
            },
            "notes": "Esta tabla NO tiene zone_type ni zone_prioritization. Para obtener esos atributos, hacer JOIN con input_metrics usando (country, city, zone). 226 zonas en orders no tienen match en input_metrics."
        }
    },
    "views": {
        "v_all_metrics": "Unión de input_metrics y orders con atributos de zona. Usar esta vista para consultas que mezclen métricas operacionales con órdenes.",
        "v_wow_change": "Cambio porcentual semana a semana (L0W vs L1W) para todas las métricas y zonas."
    },
    "metric_semantics": {
        "% PRO Users Who Breakeven": {
            "description": "Usuarios Pro cuyo valor generado cubre el costo de su membresía / Total usuarios Pro",
            "higher_is_better": True,
            "unit": "ratio (0-1)"
        },
        "% Restaurants Sessions With Optimal Assortment": {
            "description": "Sesiones con mínimo 40 restaurantes disponibles / Total sesiones",
            "higher_is_better": True,
            "unit": "ratio (0-1)"
        },
        "Gross Profit UE": {
            "description": "Margen bruto de ganancia por orden (unit economics)",
            "higher_is_better": True,
            "unit": "currency per order"
        },
        "Lead Penetration": {
            "description": "Tiendas habilitadas en Rappi / (leads + habilitadas + salieron)",
            "higher_is_better": True,
            "unit": "ratio (0-1)"
        },
        "MLTV Top Verticals Adoption": {
            "description": "Usuarios con órdenes en múltiples verticales (restaurantes, super, pharmacy, liquors) / Total usuarios",
            "higher_is_better": True,
            "unit": "ratio (0-1)"
        },
        "Non-Pro PTC > OP": {
            "description": "Conversión de usuarios No Pro de 'Proceed to Checkout' a 'Order Placed'",
            "higher_is_better": True,
            "unit": "ratio (0-1)"
        },
        "Perfect Orders": {
            "description": "Órdenes sin cancelaciones, defectos ni demoras / Total órdenes",
            "higher_is_better": True,
            "unit": "ratio (0-1)"
        },
        "Pro Adoption (Last Week Status)": {
            "description": "Usuarios con suscripción Pro / Total usuarios Rappi",
            "higher_is_better": True,
            "unit": "ratio (0-1)",
            "alias": "Pro Adoption"
        },
        "Restaurants Markdowns / GMV": {
            "description": "Descuentos totales en restaurantes / Gross Merchandise Value restaurantes",
            "higher_is_better": False,
            "unit": "ratio (0-1)",
            "note": "Menor es mejor — indica menor dependencia de descuentos"
        },
        "Restaurants SS > ATC CVR": {
            "description": "Conversión en restaurantes de 'Select Store' a 'Add to Cart'",
            "higher_is_better": True,
            "unit": "ratio (0-1)"
        },
        "Restaurants SST > SS CVR": {
            "description": "% usuarios que tras seleccionar vertical Restaurantes, seleccionan una tienda",
            "higher_is_better": True,
            "unit": "ratio (0-1)"
        },
        "Retail SST > SS CVR": {
            "description": "% usuarios que tras seleccionar vertical Supermercados, seleccionan una tienda",
            "higher_is_better": True,
            "unit": "ratio (0-1)"
        },
        "Turbo Adoption": {
            "description": "Usuarios que compran en Turbo / Total usuarios con tiendas Turbo disponibles",
            "higher_is_better": True,
            "unit": "ratio (0-1)"
        },
        "Orders": {
            "description": "Número total de órdenes en la zona durante la semana",
            "higher_is_better": True,
            "unit": "count (integer)",
            "table": "orders"
        }
    },
    "business_context": {
        "week_semantics": "l0w = semana actual (más reciente), l8w = hace 8 semanas (más antigua). Valores intermedios: l1w = hace 1 semana, l2w = hace 2 semanas, etc.",
        "zona_problemática": "Zona con métricas en deterioro consistente o muy por debajo de sus pares",
        "zona_de_crecimiento": "Zona con incremento positivo WoW en órdenes o métricas clave",
        "wow_change_formula": "(l0w - l1w) / ABS(l1w) * 100 — cambio porcentual semana a semana",
        "null_handling": "Las columnas l1w a l8w pueden tener NULL si la zona no tenía datos esa semana. l0w nunca es NULL en input_metrics."
    }
}
```

### How the LLM Uses This Context

The system prompt is structured as:

```
[ROLE] Eres un analista de operaciones de Rappi...
[DATA DICTIONARY] {json.dumps(DATA_DICTIONARY, ensure_ascii=False)}
[SQL RULES]
  - Solo genera SELECT queries (nunca INSERT/UPDATE/DELETE)
  - Usa los nombres de tabla y columna exactos del diccionario
  - Para métricas, usa los valores exactos del campo valid_values
  - Las columnas de semana son l0w (actual) a l8w (hace 8 semanas) — todo en minúsculas en SQLite
  - Para comparar métricas entre tablas, usa la vista v_all_metrics
  - Siempre incluye LIMIT para evitar resultados masivos
  - Para porcentajes de cambio WoW, usa: (l0w - l1w) / ABS(l1w) * 100
[OUTPUT FORMAT]
  - Responde en español
  - Cita números específicos, zonas y semanas
  - Si no hay datos suficientes, dilo explícitamente
```

### Tool: `execute_sql`

The LLM generates a SQL query as a tool call. The tool:

1. Validates the query is a SELECT (safety check — no mutations)
2. Executes against SQLite via `sqlite3` connection
3. Returns results as a formatted string (table for ≤20 rows, summary for more)
4. On SQL error, returns the error message so the LLM can self-correct

```python
def execute_sql(query: str, db_path: str = "data/rappi_ops.db") -> str:
    """Execute a read-only SQL query and return formatted results."""
    if not query.strip().upper().startswith("SELECT"):
        return "ERROR: Solo se permiten queries SELECT."

    try:
        conn = sqlite3.connect(db_path)
        df = pd.read_sql_query(query, conn)
        conn.close()

        if df.empty:
            return "No se encontraron resultados para esta consulta."
        if len(df) <= 20:
            return df.to_markdown(index=False)
        else:
            summary = f"Se encontraron {len(df)} filas. Primeras 20:\n"
            summary += df.head(20).to_markdown(index=False)
            return summary
    except Exception as e:
        return f"ERROR SQL: {str(e)}"
```

---

## Agent Design (LangGraph)

### State Schema

```python
class AgentState(TypedDict):
    messages: list              # Conversation history (HumanMessage, AIMessage, ToolMessage)
    current_query: str          # Latest user question
    generated_sql: str | None   # SQL query generated by LLM
    query_results: str | None   # Formatted results from SQL execution
    chart: Figure | None        # Matplotlib/Plotly figure if generated
    suggestions: list[str]      # Proactive follow-up suggestions
    error_count: int            # Retry counter for SQL errors
```

### Graph Nodes

1. **router** — LLM classifies intent: filter, compare, trend, aggregate, multivariable, inference, ambiguous
2. **sql_generator** — LLM generates SQL query using the JSON dictionary context
3. **sql_executor** — Runs the SQL via `execute_sql` tool, returns results or error
4. **error_handler** — If SQL error, feeds error back to LLM for self-correction (max 2 retries)
5. **visualizer** — Decides if a chart is needed based on query type, generates it
6. **responder** — LLM synthesizes SQL results + chart into natural language answer with business context
7. **suggester** — Generates 2-3 proactive follow-up questions based on the answer

### Graph Flow

```
START → router → sql_generator → sql_executor ─┬─→ visualizer → responder → suggester → END
                       ↑                        │
                       └── error_handler ←──────┘ (if SQL error, max 2 retries)
```

### SQL Generation Examples (Few-Shot in System Prompt)

```json
[
    {
        "question": "¿Cuáles son las 5 zonas con mayor Lead Penetration esta semana?",
        "sql": "SELECT zone, city, country, l0w AS lead_penetration FROM input_metrics WHERE metric = 'Lead Penetration' ORDER BY l0w DESC LIMIT 5"
    },
    {
        "question": "Compara el Perfect Order entre zonas Wealthy y Non Wealthy en México",
        "sql": "SELECT zone_type, ROUND(AVG(l0w), 4) AS avg_perfect_orders, COUNT(*) AS num_zones FROM input_metrics WHERE metric = 'Perfect Orders' AND country = 'MX' GROUP BY zone_type"
    },
    {
        "question": "Muestra la evolución de Gross Profit UE en Chapinero últimas 8 semanas",
        "sql": "SELECT zone, l8w, l7w, l6w, l5w, l4w, l3w, l2w, l1w, l0w FROM input_metrics WHERE metric = 'Gross Profit UE' AND zone = 'Chapinero'"
    },
    {
        "question": "¿Cuál es el promedio de Lead Penetration por país?",
        "sql": "SELECT country, ROUND(AVG(l0w), 4) AS avg_lead_penetration FROM input_metrics WHERE metric = 'Lead Penetration' GROUP BY country ORDER BY avg_lead_penetration DESC"
    },
    {
        "question": "¿Qué zonas tienen alto Lead Penetration pero bajo Perfect Order?",
        "sql": "SELECT lp.zone, lp.city, lp.country, ROUND(lp.l0w, 4) AS lead_penetration, ROUND(po.l0w, 4) AS perfect_orders FROM input_metrics lp JOIN input_metrics po ON lp.zone = po.zone AND lp.country = po.country AND lp.city = po.city WHERE lp.metric = 'Lead Penetration' AND po.metric = 'Perfect Orders' AND lp.l0w > 0.7 AND po.l0w < 0.8 ORDER BY lp.l0w DESC LIMIT 20"
    },
    {
        "question": "¿Cuáles zonas crecen más en órdenes en las últimas 5 semanas?",
        "sql": "SELECT zone, city, country, l4w, l0w, ROUND((l0w - l4w) / ABS(l4w) * 100, 2) AS growth_pct FROM orders WHERE l4w IS NOT NULL AND l4w > 0 ORDER BY growth_pct DESC LIMIT 10"
    }
]
```

---

## Insights Engine

### Pipeline (runs on demand or scheduled)

```
load_data_from_sqlite → detect_anomalies → detect_trends → benchmark_peers → find_correlations → find_opportunities → rank_insights → generate_report
```

All insight modules query SQLite directly using predefined SQL templates.

### Module Specifications

**anomalies.py**
- Query: `SELECT * FROM v_wow_change WHERE ABS(wow_change_pct) > 10`
- Classify as improvement or deterioration
- Output: list of `{zone, metric, change_pct, direction, severity}`

**trends.py**
- For each zone+metric, check if values have declined for 3+ consecutive weeks
- SQL: compare l0w < l1w < l2w < l3w (monotonic decline check)
- Output: list of `{zone, metric, weeks_declining, total_decline_pct}`

**benchmarking.py**
- Group zones by (COUNTRY, ZONE_TYPE) — "peers"
- For each metric, compute peer group AVG and STDEV
- Flag zones performing >1 std below their peer group
- Output: list of `{zone, metric, value, peer_mean, gap, peer_group}`

**correlations.py**
- For each pair of metrics, compute Pearson correlation across zones (using l0w values)
- Done via Pandas after pulling from SQLite (SQLite lacks native correlation functions)
- Flag strong correlations (|r| > 0.6)
- Output: list of `{metric_a, metric_b, correlation, interpretation}`

**opportunities.py**
- High orders growth + low metric penetration = untapped potential
- High priority zones with below-average performance = immediate action needed
- Output: list of `{zone, opportunity_type, evidence, recommended_action}`

### Report Generation (report.py)

Structure:
```markdown
# Reporte Ejecutivo de Operaciones Rappi
## Fecha: {date}

## Resumen Ejecutivo
Top 3-5 hallazgos críticos, ordered by business impact.

## 1. Anomalías Detectadas
Table + narrative for each anomaly.

## 2. Tendencias Preocupantes
Zones with consistent metric deterioration.

## 3. Benchmarking
Underperforming zones vs their peers.

## 4. Correlaciones Relevantes
Cross-metric patterns.

## 5. Oportunidades
Growth zones and quick wins.

## Recomendaciones
Actionable next steps tied to each insight category.
```

Output format: Markdown rendered in Streamlit, with option to export as HTML/PDF.

---

## Streamlit UI Layout

```
┌─────────────────────────────────────────────┐
│  🟡 Rappi Ops Intelligence                  │
├──────────────┬──────────────────────────────┤
│  Sidebar     │  Main Area                   │
│              │                              │
│  - Tab:      │  [Chat Tab]                  │
│    Chat      │  Chat messages + charts      │
│    Insights  │  Input box at bottom         │
│              │  Suggestion chips            │
│  - Filters:  │  SQL query shown (collapsible│
│    Country   │  for transparency)           │
│    City      │                              │
│    Zone Type │  [Insights Tab]              │
│              │  Executive report rendered   │
│              │  Download buttons            │
│              │                              │
└──────────────┴──────────────────────────────┘
```

**Bonus UX**: Show the generated SQL in a collapsible expander below each answer — gives transparency and builds trust with technical users.

---

## Ollama Configuration

### Recommended Models (by capability/speed tradeoff)

| Model | Size | Best For |
|-------|------|----------|
| llama3.1:8b | 4.7GB | Fast responses, good for routing and simple queries |
| llama3.1:70b | 40GB | Complex reasoning, inference questions (if hardware allows) |
| mistral:7b | 4.1GB | Lightweight alternative, good Spanish support |
| qwen2.5:14b | 9GB | Strong multilingual, good SQL generation |

### Integration

```python
# config.py
OLLAMA_BASE_URL = "http://localhost:11434"
OLLAMA_MODEL = "llama3.1:8b"  # Change as needed
```

Use LangChain's `ChatOllama` class for LangGraph integration. If swapping to API-based models later, only change the LLM initialization in `config.py`.

### Estimated Performance

- Local 8B model: ~1-3s per response on modern GPU, ~5-10s on CPU
- No API costs
- For the demo: pre-warm the model with `ollama run {model}` before starting Streamlit

---

## Development Plan (2-Day Timeline)

### Day 1: Foundation + Bot

| Block | Hours | Task |
|-------|-------|------|
| Morning | 1.5h | ETL: Excel → SQLite, create tables, views, indexes. Validate data. |
| Morning | 1h | Build JSON data dictionary (`dictionaries.py`) and system prompt with few-shot examples |
| Morning | 1.5h | Implement `execute_sql` tool + SQL validation + error handling |
| Afternoon | 2h | LangGraph agent: state, router, sql_generator, executor, error_handler, responder |
| Afternoon | 2h | Streamlit chat UI, connect agent, test all 6 required query types |

### Day 2: Insights + Polish

| Block | Hours | Task |
|-------|-------|------|
| Morning | 2h | Insights modules: anomalies, trends, benchmarking (SQL-based) |
| Morning | 1h | Correlations (Pandas) + opportunities modules |
| Afternoon | 1h | Report generator, Streamlit insights tab |
| Afternoon | 1h | Visualization: charts for trends and comparisons |
| Afternoon | 1h | Testing, edge cases, SQL prompt tuning |
| Evening | 1h | README, cleanup, prepare demo flow |

---

## Key Design Decisions to Document for Presentation

1. **Why SQLite over raw Pandas**: LLMs generate better SQL than arbitrary Pandas code. SQL is auditable, deterministic, and the generated queries can be shown to the user for transparency. SQLite is zero-config, single-file.
2. **Why JSON dictionary in the prompt**: Gives the LLM exact column names, valid values, and business semantics. Reduces hallucination. The LLM doesn't guess metric names — it picks from `valid_values`.
3. **Why LangGraph over plain LangChain agents**: Deterministic routing, visible state transitions, easier debugging. The error-retry loop is explicit in the graph.
4. **Why local LLM via Ollama**: Zero cost, privacy, reproducibility. Trade-off: may need more few-shot examples for smaller models to generate correct SQL.
5. **Why monolith**: Time constraint. Modular code allows future decomposition.
6. **Insight ranking strategy**: Prioritize by business impact (high-priority zones first, large anomalies first).

## Edge Cases to Handle

- User asks about a zone/country that doesn't exist → SQL returns empty, bot suggests valid values
- Metric name variations ("perfect order" vs "Perfect Orders") → LLM fuzzy-matches using `valid_values` list in JSON dictionary
- Missing data in week columns (NULL) → SQL handles with `IS NOT NULL` and `COALESCE`
- Questions in English or Spanish → support both
- Ambiguous queries ("how are things going?") → ask for clarification or default to executive summary
- SQL injection attempts → `execute_sql` only allows SELECT
- SQL errors → error_handler retries with corrected query (max 2 retries)
- Zones in orders but not in metrics (226 zones) → LEFT JOIN handles gracefully, note in response

## Demo Script (5 Recommended Queries)

1. "¿Cuáles son las 5 zonas con mayor Lead Penetration esta semana?" → filter + table
2. "Compara el Perfect Order entre zonas Wealthy y Non Wealthy en Colombia" → grouped comparison + bar chart
3. "Muestra la evolución de Gross Profit UE en las últimas 8 semanas para las top 3 zonas de México" → trend + line chart
4. "¿Qué zonas tienen alto Lead Penetration pero bajo Perfect Order?" → multivariable filter
5. "¿Cuáles zonas han crecido más en órdenes en las últimas 5 semanas y qué podría explicar el crecimiento?" → growth analysis + inference

## Cost Estimate

- **Ollama (local)**: $0.00 per query
- **If migrated to OpenAI GPT-4o**: ~$0.01-0.03 per query (estimated 1K-3K tokens per interaction) → ~$0.10-0.30 per 10-question session
- **If migrated to Claude Sonnet**: ~$0.01-0.02 per query → ~$0.10-0.20 per session
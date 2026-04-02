# Arquitectura — Rappi Ops Intelligence

## Índice

1. [Visión general](#1-visión-general)
2. [Componentes del sistema](#2-componentes-del-sistema)
3. [Flujo de datos (ETL)](#3-flujo-de-datos-etl)
4. [Agente conversacional (LangGraph)](#4-agente-conversacional-langgraph)
5. [Motor de insights](#5-motor-de-insights)
6. [Capa de interfaz (Streamlit)](#6-capa-de-interfaz-streamlit)
7. [Modelo de datos (SQLite)](#7-modelo-de-datos-sqlite)
8. [Estrategia de contexto LLM](#8-estrategia-de-contexto-llm)
9. [Decisiones de diseño](#9-decisiones-de-diseño)

---

## 1. Visión general

El sistema es una aplicación Python monolítica que expone dos capacidades mediante una UI Streamlit: un **bot conversacional** que responde preguntas en lenguaje natural sobre datos operacionales, y un **motor de insights** que genera reportes ejecutivos automáticos.

```
┌─────────────────────────────────────────────────────────────────────┐
│                        Usuario (navegador)                          │
└────────────────────────────┬────────────────────────────────────────┘
                             │ HTTP
                             ▼
┌─────────────────────────────────────────────────────────────────────┐
│                     Streamlit UI  (app.py)                          │
│  ┌──────────────────────┐          ┌──────────────────────────────┐ │
│  │     Chat Tab         │          │      Insights Tab            │ │
│  │   ui/chat.py         │          │    ui/dashboard.py           │ │
│  └──────────┬───────────┘          └──────────────┬───────────────┘ │
└─────────────┼────────────────────────────────────┼─────────────────┘
              │                                     │
              ▼                                     ▼
┌─────────────────────────┐          ┌──────────────────────────────┐
│   Agente LangGraph      │          │   Motor de Insights          │
│   agent/graph.py        │          │   insights/engine.py         │
│                         │          │                              │
│  LLM: Gemini 2.0 Flash  │          │  anomalies / trends /        │
│  Tool: execute_sql      │          │  benchmarking / correlations │
│                         │          │  opportunities / report      │
└──────────┬──────────────┘          └──────────────┬───────────────┘
           │                                        │
           ▼                                        ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    SQLite  (data/rappi_ops.db)                      │
│                                                                     │
│   input_metrics  │  orders  │  v_all_metrics  │  v_wow_change      │
└─────────────────────────────────────────────────────────────────────┘
           ▲
           │ ETL (primer arranque)
           │
┌──────────┴──────────────┐
│   rappi_ops.xlsx        │
│  RAW_INPUT_METRICS      │
│  RAW_ORDERS             │
│  RAW_SUMMARY            │
└─────────────────────────┘
```

---

## 2. Componentes del sistema

```mermaid
graph TB
    subgraph UI["🖥️ Interfaz (Streamlit)"]
        APP[app.py<br/>Entrypoint + CSS Rappi]
        CHAT[ui/chat.py<br/>Chat Interface]
        DASH[ui/dashboard.py<br/>Insights Dashboard]
        CHARTS[ui/charts.py<br/>Plotly Charts]
    end

    subgraph AGENT["🤖 Agente Conversacional (LangGraph)"]
        GRAPH[agent/graph.py<br/>StateGraph]
        NODES[agent/nodes.py<br/>7 nodos]
        TOOLS[agent/tools.py<br/>execute_sql]
        PROMPTS[agent/prompts.py<br/>System Prompts + Few-shot]
        STATE[agent/state.py<br/>AgentState TypedDict]
    end

    subgraph INSIGHTS["📊 Motor de Insights"]
        ENGINE[insights/engine.py<br/>Orquestador]
        ANOM[insights/anomalies.py]
        TRENDS[insights/trends.py]
        BENCH[insights/benchmarking.py]
        CORR[insights/correlations.py]
        OPP[insights/opportunities.py]
        REPORT[insights/report.py<br/>Markdown Report]
    end

    subgraph DATA["💾 Capa de Datos"]
        ETL[data/etl.py<br/>Excel → SQLite]
        SCHEMA[data/schema.py<br/>Table Schemas]
        DICT[data/dictionaries.py<br/>JSON Dictionary]
        DB[(rappi_ops.db<br/>SQLite)]
        XLSX[(rappi_ops.xlsx<br/>Excel Source)]
    end

    subgraph CONFIG["⚙️ Config"]
        CFG[config.py<br/>Paths, Model, Thresholds]
        ENV[.env<br/>GEMINI_API_KEY]
    end

    subgraph LLM["🧠 LLM"]
        GEMINI[Google Gemini<br/>2.0 Flash]
    end

    APP --> CHAT
    APP --> DASH
    CHAT --> GRAPH
    DASH --> ENGINE
    GRAPH --> NODES
    NODES --> TOOLS
    NODES --> PROMPTS
    NODES --> STATE
    NODES --> GEMINI
    TOOLS --> DB
    ENGINE --> ANOM & TRENDS & BENCH & CORR & OPP
    ANOM & TRENDS & BENCH & CORR & OPP --> DB
    ENGINE --> REPORT
    DASH --> CHARTS
    ETL --> DB
    XLSX --> ETL
    SCHEMA --> ETL
    DICT --> PROMPTS
    CFG --> NODES & ETL & ENGINE
    ENV --> CFG
```

---

## 3. Flujo de datos (ETL)

El ETL se ejecuta una única vez al iniciar la app (si la DB no existe) y normaliza las columnas de semanas.

```mermaid
flowchart LR
    XLSX[(rappi_ops.xlsx)]

    subgraph ETL["data/etl.py"]
        S1["Leer hojas\npandas.read_excel()"]
        S2["Normalizar columnas\nL8W_ROLL → l8w\nL7W_ROLL → l7w … l0w"]
        S3["Lowercase\ncolumn names"]
        S4["Crear tablas\n+ índices SQLite"]
        S5["df.to_sql()"]
        S6["Crear vistas\nv_all_metrics\nv_wow_change"]
        S7["Validar\nrow counts"]
    end

    DB[(rappi_ops.db)]

    XLSX --> S1 --> S2 --> S3 --> S4 --> S5 --> S6 --> S7 --> DB

    style XLSX fill:#fff0dd,stroke:#ff5931
    style DB   fill:#d9f1ff,stroke:#6699cc
```

**Transformaciones clave:**

| Hoja | Acción | Resultado |
|---|---|---|
| `RAW_INPUT_METRICS` | Renombrar `L8W_ROLL`→`l8w` … `L0W_ROLL`→`l0w` | Tabla `input_metrics` |
| `RAW_ORDERS` | Lowercase únicamente (`L8W`→`l8w`) | Tabla `orders` |
| `RAW_SUMMARY` | Solo lectura, no se carga | JSON dictionary |

---

## 4. Agente conversacional (LangGraph)

### 4.1 Grafo de estado

```mermaid
stateDiagram-v2
    [*] --> router

    router --> sql_generator : clasifica intent

    sql_generator --> sql_executor : genera SQL via tool call

    sql_executor --> error_handler : ERROR SQL (< 2 reintentos)
    sql_executor --> visualizer : éxito / sin reintentos

    error_handler --> sql_generator : incrementa error_count,\nenvía mensaje de corrección

    visualizer --> responder : genera chart si intent=trend|compare

    responder --> suggester : sintetiza respuesta en español

    suggester --> [*] : retorna 2-3 sugerencias proactivas

    note right of sql_generator
        LLM recibe:
        - System prompt + diccionario JSON
        - Historial de conversación
        - Tool: execute_sql
    end note

    note right of error_handler
        Máximo MAX_SQL_RETRIES=2
        Si se supera → procede igual
    end note
```

### 4.2 Nodos del grafo

```mermaid
graph LR
    subgraph Nodos["Nodos (agent/nodes.py)"]
        R["🔀 router\nClasifica intent:\nfilter | compare | trend\naggregate | multivariable\ninference | ambiguous"]
        SG["📝 sql_generator\nLLM genera SQL\ncomo tool call"]
        SE["⚡ sql_executor\nEjecuta SQL via\nexecute_sql_raw()"]
        EH["🔄 error_handler\nIncrementa error_count\nPrepara mensaje\nde corrección"]
        V["📈 visualizer\nGenera chart Plotly\npara trend/compare"]
        RS["💬 responder\nSintetiza resultados\nen español natural"]
        SU["💡 suggester\nGenera 2-3 preguntas\nde seguimiento"]
    end

    R --> SG --> SE
    SE -->|"ERROR + retries < 2"| EH --> SG
    SE -->|"OK"| V --> RS --> SU
```

### 4.3 Schema de estado

```mermaid
classDiagram
    class AgentState {
        +list messages
        +str current_query
        +str|None generated_sql
        +str|None query_results
        +str|None chart_json
        +list suggestions
        +int error_count
        +str|None intent
    }
```

### 4.4 Flujo de una consulta

```mermaid
sequenceDiagram
    participant U as Usuario
    participant UI as Streamlit Chat
    participant G as LangGraph Graph
    participant LLM as Gemini 2.0 Flash
    participant DB as SQLite

    U->>UI: "¿Top 5 zonas Lead Penetration?"
    UI->>G: graph.invoke(AgentState)

    G->>LLM: router_node — clasifica intent
    LLM-->>G: intent = "filter"

    G->>LLM: sql_generator_node — genera SQL<br/>(system prompt + diccionario JSON)
    LLM-->>G: tool_call: execute_sql("SELECT zone, l0w ...")

    G->>DB: sql_executor_node — ejecuta query
    DB-->>G: resultado en markdown (5 filas)

    G->>G: visualizer_node — intent≠trend/compare → skip chart

    G->>LLM: responder_node — sintetiza resultados
    LLM-->>G: "Las 5 zonas con mayor Lead Penetration son..."

    G->>LLM: suggester_node — genera follow-ups
    LLM-->>G: ["¿Cuál es la tendencia?", "¿Diferencia por país?", ...]

    G-->>UI: AgentState final
    UI-->>U: Respuesta + SQL expandible + Suggestion chips
```

---

## 5. Motor de insights

### 5.1 Pipeline de ejecución

```mermaid
flowchart TD
    START([▶ run_insights]) --> A & B & C & D & E

    A[anomalies.py\nv_wow_change\nWoW > ±10%]
    B[trends.py\nl0w < l1w < l2w < l3w\n3+ semanas]
    C[benchmarking.py\nAVG ± STDEV\npor país+tipo de zona]
    D[correlations.py\nPearson |r| > 0.6\nvía Pandas]
    E[opportunities.py\nAlto crecimiento +\nbaja penetración]

    A & B & C & D & E --> RANK[Ranking por impacto\nde negocio]
    RANK --> REPORT[report.py\nMarkdown ejecutivo]
    REPORT --> END([📄 Reporte final])

    style A fill:#fff0dd,stroke:#ff5931
    style B fill:#fff0dd,stroke:#ff5931
    style C fill:#d9f1ff,stroke:#6699cc
    style D fill:#e5dcff,stroke:#9966cc
    style E fill:#f4dff6,stroke:#cc66cc
```

### 5.2 Módulos de análisis

```mermaid
graph TB
    subgraph anomalies["⚡ anomalies.py"]
        A1["SELECT * FROM v_wow_change\nWHERE ABS(wow_change_pct) > 10"]
        A2["Clasificar:\nimprovement | deterioration"]
        A3["{zone, metric, change_pct,\ndirection, severity}"]
        A1 --> A2 --> A3
    end

    subgraph trends["📉 trends.py"]
        B1["Por zona+métrica:\ncomparar l0w < l1w < l2w < l3w"]
        B2["Detectar decline\nmonotónico ≥ 3 semanas"]
        B3["{zone, metric, weeks_declining,\ntotal_decline_pct}"]
        B1 --> B2 --> B3
    end

    subgraph bench["🏆 benchmarking.py"]
        C1["Agrupar zonas por\n(COUNTRY, ZONE_TYPE)"]
        C2["Calcular AVG y STDEV\npor grupo y métrica"]
        C3["Flagear zonas\n> 1 std por debajo"]
        C4["{zone, metric, value,\npeer_mean, gap, peer_group}"]
        C1 --> C2 --> C3 --> C4
    end

    subgraph corr["🔗 correlations.py"]
        D1["Pull l0w de todas las\nmétricas vía SQLite"]
        D2["Pivot DataFrame\nzona × métrica"]
        D3["Pearson correlation\nentre cada par"]
        D4["Filtrar |r| > 0.6"]
        D5["{metric_a, metric_b,\ncorrelation, interpretation}"]
        D1 --> D2 --> D3 --> D4 --> D5
    end

    subgraph opp["🚀 opportunities.py"]
        E1["Alto crecimiento WoW\nen órdenes"]
        E2["Baja penetración\nen métricas clave"]
        E3["Zonas High Priority\nbajo promedio"]
        E4["{zone, opportunity_type,\nevidence, recommended_action}"]
        E1 & E2 & E3 --> E4
    end
```

### 5.3 Estructura del reporte

```mermaid
graph LR
    R[Reporte Ejecutivo]
    R --> R1[Resumen Ejecutivo\nTop 3-5 hallazgos]
    R --> R2[Anomalías\ntabla + narrativa]
    R --> R3[Tendencias\nzonas en deterioro]
    R --> R4[Benchmarking\nvs pares]
    R --> R5[Correlaciones\npatrones cruzados]
    R --> R6[Oportunidades\nquick wins]
    R --> R7[Recomendaciones\nnext steps]

    style R fill:#ff5931,color:#fff
    style R1 fill:#fff0dd,stroke:#ff5931
    style R2 fill:#fff0dd,stroke:#ff5931
    style R3 fill:#fff0dd,stroke:#ff5931
    style R4 fill:#d9f1ff,stroke:#6699cc
    style R5 fill:#e5dcff,stroke:#9966cc
    style R6 fill:#f4dff6,stroke:#cc66cc
    style R7 fill:#f5e5ce,stroke:#cc8833
```

---

## 6. Capa de interfaz (Streamlit)

### 6.1 Layout de la UI

```
┌──────────────────┬──────────────────────────────────────────────────┐
│    SIDEBAR       │                  MAIN AREA                       │
│                  │                                                   │
│  Navegación      │  ┌───────────────────────────────────────────┐   │
│  ○ 💬 Chat       │  │  🛵  Rappi Ops Intelligence               │   │
│  ○ 📊 Insights   │  │      gradiente naranja #ff5931 → #ff433c   │   │
│                  │  └───────────────────────────────────────────┘   │
│  ──────────────  │                                                   │
│  DB: rappi_ops   │  ┌─── 💬 Chat Tab ────────────────────────────┐  │
│  Estado: ✅      │  │                                             │  │
│  Tamaño: X MB   │  │  [Welcome card — solo primer mensaje]       │  │
│                  │  │                                             │  │
│  gradient:       │  │  ┌─────────────────────────────────────┐   │  │
│  #ff5931         │  │  │  👤 Usuario                         │   │  │
│    →             │  │  │  Pregunta en lenguaje natural       │   │  │
│  #ff433c         │  │  └─────────────────────────────────────┘   │  │
│                  │  │  ┌─────────────────────────────────────┐   │  │
│                  │  │  │  🤖 Asistente                       │   │  │
│                  │  │  │  Respuesta en español               │   │  │
│                  │  │  │  ▶ Ver SQL generado (expandible)    │   │  │
│                  │  │  │  [Chart Plotly si aplica]           │   │  │
│                  │  │  └─────────────────────────────────────┘   │  │
│                  │  │                                             │  │
│                  │  │  💡 Sugerencias: [chip] [chip] [chip]      │  │
│                  │  │                                             │  │
│                  │  │  [Escribe tu pregunta...            ] ➤    │  │
│                  │  └─────────────────────────────────────────────┘  │
│                  │                                                   │
│                  │  ┌─── 📊 Insights Tab ───────────────────────┐   │
│                  │  │  [banner info]         [⚙️ Generar]       │   │
│                  │  │                                            │   │
│                  │  │  ⚡ 42  📉 18  🏆 95  🔗 7  🚀 23         │   │
│                  │  │  Anomal  Tend  Bench  Corr  Opor          │   │
│                  │  │                                            │   │
│                  │  │  [⬇️ Descargar Reporte]                   │   │
│                  │  │  ┌─────────────────────────────────────┐  │   │
│                  │  │  │  # Reporte Ejecutivo...             │  │   │
│                  │  │  │  Markdown renderizado               │  │   │
│                  │  │  └─────────────────────────────────────┘  │   │
│                  │  └────────────────────────────────────────────┘   │
└──────────────────┴──────────────────────────────────────────────────┘
```

### 6.2 Flujo de sesión

```mermaid
stateDiagram-v2
    [*] --> Inicio

    Inicio --> ETL : DB no existe
    ETL --> UILista : ETL completo
    Inicio --> UILista : DB ya existe

    UILista --> Chat : usuario selecciona Chat
    UILista --> Dashboard : usuario selecciona Insights

    Chat --> Consulta : escribe pregunta o\nclickea sugerencia
    Consulta --> Spinner : LangGraph procesando
    Spinner --> Respuesta : agent retorna
    Respuesta --> Chat : muestra mensaje +\nSQL + chart + chips

    Dashboard --> GenerarReporte : click Generar / primer acceso
    GenerarReporte --> Spinner2 : run_insights()
    Spinner2 --> KPIs : insights calculados
    KPIs --> ReporteMarkdown
    ReporteMarkdown --> Dashboard
```

---

## 7. Modelo de datos (SQLite)

### 7.1 Tablas y relaciones

```mermaid
erDiagram
    input_metrics {
        INTEGER id PK
        TEXT country
        TEXT city
        TEXT zone
        TEXT zone_type
        TEXT zone_prioritization
        TEXT metric
        REAL l8w
        REAL l7w
        REAL l6w
        REAL l5w
        REAL l4w
        REAL l3w
        REAL l2w
        REAL l1w
        REAL l0w
    }

    orders {
        INTEGER id PK
        TEXT country
        TEXT city
        TEXT zone
        TEXT metric
        REAL l8w
        REAL l7w
        REAL l6w
        REAL l5w
        REAL l4w
        REAL l3w
        REAL l2w
        REAL l1w
        REAL l0w
    }

    v_all_metrics {
        TEXT country
        TEXT city
        TEXT zone
        TEXT zone_type
        TEXT zone_prioritization
        TEXT metric
        REAL l8w
        REAL l0w
    }

    v_wow_change {
        TEXT country
        TEXT zone
        TEXT metric
        REAL current_value
        REAL previous_value
        REAL wow_change_pct
    }

    input_metrics ||--o{ v_all_metrics : "UNION ALL"
    orders ||--o{ v_all_metrics : "UNION ALL + LEFT JOIN"
    v_all_metrics ||--o{ v_wow_change : "WHERE l1w IS NOT NULL"
```

### 7.2 Índices

```mermaid
graph LR
    subgraph idx["Índices (input_metrics)"]
        I1[idx_metrics_country]
        I2[idx_metrics_zone]
        I3[idx_metrics_metric]
        I4[idx_metrics_country_metric]
        I5[idx_metrics_zone_metric]
    end

    subgraph idx2["Índices (orders)"]
        I6[idx_orders_country]
        I7[idx_orders_zone]
    end
```

### 7.3 Columnas de semana

```
l8w ← hace 8 semanas (más antigua)
l7w ← hace 7 semanas
l6w ← hace 6 semanas
l5w ← hace 5 semanas
l4w ← hace 4 semanas
l3w ← hace 3 semanas
l2w ← hace 2 semanas
l1w ← hace 1 semana
l0w ← semana actual (más reciente, nunca NULL en input_metrics)
```

---

## 8. Estrategia de contexto LLM

El LLM recibe tres capas de contexto en su system prompt para generar SQL preciso:

```mermaid
flowchart TB
    subgraph PROMPT["System Prompt (agent/prompts.py)"]
        direction TB
        P1["ROLE\nEres analista de operaciones Rappi..."]
        P2["DATA DICTIONARY (JSON)\n• Nombres exactos de tablas y columnas\n• Valores válidos de cada campo\n• Semántica de negocio por métrica\n• Notas: NULLs, joins requeridos"]
        P3["SQL RULES\n• Solo SELECT\n• Usar nombres exactos del diccionario\n• LIMIT siempre presente\n• Fórmula WoW: (l0w-l1w)/ABS(l1w)*100"]
        P4["FEW-SHOT EXAMPLES (6 ejemplos)\nPregunta → SQL correcto"]
        P5["OUTPUT FORMAT\n• Responder en español\n• Citar números específicos\n• Contexto de negocio"]
    end

    Q[Pregunta del usuario] --> LLM
    PROMPT --> LLM
    LLM --> TC[Tool call:\nexecute_sql]
    TC --> DB[(SQLite)]
    DB --> RES[Resultado]
    RES --> LLM2[Responder en\nlenguaje natural]

    style P1 fill:#f5e5ce,stroke:#ff5931
    style P2 fill:#fff0dd,stroke:#ff5931
    style P3 fill:#d9f1ff,stroke:#6699cc
    style P4 fill:#e5dcff,stroke:#9966cc
    style P5 fill:#f4dff6,stroke:#cc66cc
```

**¿Por qué JSON dictionary?** El LLM no adivina nombres de columnas ni valores de métricas — los lee del diccionario. Esto elimina alucinaciones como `"Lead_Penetration"` en lugar de `"Lead Penetration"`.

---

## 9. Decisiones de diseño

| Decisión | Alternativa considerada | Razón de elección |
|---|---|---|
| **SQLite** sobre Pandas directo | Pandas DataFrames en memoria | El LLM genera SQL mejor que código Pandas arbitrario. SQL es auditable y se puede mostrar al usuario. |
| **LangGraph** sobre LangChain LCEL | Cadenas LCEL simples | Grafo de estado explícito con ciclo de reintento determinístico. Más fácil de depurar. |
| **Gemini 2.0 Flash** sobre Ollama | llama3.1:8b local | Calidad superior de SQL generation y comprensión multilenguaje. Sin overhead de hardware local. |
| **Monolito** sobre microservicios | FastAPI + Streamlit separados | Restricción de tiempo. Una sola línea de comando para correr la demo. |
| **JSON dictionary en prompt** sobre RAG | Recuperación vectorial del schema | El schema cabe en el contexto. RAG añade latencia y complejidad sin beneficio en este tamaño. |
| **Vistas SQLite** (`v_all_metrics`) | Queries inline en cada módulo | Reutilización: el agente y el motor de insights comparten la misma lógica de join. |
| **Plotly** sobre Matplotlib | Matplotlib | Gráficos interactivos en Streamlit sin fricción. `fig.to_json()` permite serializar el chart al estado del agente. |

---

*Documento generado para el Technical Case — Rol AI Engineer @ Rappi*

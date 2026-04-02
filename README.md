# 🛵 Rappi Ops Intelligence

Sistema de análisis inteligente de operaciones para Rappi — interfaz conversacional en lenguaje natural sobre datos operacionales de 9 países y 964 zonas geográficas.

---

## Descripción

Este sistema ofrece dos capacidades principales:

| Entregable | Peso | Descripción |
|---|---|---|
| **Bot Conversacional** | 70% | Interfaz de chat en lenguaje natural para consultar métricas operacionales |
| **Motor de Insights** | 30% | Reporte ejecutivo automático con anomalías, tendencias, benchmarking, correlaciones y oportunidades |

---

## Requisitos

- Python 3.11+
- Clave de API de Google Gemini (gratuita en [aistudio.google.com](https://aistudio.google.com))
- El archivo fuente `data/rappi_ops.xlsx`

---

## Instalación

```bash
# 1. Clonar el repositorio
git clone <repo-url>
cd rappi-ai-ops

# 2. Crear entorno virtual
python -m venv .venv
source .venv/bin/activate          # macOS/Linux
.venv\Scripts\activate             # Windows

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Configurar variables de entorno
cp .env.example .env
# Editar .env y agregar GEMINI_API_KEY=<tu-clave>
```

---

## Configuración (`.env`)

```env
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-2.0-flash      # o gemini-1.5-pro para mayor capacidad
```

---

## Ejecución

```bash
streamlit run app.py
```

La app abre automáticamente en `http://localhost:8501`.
En el primer arranque, el ETL carga el Excel a SQLite (~5 segundos).

---

## Estructura del proyecto

```
rappi-ai-ops/
├── app.py                    # Entrypoint Streamlit
├── config.py                 # Configuración global (modelo, rutas, umbrales)
├── requirements.txt
├── .env.example
│
├── data/
│   ├── rappi_ops.xlsx        # Fuente de datos (3 hojas)
│   ├── rappi_ops.db          # SQLite generado en runtime (gitignored)
│   ├── etl.py                # Pipeline Excel → SQLite
│   ├── schema.py             # Schemas y definiciones de tablas
│   └── dictionaries.py       # Diccionario JSON para contexto del LLM
│
├── agent/
│   ├── graph.py              # Definición del grafo LangGraph
│   ├── state.py              # Schema del estado del agente
│   ├── nodes.py              # Nodos del grafo (router, sql_generator, etc.)
│   ├── tools.py              # Herramienta execute_sql
│   └── prompts.py            # System prompts con ejemplos few-shot
│
├── insights/
│   ├── engine.py             # Orquestador del motor de insights
│   ├── anomalies.py          # Detección de anomalías WoW (>10%)
│   ├── trends.py             # Deterioro consistente (3+ semanas)
│   ├── benchmarking.py       # Comparación contra pares (mismo país/tipo)
│   ├── correlations.py       # Correlación de Pearson entre métricas
│   ├── opportunities.py      # Identificación de oportunidades de crecimiento
│   └── report.py             # Generador de reporte ejecutivo (Markdown)
│
├── ui/
│   ├── chat.py               # Componente de chat
│   ├── dashboard.py          # Componente de dashboard de insights
│   └── charts.py             # Utilidades de visualización (Plotly)
│
├── tests/
│   ├── test_tools.py
│   ├── test_insights.py
│   └── test_queries.py
│
└── docs/
    └── ARCHITECTURE.md       # Documento de arquitectura (este repo)
```

---

## Datos fuente

El archivo `rappi_ops.xlsx` contiene 3 hojas:

| Hoja | Filas | Descripción |
|---|---|---|
| `RAW_INPUT_METRICS` | 12,573 | 13 métricas operacionales por zona, valores semanales (L0W–L8W) |
| `RAW_ORDERS` | 1,242 | Volumen de órdenes por zona, valores semanales |
| `RAW_SUMMARY` | 15 | Diccionario de datos (metadata, no se carga a DB) |

**Cobertura geográfica:** AR, BR, CL, CO, CR, EC, MX, PE, UY · 270 ciudades · 964 zonas

---

## Tipos de consulta soportados

| Tipo | Ejemplo |
|---|---|
| **Filtro** | ¿Cuáles son las 5 zonas con mayor Lead Penetration? |
| **Comparación** | Compara Perfect Order entre zonas Wealthy y Non Wealthy en Colombia |
| **Tendencia** | Evolución de Gross Profit UE en México en las últimas 8 semanas |
| **Agregación** | Promedio de Lead Penetration por país |
| **Multivariable** | Zonas con alto Lead Penetration pero bajo Perfect Order |
| **Inferencia** | ¿Qué podría explicar el crecimiento de órdenes en estas zonas? |

---

## Demo rápida (5 consultas recomendadas)

```
1. ¿Cuáles son las 5 zonas con mayor Lead Penetration esta semana?
2. Compara el Perfect Order entre zonas Wealthy y Non Wealthy en Colombia
3. Muestra la evolución de Gross Profit UE en las últimas 8 semanas para las top 3 zonas de México
4. ¿Qué zonas tienen alto Lead Penetration pero bajo Perfect Order?
5. ¿Cuáles zonas han crecido más en órdenes en las últimas 5 semanas y qué podría explicar el crecimiento?
```

---

## Stack tecnológico

| Componente | Tecnología | Justificación |
|---|---|---|
| Orquestación | LangGraph | Grafo de estado explícito, reintentos determinísticos, debugging |
| LLM | Google Gemini 2.0 Flash | Excelente generación de SQL, soporte multilenguaje, costo-eficiente |
| UI | Streamlit | Prototipado rápido, chat nativo, visualizaciones integradas |
| Base de datos | SQLite | Zero-config, archivo único, el LLM genera SQL mejor que código Pandas |
| Procesamiento | Pandas | ETL desde Excel, análisis de correlaciones |
| Visualización | Plotly | Charts interactivos integrados en el chat |

---

## Umbrales configurables (`config.py`)

| Variable | Valor por defecto | Descripción |
|---|---|---|
| `WOW_ANOMALY_THRESHOLD` | 10% | Cambio WoW mínimo para flagear como anomalía |
| `TREND_MIN_WEEKS` | 3 | Semanas consecutivas en deterioro para alertar |
| `BENCHMARK_STD_THRESHOLD` | 1.0 | Desviaciones estándar por debajo del promedio de pares |
| `CORRELATION_THRESHOLD` | 0.6 | Correlación de Pearson mínima para reportar |
| `MAX_SQL_RETRIES` | 2 | Reintentos máximos ante errores de SQL |

---

## Tests

```bash
python -m pytest tests/ -v
```

---

## Consideraciones de seguridad

- El tool `execute_sql` valida que toda query comience con `SELECT` — sin mutaciones posibles.
- La clave de API se lee desde `.env`, nunca hardcodeada.
- El archivo `.env` y `rappi_ops.db` están en `.gitignore`.

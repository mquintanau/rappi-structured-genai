"""SQL execution tool for the LangGraph agent."""
import sqlite3
import pandas as pd
from langchain_core.tools import tool
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import DB_PATH, MAX_TABLE_ROWS


def execute_sql_raw(query: str, db_path=None) -> str:
    """Execute a SELECT query and return formatted results."""
    db_path = str(db_path or DB_PATH)
    query = query.strip()

    if not query.upper().startswith("SELECT"):
        return "ERROR: Solo se permiten queries SELECT."

    try:
        conn = sqlite3.connect(db_path)
        df = pd.read_sql_query(query, conn)
        conn.close()

        if df.empty:
            return "No se encontraron resultados para esta consulta."

        if len(df) <= MAX_TABLE_ROWS:
            return df.to_markdown(index=False)
        else:
            return f"Se encontraron {len(df)} filas. Primeras {MAX_TABLE_ROWS}:\n" + \
                   df.head(MAX_TABLE_ROWS).to_markdown(index=False)
    except Exception as e:
        return f"ERROR SQL: {str(e)}"


@tool
def execute_sql(query: str) -> str:
    """Execute a read-only SQL SELECT query against the Rappi operations database and return the results as a formatted table."""
    return execute_sql_raw(query)

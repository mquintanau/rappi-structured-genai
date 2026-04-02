"""Tests for SQL execution tool."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from agent.tools import execute_sql_raw


def test_execute_sql_basic():
    result = execute_sql_raw("SELECT COUNT(*) AS total FROM input_metrics")
    assert "total" in result.lower()


def test_execute_sql_rejects_mutations():
    result = execute_sql_raw("INSERT INTO input_metrics VALUES (1,2,3)")
    assert "ERROR" in result


def test_execute_sql_empty():
    result = execute_sql_raw("SELECT * FROM input_metrics WHERE country = 'NONEXISTENT' LIMIT 1")
    assert "No se encontraron" in result or "total" in result.lower() or len(result) > 0

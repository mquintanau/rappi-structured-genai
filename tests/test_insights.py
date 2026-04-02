"""Tests for insights engine."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from insights.anomalies import detect_anomalies
from insights.trends import detect_trends
from insights.benchmarking import benchmark_peers
from insights.correlations import find_correlations
from insights.opportunities import find_opportunities


def test_anomalies_returns_list():
    result = detect_anomalies()
    assert isinstance(result, list)
    if result:
        assert "zone" in result[0]
        assert "change_pct" in result[0]


def test_trends_returns_list():
    result = detect_trends()
    assert isinstance(result, list)


def test_benchmarks_returns_list():
    result = benchmark_peers()
    assert isinstance(result, list)


def test_correlations_returns_list():
    result = find_correlations()
    assert isinstance(result, list)
    if result:
        assert abs(result[0]["correlation"]) >= 0.6


def test_opportunities_returns_list():
    result = find_opportunities()
    assert isinstance(result, list)

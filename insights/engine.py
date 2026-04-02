"""Insights orchestrator: runs all modules and ranks results."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from insights.anomalies import detect_anomalies
from insights.trends import detect_trends
from insights.benchmarking import benchmark_peers
from insights.correlations import find_correlations
from insights.opportunities import find_opportunities
from config import DB_PATH


def run_insights(db_path=None) -> dict:
    db_path = db_path or DB_PATH
    print("Running insights engine...")

    anomalies = detect_anomalies(db_path)
    trends = detect_trends(db_path)
    benchmarks = benchmark_peers(db_path)
    correlations = find_correlations(db_path)
    opportunities = find_opportunities(db_path)

    print(f"  Anomalies: {len(anomalies)}")
    print(f"  Trends: {len(trends)}")
    print(f"  Benchmarks: {len(benchmarks)}")
    print(f"  Correlations: {len(correlations)}")
    print(f"  Opportunities: {len(opportunities)}")

    return {
        "anomalies": anomalies,
        "trends": trends,
        "benchmarks": benchmarks,
        "correlations": correlations,
        "opportunities": opportunities,
    }

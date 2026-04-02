import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "rappi_ops.db"
EXCEL_PATH = DATA_DIR / "rappi_ops.xlsx"

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")

# Insight thresholds
WOW_ANOMALY_THRESHOLD = 10      # % WoW change to flag as anomaly
TREND_MIN_WEEKS = 3              # Consecutive declining weeks for trend alert
BENCHMARK_STD_THRESHOLD = 1.0   # Std devs below peer mean to flag
CORRELATION_THRESHOLD = 0.6     # Pearson |r| threshold for strong correlation

MAX_SQL_RETRIES = 2
MAX_TABLE_ROWS = 20

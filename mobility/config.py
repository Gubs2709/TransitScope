from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data' / 'weekly'
ARTIFACTS = ROOT / 'artifacts'
SEED = 303
START_DATE = '2026-01-05'
DAYS = 28
ON_TIME_LOWER = -60
ON_TIME_UPPER = 300

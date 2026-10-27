"""Tunable constants. Every value here is a design decision; see DECISIONS.md."""

from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
LISTINGS_CSV = DATA_DIR / "listings.csv"
RESPONSES_DIR = DATA_DIR / "responses"
DB_PATH = RESPONSES_DIR / "clearsublet.db"
RESULTS_DIR = ROOT / "results"

# An edge (buyer, listing) exists only if their date ranges overlap by at least this many days. (D-04)
MIN_OVERLAP_DAYS = 30

# Listings with no stated floor get floor = round(FLOOR_FRACTION * posted_rent). (D-05)
FLOOR_FRACTION = 0.85

# FCFS baseline: number of random arrival orders and the seed for them. (D-06)
FCFS_ORDERS = 1000
SEED = 470

# Typical UIUC summer sublease window, used by the synthetic generator.
SUMMER_START = date(2027, 5, 15)
SUMMER_END = date(2027, 8, 15)

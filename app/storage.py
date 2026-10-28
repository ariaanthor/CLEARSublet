"""SQLite storage for the current batch: listings and pseudonymous valuation responses.

No names or emails are collected; respondents are identified by a random id.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import date, datetime

from clearsublet import config
from clearsublet.market import Buyer, Listing, id_key, load_listings

SCHEMA = """
CREATE TABLE IF NOT EXISTS listings (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    start TEXT NOT NULL,
    end TEXT NOT NULL,
    posted_rent INTEGER NOT NULL,
    floor INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS responses (
    respondent_id TEXT PRIMARY KEY,
    submitted_at TEXT NOT NULL,
    start TEXT NOT NULL,
    end TEXT NOT NULL,
    values_json TEXT NOT NULL,
    seconds_to_complete REAL,
    likert_fairness INTEGER,
    likert_ease INTEGER
);
"""


def connect() -> sqlite3.Connection:
    config.RESPONSES_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(config.DB_PATH)
    conn.executescript(SCHEMA)
    return conn


def save_listing(listing: Listing) -> None:
    with connect() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO listings VALUES (?, ?, ?, ?, ?, ?)",
            (listing.id, listing.name, listing.start.isoformat(), listing.end.isoformat(),
             listing.posted_rent, listing.floor),
        )


def import_listings_csv() -> int:
    """Copy data/listings.csv into the batch. Returns the number of listings imported."""
    listings = load_listings()
    for l in listings:
        save_listing(l)
    return len(listings)


def get_listings() -> list[Listing]:
    with connect() as conn:
        rows = conn.execute("SELECT id, name, start, end, posted_rent, floor FROM listings").fetchall()
    listings = [Listing(r[0], r[1], date.fromisoformat(r[2]), date.fromisoformat(r[3]), r[4], r[5]) for r in rows]
    return sorted(listings, key=lambda l: id_key(l.id))


def next_listing_id() -> str:
    """L<n+1> where n is the largest numeric suffix in use, so ids never collide."""
    nums = [int(l.id[1:]) for l in get_listings() if l.id[:1] == "L" and l.id[1:].isdigit()]
    return f"L{max(nums, default=0) + 1}"


def save_response(buyer: Buyer, seconds_to_complete: float | None,
                  likert_fairness: int | None = None, likert_ease: int | None = None) -> None:
    with connect() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO responses VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (buyer.id, datetime.now().isoformat(timespec="seconds"), buyer.start.isoformat(),
             buyer.end.isoformat(), json.dumps(buyer.values), seconds_to_complete,
             likert_fairness, likert_ease),
        )


def get_buyers() -> list[Buyer]:
    """Buyers in actual submission order (used as the observed FCFS arrival order)."""
    with connect() as conn:
        rows = conn.execute(
            "SELECT respondent_id, start, end, values_json FROM responses ORDER BY submitted_at"
        ).fetchall()
    return [Buyer(r[0], date.fromisoformat(r[1]), date.fromisoformat(r[2]), json.loads(r[3])) for r in rows]


def save_ratings(respondent_id: str, fairness: int, ease: int) -> None:
    with connect() as conn:
        conn.execute("UPDATE responses SET likert_fairness = ?, likert_ease = ? WHERE respondent_id = ?",
                     (fairness, ease, respondent_id))


def get_response_meta() -> list[dict]:
    """Per-respondent completion time and Likert ratings, in submission order."""
    with connect() as conn:
        rows = conn.execute(
            "SELECT respondent_id, seconds_to_complete, likert_fairness, likert_ease FROM responses "
            "ORDER BY submitted_at"
        ).fetchall()
    return [dict(respondent_id=r[0], seconds_to_complete=r[1], likert_fairness=r[2], likert_ease=r[3])
            for r in rows]

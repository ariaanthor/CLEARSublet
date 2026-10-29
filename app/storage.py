"""SQLite storage for the current batch: listings and pseudonymous valuation responses.

No names or emails are collected; respondents are identified by a random id.
"""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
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
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""


@contextmanager
def connect():
    """Open the batch database, commit on success, and always close it."""
    config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(config.DB_PATH)
    try:
        conn.executescript(SCHEMA)
        with conn:
            yield conn
    finally:
        conn.close()


def save_listing(listing: Listing) -> None:
    with connect() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO listings VALUES (?, ?, ?, ?, ?, ?)",
            (listing.id, listing.name, listing.start.isoformat(), listing.end.isoformat(),
             listing.posted_rent, listing.floor),
        )


def delete_listing(listing_id: str) -> None:
    with connect() as conn:
        conn.execute("DELETE FROM listings WHERE id = ?", (listing_id,))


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


def save_response(buyer: Buyer, seconds_to_complete: float | None) -> bool:
    """Store a response. Returns False if this respondent already submitted (nothing is overwritten)."""
    try:
        with connect() as conn:
            conn.execute(
                "INSERT INTO responses (respondent_id, submitted_at, start, end, values_json, seconds_to_complete) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (buyer.id, datetime.now().isoformat(timespec="seconds"), buyer.start.isoformat(),
                 buyer.end.isoformat(), json.dumps(buyer.values), seconds_to_complete),
            )
    except sqlite3.IntegrityError:
        return False
    return True


def get_buyers() -> list[Buyer]:
    """Buyers in actual submission order (used as the observed FCFS arrival order).

    Rows are only ever inserted, so rowid order is submission order, even within one second.
    """
    with connect() as conn:
        rows = conn.execute("SELECT respondent_id, start, end, values_json FROM responses ORDER BY rowid").fetchall()
    return [Buyer(r[0], date.fromisoformat(r[1]), date.fromisoformat(r[2]), json.loads(r[3])) for r in rows]


def save_ratings(respondent_id: str, fairness: int, ease: int) -> None:
    with connect() as conn:
        conn.execute("UPDATE responses SET likert_fairness = ?, likert_ease = ? WHERE respondent_id = ?",
                     (fairness, ease, respondent_id))


def get_response_meta() -> list[dict]:
    """Per-respondent completion time and Likert ratings, in submission order."""
    with connect() as conn:
        rows = conn.execute(
            "SELECT respondent_id, seconds_to_complete, likert_fairness, likert_ease FROM responses ORDER BY rowid"
        ).fetchall()
    return [dict(respondent_id=r[0], seconds_to_complete=r[1], likert_fairness=r[2], likert_ease=r[3])
            for r in rows]


def results_open() -> bool:
    """Whether the admin has opened the Results page to participants (shared by every browser tab)."""
    with connect() as conn:
        row = conn.execute("SELECT value FROM settings WHERE key = 'results_open'").fetchone()
    return row is not None and row[0] == "1"


def set_results_open(is_open: bool) -> None:
    with connect() as conn:
        conn.execute("INSERT OR REPLACE INTO settings VALUES ('results_open', ?)", ("1" if is_open else "0",))


def load_demo_batch(seed: int = config.SEED) -> tuple[int, int]:
    """Fill the batch with a synthetic one (8 listings, 12 synthetic subletters with ids S1..S12),
    so feedback sessions can run before real listings exist. Returns (listings, responses) added."""
    from data.synthetic import generate

    listings, buyers = generate(8, 1.5, 0.6, seed=seed)
    for l in listings:
        save_listing(l)
    for b in buyers:
        save_response(b, None)
    return len(listings), len(buyers)


def archive_batch() -> str | None:
    """Rename the batch database so the app starts empty. Returns the archive's file name, or None."""
    if not config.DB_PATH.exists():
        return None
    target = config.DB_PATH.with_name(f"{config.DB_PATH.stem}_{datetime.now():%Y%m%d_%H%M%S}.db")
    config.DB_PATH.rename(target)
    return target.name

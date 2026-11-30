"""SQLite storage for the current batch: listings and pseudonymous valuation responses.

No names or emails are collected; respondents are identified by a random id.

The responses table also holds the round-2 questionnaire (D-24), in columns added to it so the
answers join to each respondent's gain. Someone who listed a place answers the same questionnaire;
their row has role 'sublessor', no values, and the id of the place they listed. Older databases
get the new columns on first use, and the old ones (likert_fairness, likert_ease) are kept.
"""

from __future__ import annotations

import json
import re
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


# Round-2 questionnaire columns (D-24), added to responses. *_answer holds the key of the choice
# picked (see app/ui.py), *_correct is 1 or 0, and NULL means the question was not asked.
QUESTION_COLUMNS = {
    "role": "TEXT",  # 'subletter' (needs a place) or 'sublessor' (leaving a place); NULL in old rows = subletter
    "listing_id": "TEXT",  # the place a sublessor listed
    "q_reason_kind": "TEXT",  # which explanation their own price got: contested / rose / flat / unrented / none
    "q_reason_answer": "TEXT",
    "q_reason_correct": "INTEGER",
    "q_higher_answer": "TEXT",
    "q_higher_correct": "INTEGER",
    "q_above_answer": "TEXT",
    "q_above_correct": "INTEGER",
    "q_floor_answer": "TEXT",
    "q_floor_correct": "INTEGER",
    "fair_outcome": "INTEGER",  # 1-5
    "fair_procedure": "INTEGER",  # 1-5
    "fair_above_rent": "INTEGER",  # 1-5, the grader's question about prices above listed rent
    "prefer_over_groupme": "INTEGER",  # 1-5
    "umux_capabilities": "INTEGER",  # 1-7, UMUX-Lite item 1
    "umux_easy": "INTEGER",  # 1-7, UMUX-Lite item 2
    "open_hard": "TEXT",
    "open_change": "TEXT",
    "questionnaire_at": "TEXT",
    # What the person was shown when they answered (D-28). Later people can change the batch's outcome,
    # so ratings are compared with these, not with a recomputed outcome.
    "shown_listing": "TEXT",  # their place (renter) or the place they listed (sublessor)
    "shown_rent": "INTEGER",  # its ClearSublet rent; NULL if not rented. May equal the private floor.
    "shown_gain": "INTEGER",  # renter: most they'd pay minus rent, 0 without a place
    "shown_groupme_share": "REAL",  # share of the random reply orders in which they got a place / it got rented
    "shown_groupme_gain": "REAL",  # renter: mean gain over those reply orders
    "shown_buyers": "INTEGER",  # people in the batch at that moment
    "results_seconds": "REAL",  # time from first seeing their results to saving the answers
}
# Logged with the valuation itself (D-28): seconds on each step, e.g. {"dates": 21.5, "L3": 40.2, "review": 9.8}.
LOG_COLUMNS = {"step_seconds_json": "TEXT"}
# Free text may hold anything a person typed, so it never leaves the database (see get_response_meta).
OPEN_TEXT_COLUMNS = ("open_hard", "open_change")
# Columns analysis may join on but must drop before writing results/: ids, and rents that can equal a floor.
NOT_FOR_RESULTS = ("respondent_id", "listing_id", "shown_listing", "shown_rent")


def _migrate(conn: sqlite3.Connection) -> None:
    """Add any questionnaire column an older database lacks; existing columns and rows are kept."""
    have = {r[1] for r in conn.execute("PRAGMA table_info(responses)")}
    for name, kind in {**QUESTION_COLUMNS, **LOG_COLUMNS}.items():
        if name not in have:
            conn.execute(f"ALTER TABLE responses ADD COLUMN {name} {kind}")


@contextmanager
def connect():
    """Open the batch database, commit on success, and always close it."""
    config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(config.DB_PATH)
    try:
        conn.executescript(SCHEMA)
        _migrate(conn)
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


def save_response(buyer: Buyer, seconds_to_complete: float | None, step_seconds: dict | None = None) -> bool:
    """Store a response. Returns False if this respondent already submitted (nothing is overwritten).

    step_seconds: seconds spent on each step of the valuation (D-28), stored as JSON.
    """
    try:
        with connect() as conn:
            conn.execute(
                "INSERT INTO responses (respondent_id, submitted_at, start, end, values_json, seconds_to_complete, "
                "role, step_seconds_json) VALUES (?, ?, ?, ?, ?, ?, 'subletter', ?)",
                (buyer.id, datetime.now().isoformat(timespec="seconds"), buyer.start.isoformat(),
                 buyer.end.isoformat(), json.dumps(buyer.values), seconds_to_complete,
                 json.dumps({k: round(v, 1) for k, v in step_seconds.items()}) if step_seconds else None),
            )
    except sqlite3.IntegrityError:
        return False
    return True


def get_buyers() -> list[Buyer]:
    """Buyers in actual submission order (used as the observed FCFS arrival order).

    Rows are only ever inserted, so rowid order is submission order, even within one second.
    Sublessors' questionnaire rows are not buyers and are skipped.
    """
    with connect() as conn:
        rows = conn.execute("SELECT respondent_id, start, end, values_json FROM responses "
                            "WHERE role IS NULL OR role != 'sublessor' ORDER BY rowid").fetchall()
    return [Buyer(r[0], date.fromisoformat(r[1]), date.fromisoformat(r[2]), json.loads(r[3])) for r in rows]


def save_ratings(respondent_id: str, fairness: int, ease: int) -> None:
    """The round-1 ratings form. Kept so old databases and analyses still work; the app now uses
    save_questionnaire."""
    with connect() as conn:
        conn.execute("UPDATE responses SET likert_fairness = ?, likert_ease = ? WHERE respondent_id = ?",
                     (fairness, ease, respondent_id))


def save_questionnaire(respondent_id: str, answers: dict, listing: Listing | None = None,
                       seconds_to_complete: float | None = None) -> bool:
    """Store round-2 answers (keys from QUESTION_COLUMNS) for a respondent.

    For a subletter the row already exists (their valuation). For a sublessor, pass the listing they
    listed (and the seconds they spent listing it): a row with role 'sublessor' is created for them.
    Answers are saved once; returns False if this respondent already answered, or has no row.
    """
    unknown = set(answers) - set(QUESTION_COLUMNS)
    if unknown:
        raise ValueError(f"unknown questionnaire columns: {sorted(unknown)}")
    with connect() as conn:
        if listing is not None:
            conn.execute(
                "INSERT OR IGNORE INTO responses "
                "(respondent_id, submitted_at, start, end, values_json, role, listing_id, seconds_to_complete) "
                "VALUES (?, ?, ?, ?, '{}', 'sublessor', ?, ?)",
                (respondent_id, datetime.now().isoformat(timespec="seconds"), listing.start.isoformat(),
                 listing.end.isoformat(), listing.id, seconds_to_complete))
        fields = {**answers, "questionnaire_at": datetime.now().isoformat(timespec="seconds")}
        cur = conn.execute(
            f"UPDATE responses SET {', '.join(f'{k} = ?' for k in fields)} "
            "WHERE respondent_id = ? AND questionnaire_at IS NULL",
            (*fields.values(), respondent_id))
    return cur.rowcount == 1


def get_response_meta() -> list[dict]:
    """Per-respondent completion time, ratings and questionnaire answers, in submission order.

    The open-text answers are left out (see get_open_answers). Before writing anything to results/,
    drop the NOT_FOR_RESULTS columns (ids, and rents that can equal a private floor).
    """
    cols = ["respondent_id", "seconds_to_complete", "likert_fairness", "likert_ease",
            *[c for c in QUESTION_COLUMNS if c not in OPEN_TEXT_COLUMNS], *LOG_COLUMNS]
    with connect() as conn:
        rows = conn.execute(f"SELECT {', '.join(cols)} FROM responses ORDER BY rowid").fetchall()
    return [dict(zip(cols, r)) for r in rows]


def get_open_answers() -> list[dict]:
    """The open-text answers, for the admin page only (never written to results/)."""
    with connect() as conn:
        rows = conn.execute("SELECT respondent_id, role, open_hard, open_change FROM responses "
                            "WHERE COALESCE(open_hard, '') != '' OR COALESCE(open_change, '') != '' "
                            "ORDER BY rowid").fetchall()
    return [dict(respondent_id=r[0], role=r[1], hard_or_confusing=r[2], would_change=r[3]) for r in rows]


def results_open() -> bool:
    """Whether the admin has opened the Results page to participants (shared by every browser tab)."""
    with connect() as conn:
        row = conn.execute("SELECT value FROM settings WHERE key = 'results_open'").fetchone()
    return row is not None and row[0] == "1"


def set_results_open(is_open: bool) -> None:
    with connect() as conn:
        conn.execute("INSERT OR REPLACE INTO settings VALUES ('results_open', ?)", ("1" if is_open else "0",))


SYNTHETIC_ID = re.compile(r"S\d+")  # the demo batch's synthetic subletters; real respondents are R-xxxxxx


def synthetic_subletters() -> list[Buyer]:
    """The demo batch's synthetic subletters (S1..S12), if this batch holds them."""
    return [b for b in get_buyers() if SYNTHETIC_ID.fullmatch(b.id)]


def add_synthetic_demand(listing: Listing) -> int:
    """Demo batches only (D-27): the synthetic subletters also say what they'd pay for a place someone
    listed during a session, drawn from the same synthetic model as the demo batch (D-13). Without this,
    nobody but the real people who come later would ever want that place.

    Only synthetic rows (ids S1, S2, ...) are changed, and only by adding a value for this listing;
    a value already there is never replaced. Returns how many synthetic subletters would pay at least
    its lowest rent. In a batch without synthetic subletters it does nothing and returns 0.
    """
    from data.synthetic import value_for_new_listing

    buyers = [b for b in synthetic_subletters() if listing.id not in b.values]
    known = get_listings()
    keen = 0
    with connect() as conn:
        for b in buyers:
            v = value_for_new_listing(b, listing, known)
            conn.execute("UPDATE responses SET values_json = ? WHERE respondent_id = ?",
                         (json.dumps({**b.values, listing.id: v}), b.id))
            keen += v >= listing.floor
    return keen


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


EXAMPLE_ID = re.compile(r"X\d+")  # made-up example renters added to a real batch (D-30)


def example_renters() -> list[Buyer]:
    """The made-up example renters (X1, X2, ...) in this batch."""
    return [b for b in get_buyers() if EXAMPLE_ID.fullmatch(b.id)]


def add_example_renters(n: int = 30, seed: int = config.SEED) -> int:
    """Add n made-up example renters (ids X1..Xn) to the current batch's listings (D-30).

    They take part in the results like everyone else, so they change real participants' prices and
    places; E2 leaves them out (analysis/run_all.py). Refused on an empty batch, in the demo batch
    (which already has synthetic subletters), and if the batch already has example renters.
    Returns how many were added.
    """
    from data.synthetic import example_buyers

    listings = get_listings()
    if not listings:
        raise ValueError("load the listings first")
    if synthetic_subletters():
        raise ValueError("the demo batch already has synthetic subletters")
    if example_renters():
        raise ValueError("this batch already has example renters")
    buyers = example_buyers(listings, n, seed=seed)
    for b in buyers:
        save_response(b, None)
    return len(buyers)


def remove_example_renters() -> int:
    """Delete the example renters' rows; real rows are untouched. Returns how many were removed."""
    with connect() as conn:
        ids = [r[0] for r in conn.execute("SELECT respondent_id FROM responses")]
        gone = [i for i in ids if EXAMPLE_ID.fullmatch(i)]
        conn.executemany("DELETE FROM responses WHERE respondent_id = ?", [(i,) for i in gone])
    return len(gone)


def archive_batch() -> str | None:
    """Rename the batch database so the app starts empty. Returns the archive's file name, or None."""
    if not config.DB_PATH.exists():
        return None
    target = config.DB_PATH.with_name(f"{config.DB_PATH.stem}_{datetime.now():%Y%m%d_%H%M%S}.db")
    config.DB_PATH.rename(target)
    return target.name

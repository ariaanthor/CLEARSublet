"""Data model and bipartite graph construction.

Listings and buyers form a bipartite graph; buyer i and listing j are connected
only if their dates overlap by at least MIN_OVERLAP_DAYS. Rent floors act as
reserve prices: DGS runs on net values w_ij = v_ij - f_j with prices starting at 0.
"""

from __future__ import annotations

import csv
import json
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import networkx as nx
import numpy as np

from clearsublet import config

DUMMY_PREFIX = "_dummy"


@dataclass(frozen=True)
class Listing:
    id: str
    name: str
    start: date
    end: date
    posted_rent: int  # $/month, public
    floor: int  # $/month, private reserve price; never shown to buyers


@dataclass(frozen=True)
class Buyer:
    id: str  # pseudonymous respondent id
    start: date
    end: date
    values: dict[str, int] = field(default_factory=dict)  # listing_id -> $/month; 0 = not interested


def id_key(item_id: str) -> tuple:
    """Natural sort key so that L2 < L10."""
    return tuple(int(t) if t.isdigit() else t for t in re.split(r"(\d+)", item_id))


def overlap_days(a_start: date, a_end: date, b_start: date, b_end: date) -> int:
    return max(0, (min(a_end, b_end) - max(a_start, b_start)).days)


def default_floor(posted_rent: int, fraction: float = config.FLOOR_FRACTION) -> int:
    return round(fraction * posted_rent)


def listing_problems(listing: Listing) -> list[str]:
    """Reasons a listing can't enter the market; empty if it is valid.

    A floor of at least $1 keeps "not interested" ($0) below every floor, and a floor
    no higher than posted rent keeps FCFS (which charges posted rent) above the floor.
    """
    problems = []
    if listing.end <= listing.start:
        problems.append("the end date must be after the start date")
    if listing.posted_rent < 1:
        problems.append("posted rent must be at least $1")
    if not 1 <= listing.floor <= listing.posted_rent:
        problems.append("the floor must be between $1 and the posted rent")
    return problems


class Market:
    """A batch of listings and buyers with date-overlap edges."""

    def __init__(self, listings: list[Listing], buyers: list[Buyer],
                 min_overlap_days: int = config.MIN_OVERLAP_DAYS):
        self.listings = listings
        self.buyers = buyers
        self.min_overlap_days = min_overlap_days
        self.listing_by_id = {l.id: l for l in listings}
        self.buyer_by_id = {b.id: b for b in buyers}
        self._edges = {(b.id, l.id) for b in buyers for l in listings
                       if overlap_days(b.start, b.end, l.start, l.end) >= min_overlap_days}

    def compatible(self, buyer: Buyer, listing: Listing) -> bool:
        if buyer.id in self.buyer_by_id and listing.id in self.listing_by_id:
            return (buyer.id, listing.id) in self._edges
        return overlap_days(buyer.start, buyer.end, listing.start, listing.end) >= self.min_overlap_days

    def edges(self) -> list[tuple[str, str]]:
        return [(b.id, l.id) for b in self.buyers for l in self.listings if (b.id, l.id) in self._edges]

    def net_value(self, buyer: Buyer, listing: Listing) -> int | None:
        """w_ij = v_ij - f_j, or None if there is no edge."""
        if not self.compatible(buyer, listing):
            return None
        return buyer.values.get(listing.id, 0) - listing.floor

    def graph(self) -> nx.Graph:
        """Bipartite overlap graph; edge attribute `w` is the net value."""
        g = nx.Graph()
        g.add_nodes_from((b.id for b in self.buyers), bipartite=0)
        g.add_nodes_from((l.id for l in self.listings), bipartite=1)
        for b in self.buyers:
            for l in self.listings:
                w = self.net_value(b, l)
                if w is not None:
                    g.add_edge(b.id, l.id, w=w)
        return g

    def padded_net_matrix(self) -> tuple[np.ndarray, list[str], list[str]]:
        """Square matrix of net values with zero-value dummies padding the smaller side.

        Missing edges and negative net values are clipped to 0, so a buyer is
        never forced below the floor: a 0 entry is equivalent to staying unassigned.
        Returns (matrix, buyer_ids, listing_ids); dummy ids start with DUMMY_PREFIX.
        """
        n = max(len(self.buyers), len(self.listings))
        buyer_ids = [b.id for b in self.buyers] + [f"{DUMMY_PREFIX}_b{k}" for k in range(n - len(self.buyers))]
        listing_ids = [l.id for l in self.listings] + [f"{DUMMY_PREFIX}_l{k}" for k in range(n - len(self.listings))]
        m = np.zeros((n, n), dtype=int)
        for i, b in enumerate(self.buyers):
            for j, l in enumerate(self.listings):
                w = self.net_value(b, l)
                if w is not None and w > 0:
                    m[i, j] = w
        return m, buyer_ids, listing_ids


def load_listings(path: Path = config.LISTINGS_CSV) -> list[Listing]:
    """Load listings.csv; a blank floor becomes round(FLOOR_FRACTION * posted_rent).

    Raises ValueError naming every invalid row (see listing_problems) or duplicate id.
    """
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    listings, errors = [], []
    for r in rows:
        posted = int(r["posted_rent"])
        floor = int(r["floor"]) if r.get("floor", "").strip() else default_floor(posted)
        listing = Listing(
            id=r["id"].strip(),
            name=r["name"].strip(),
            start=date.fromisoformat(r["start"].strip()),
            end=date.fromisoformat(r["end"].strip()),
            posted_rent=posted,
            floor=floor,
        )
        errors += [f"{listing.id}: {p}" for p in listing_problems(listing)]
        if any(l.id == listing.id for l in listings):
            errors.append(f"{listing.id}: duplicate id")
        listings.append(listing)
    if errors:
        raise ValueError("; ".join(errors))
    return listings


def load_market_json(path: Path) -> tuple[Market, dict]:
    """Load a hand-checkable instance (see tests/fixtures/). Returns (market, expected outcome)."""
    raw = json.loads(Path(path).read_text())
    listings = [Listing(l["id"], l["name"], date.fromisoformat(l["start"]), date.fromisoformat(l["end"]),
                        l["posted_rent"], l["floor"]) for l in raw["listings"]]
    buyers = [Buyer(b["id"], date.fromisoformat(b["start"]), date.fromisoformat(b["end"]), b["values"])
              for b in raw["buyers"]]
    return Market(listings, buyers), raw.get("expected", {})

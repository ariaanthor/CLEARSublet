"""Data model and bipartite graph construction.

Listings and buyers form a bipartite graph; buyer i and listing j are connected
only if their dates overlap by at least MIN_OVERLAP_DAYS. Rent floors act as
reserve prices: DGS runs on net values w_ij = v_ij - f_j with prices starting at 0.
"""

from __future__ import annotations

import csv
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


def overlap_days(a_start: date, a_end: date, b_start: date, b_end: date) -> int:
    return max(0, (min(a_end, b_end) - max(a_start, b_start)).days)


def default_floor(posted_rent: int, fraction: float = config.FLOOR_FRACTION) -> int:
    return round(fraction * posted_rent)


class Market:
    """A batch of listings and buyers with date-overlap edges."""

    def __init__(self, listings: list[Listing], buyers: list[Buyer],
                 min_overlap_days: int = config.MIN_OVERLAP_DAYS):
        self.listings = listings
        self.buyers = buyers
        self.min_overlap_days = min_overlap_days
        self.listing_by_id = {l.id: l for l in listings}
        self.buyer_by_id = {b.id: b for b in buyers}

    def compatible(self, buyer: Buyer, listing: Listing) -> bool:
        return overlap_days(buyer.start, buyer.end, listing.start, listing.end) >= self.min_overlap_days

    def edges(self) -> list[tuple[str, str]]:
        return [(b.id, l.id) for b in self.buyers for l in self.listings if self.compatible(b, l)]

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
    """Load listings.csv; a blank floor becomes round(FLOOR_FRACTION * posted_rent)."""
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    listings = []
    for r in rows:
        posted = int(r["posted_rent"])
        floor = int(r["floor"]) if r.get("floor", "").strip() else default_floor(posted)
        listings.append(Listing(
            id=r["id"].strip(),
            name=r["name"].strip(),
            start=date.fromisoformat(r["start"].strip()),
            end=date.fromisoformat(r["end"].strip()),
            posted_rent=posted,
            floor=floor,
        ))
    return listings

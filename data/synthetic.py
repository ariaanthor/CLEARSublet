"""Synthetic market generator. Every output must be labeled `synthetic`.

Values = posted rent x lognormal noise (configurable spread); buyer dates are
sampled around the summer window; buyer-to-listing ratio and date-overlap density
are configurable so experiment E3 can sweep them.
"""

from __future__ import annotations

from clearsublet.market import Buyer, Listing


def generate(n_listings: int, buyer_ratio: float, overlap_density: float,
             value_spread: float = 0.2, floor_fraction: float | None = None,
             seed: int = 0) -> tuple[list[Listing], list[Buyer]]:
    """Return (listings, buyers) for one synthetic market.

    overlap_density: target fraction of (buyer, listing) pairs that are date-compatible.
    floor_fraction: if set, floor = round(floor_fraction * posted_rent); else config default.
    """
    raise NotImplementedError("M2: synthetic generator")

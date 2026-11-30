"""Synthetic market generator. Every output must be labeled `synthetic`.

Values = posted rent x lognormal noise (configurable spread); buyer dates are
sampled around the summer window; buyer-to-listing ratio and date-overlap density
are configurable so experiment E3 can sweep them. (D-13)

Dates: every listing and buyer window starts at SUMMER_START + u * season_days,
u ~ U(0, 1), and lasts 60-92 days (listings) or 45-92 days (buyers). A wider
season spreads windows apart, so fewer pairs overlap by MIN_OVERLAP_DAYS.
`overlap_density` is hit by bisecting on season_days.
"""

from __future__ import annotations

import zlib
from datetime import timedelta
from functools import lru_cache

import numpy as np

from clearsublet import config
from clearsublet.market import Buyer, Listing, Market, overlap_days

LISTING_DAYS = (60, 92)
BUYER_DAYS = (45, 92)
RENT_MEDIAN = 800  # $/month, a typical UIUC summer sublet
RENT_SPREAD = 0.25  # lognormal sigma across listings


def generate(n_listings: int, buyer_ratio: float, overlap_density: float,
             value_spread: float = 0.2, buyer_spread: float = 0.1,
             floor_fraction: float | None = None, seed: int = 0) -> tuple[list[Listing], list[Buyer]]:
    """Return (listings, buyers) for one synthetic market.

    overlap_density: target fraction of (buyer, listing) pairs that are date-compatible.
    value_spread: lognormal sigma of each buyer's per-listing taste.
    buyer_spread: lognormal sigma of each buyer's overall willingness to pay.
    floor_fraction: if set, floor = round(floor_fraction * posted_rent); else config default.
    Buyers value date-incompatible listings at 0, as the app records them.
    """
    rng = np.random.default_rng(seed)
    fraction = config.FLOOR_FRACTION if floor_fraction is None else floor_fraction
    season = _season_days_for(overlap_density)
    n_buyers = max(1, round(buyer_ratio * n_listings))

    listings = []
    for j in range(n_listings):
        start, end = _window(rng, season, LISTING_DAYS)
        rent = int(25 * round(RENT_MEDIAN * rng.lognormal(0, RENT_SPREAD) / 25))
        listings.append(Listing(f"L{j + 1}", f"Synthetic unit {j + 1}", start, end, rent, round(fraction * rent)))

    buyers = []
    for i in range(n_buyers):
        start, end = _window(rng, season, BUYER_DAYS)
        budget = rng.lognormal(0, buyer_spread)
        tastes = rng.lognormal(0, value_spread, size=n_listings)
        values = {l.id: int(round(l.posted_rent * budget * t))
                  if overlap_days(start, end, l.start, l.end) >= config.MIN_OVERLAP_DAYS else 0
                  for l, t in zip(listings, tastes)}
        buyers.append(Buyer(f"S{i + 1}", start, end, values))
    return listings, buyers


def value_for_new_listing(buyer: Buyer, listing: Listing, known: list[Listing], value_spread: float = 0.2,
                          buyer_spread: float = 0.1, seed: int = config.SEED) -> int:
    """A synthetic buyer's value for a listing added after the batch was generated (D-27).

    Same model as generate(): posted rent x the buyer's overall willingness x a fresh taste factor,
    and 0 if the dates overlap by less than MIN_OVERLAP_DAYS. The willingness factor isn't stored,
    so it is estimated from the buyer's existing values: exp(mean log(value / posted rent)) over the
    listings they value (the taste factors average out in log space). A buyer who values nothing yet
    draws a fresh one. The draw is seeded by the buyer and listing ids, so it is reproducible.
    """
    if overlap_days(buyer.start, buyer.end, listing.start, listing.end) < config.MIN_OVERLAP_DAYS:
        return 0
    rng = np.random.default_rng([seed, zlib.crc32(f"{buyer.id}|{listing.id}".encode())])
    ratios = [buyer.values[l.id] / l.posted_rent for l in known if buyer.values.get(l.id, 0) > 0]
    budget = float(np.exp(np.mean(np.log(ratios)))) if ratios else float(rng.lognormal(0, buyer_spread))
    return int(round(listing.posted_rent * budget * rng.lognormal(0, value_spread)))


EXAMPLE_SEASON_DAYS = 30  # example renters' windows start within this many days of the earliest listing


def example_buyers(listings: list[Listing], n: int = 30, value_spread: float = 0.2, buyer_spread: float = 0.1,
                   seed: int = config.SEED) -> list[Buyer]:
    """Made-up example renters (ids X1..Xn) for a real batch, so people can see an outcome with many renters (D-30).

    Same value model as generate(): posted rent x the renter's overall willingness x a per-place taste,
    and 0 for a place whose dates overlap theirs by less than MIN_OVERLAP_DAYS. Windows start within
    EXAMPLE_SEASON_DAYS of the earliest listing and last BUYER_DAYS, so most renters fit most places.
    """
    if not listings:
        raise ValueError("example renters need at least one listing")
    rng = np.random.default_rng([seed, n])
    first = min(l.start for l in listings)
    buyers = []
    for i in range(n):
        start = first + timedelta(days=int(rng.uniform(0, EXAMPLE_SEASON_DAYS)))
        end = start + timedelta(days=int(rng.integers(BUYER_DAYS[0], BUYER_DAYS[1] + 1)))
        budget = rng.lognormal(0, buyer_spread)
        tastes = rng.lognormal(0, value_spread, size=len(listings))
        values = {l.id: int(round(l.posted_rent * budget * t))
                  if overlap_days(start, end, l.start, l.end) >= config.MIN_OVERLAP_DAYS else 0
                  for l, t in zip(listings, tastes)}
        buyers.append(Buyer(f"X{i + 1}", start, end, values))
    return buyers


def edge_density(market: Market) -> float:
    pairs = len(market.buyers) * len(market.listings)
    return len(market.edges()) / pairs if pairs else 0.0


def _window(rng: np.random.Generator, season_days: float, length_days: tuple[int, int]):
    start = config.SUMMER_START + timedelta(days=int(rng.uniform(0, season_days)))
    return start, start + timedelta(days=int(rng.integers(length_days[0], length_days[1] + 1)))


@lru_cache(maxsize=None)
def _season_days_for(target: float) -> float:
    """Season width whose expected pair overlap density is `target` (bisection on a fixed sample)."""
    if not 0 < target <= 1:
        raise ValueError("overlap_density must be in (0, 1]")
    rng = np.random.default_rng(12345)
    n = 20_000
    u_l, u_b = rng.uniform(size=n), rng.uniform(size=n)
    len_l = rng.integers(LISTING_DAYS[0], LISTING_DAYS[1] + 1, size=n)
    len_b = rng.integers(BUYER_DAYS[0], BUYER_DAYS[1] + 1, size=n)

    def density(season: float) -> float:
        s_l, s_b = (u_l * season).astype(int), (u_b * season).astype(int)
        overlap = np.minimum(s_l + len_l, s_b + len_b) - np.maximum(s_l, s_b)
        return float(np.mean(overlap >= config.MIN_OVERLAP_DAYS))

    lo, hi = 0.0, 2000.0  # density(0) = 1, density(2000) ~ 0
    if density(lo) <= target:
        return lo
    while hi - lo > 0.5:
        mid = (lo + hi) / 2
        if density(mid) > target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2

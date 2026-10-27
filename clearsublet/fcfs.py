"""First-come-first-served baseline: what a GroupMe/Discord post implements.

Buyers arrive in some order. Each takes the remaining date-compatible listing with
the highest v_ij - posted_rent_j, provided that payoff is >= 0; ties go to the
lowest listing id. Price paid is the posted rent. (D-06)
"""

from __future__ import annotations

import re
from dataclasses import dataclass

import numpy as np

from clearsublet import config
from clearsublet.market import Market


@dataclass
class FCFSResult:
    order: list[str]  # buyer ids in arrival order
    assignment: dict[str, str | None]  # buyer id -> listing id or None
    prices: dict[str, int]  # listing id -> posted rent


def _id_key(listing_id: str) -> tuple:
    """Natural sort key so that L2 < L10."""
    return tuple(int(t) if t.isdigit() else t for t in re.split(r"(\d+)", listing_id))


def rankings(market: Market) -> dict[str, list[str]]:
    """Buyer id -> acceptable listing ids, best payoff first, lowest id first on ties."""
    ranked = {}
    for b in market.buyers:
        acceptable = [(b.values.get(l.id, 0) - l.posted_rent, l.id) for l in market.listings
                      if market.compatible(b, l) and b.values.get(l.id, 0) >= l.posted_rent]
        ranked[b.id] = [l_id for _, l_id in sorted(acceptable, key=lambda t: (-t[0], _id_key(t[1])))]
    return ranked


def run_fcfs(market: Market, order: list[str], ranked: dict[str, list[str]] | None = None) -> FCFSResult:
    """One FCFS outcome for a given arrival order (e.g. actual submission order).

    `ranked` (from rankings()) can be passed in to reuse it across many orders.
    """
    ranked = rankings(market) if ranked is None else ranked
    taken: set[str] = set()
    assignment: dict[str, str | None] = {}
    for buyer_id in order:
        choice = next((l_id for l_id in ranked[buyer_id] if l_id not in taken), None)
        assignment[buyer_id] = choice
        if choice is not None:
            taken.add(choice)
    return FCFSResult(order, assignment, {l.id: l.posted_rent for l in market.listings})


def run_fcfs_random(market: Market, n_orders: int = config.FCFS_ORDERS,
                    seed: int = config.SEED) -> list[FCFSResult]:
    """FCFS over n_orders uniformly random arrival orders."""
    rng = np.random.default_rng(seed)
    ids = [b.id for b in market.buyers]
    ranked = rankings(market)
    return [run_fcfs(market, [ids[k] for k in rng.permutation(len(ids))], ranked) for _ in range(n_orders)]

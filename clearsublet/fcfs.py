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


def run_fcfs(market: Market, order: list[str]) -> FCFSResult:
    """One FCFS outcome for a given arrival order (e.g. actual submission order)."""
    remaining = sorted(market.listings, key=lambda l: _id_key(l.id))
    assignment: dict[str, str | None] = {}
    for buyer_id in order:
        b = market.buyer_by_id[buyer_id]
        best, best_payoff = None, 0
        for l in remaining:  # in id order, so strict > keeps the lowest id on ties
            payoff = b.values.get(l.id, 0) - l.posted_rent
            if not market.compatible(b, l) or payoff < 0:
                continue
            if best is None or payoff > best_payoff:
                best, best_payoff = l, payoff
        assignment[buyer_id] = best.id if best else None
        if best:
            remaining.remove(best)
    return FCFSResult(order, assignment, {l.id: l.posted_rent for l in market.listings})


def run_fcfs_random(market: Market, n_orders: int = config.FCFS_ORDERS,
                    seed: int = config.SEED) -> list[FCFSResult]:
    """FCFS over n_orders uniformly random arrival orders."""
    rng = np.random.default_rng(seed)
    ids = [b.id for b in market.buyers]
    return [run_fcfs(market, list(rng.permutation(ids))) for _ in range(n_orders)]

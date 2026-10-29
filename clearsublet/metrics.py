"""Evaluation metrics shared by DGS and FCFS outcomes.

assignment: buyer id -> listing id or None
prices:     listing id -> price actually charged
"""

from __future__ import annotations

from clearsublet.market import Market


def total_surplus(market: Market, assignment: dict[str, str | None]) -> int:
    """Sum over matched pairs of (v_ij - f_j). Prices are transfers and cancel out."""
    total = 0
    for b_id, l_id in assignment.items():
        if l_id is not None:
            l = market.listing_by_id[l_id]
            total += market.buyer_by_id[b_id].values.get(l_id, 0) - l.floor
    return total


def buyer_payoffs(market: Market, assignment: dict[str, str | None],
                  prices: dict[str, int]) -> dict[str, int]:
    """v_ij - price_j for each buyer; 0 if unassigned."""
    return {b.id: (b.values.get(assignment[b.id], 0) - prices[assignment[b.id]])
            if assignment.get(b.id) is not None else 0
            for b in market.buyers}


def envy_count(market: Market, assignment: dict[str, str | None], prices: dict[str, int]) -> int:
    """Number of buyers who strictly prefer some other compatible listing at its price."""
    payoffs = buyer_payoffs(market, assignment, prices)
    envious = 0
    for b in market.buyers:
        if any(market.compatible(b, l) and l.id != assignment.get(b.id)
               and b.values.get(l.id, 0) - prices[l.id] > payoffs[b.id]
               for l in market.listings):
            envious += 1
    return envious


def surplus_split(market: Market, assignment: dict[str, str | None], prices: dict[str, int]) -> tuple[int, int]:
    """(sublessors' rent above their floors, subletters' value above the rent they pay); sums to total_surplus."""
    sublessors = subletters = 0
    for b_id, l_id in assignment.items():
        if l_id is not None:
            sublessors += prices[l_id] - market.listing_by_id[l_id].floor
            subletters += market.buyer_by_id[b_id].values.get(l_id, 0) - prices[l_id]
    return sublessors, subletters


def match_rate(market: Market, assignment: dict[str, str | None]) -> float:
    """Fraction of buyers who get a listing."""
    if not market.buyers:
        return 0.0
    return sum(assignment.get(b.id) is not None for b in market.buyers) / len(market.buyers)


def price_lift(market: Market, prices: dict[str, int]) -> dict[str, int]:
    """Listing id -> price - posted rent."""
    return {l.id: prices[l.id] - l.posted_rent for l in market.listings}


def gap_pct(dgs_surplus: float, fcfs_mean_surplus: float) -> float:
    """(DGS - FCFS mean) / DGS."""
    return 0.0 if dgs_surplus == 0 else (dgs_surplus - fcfs_mean_surplus) / dgs_surplus

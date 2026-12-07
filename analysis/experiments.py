"""Experiments for the report. Each returns a DataFrame; run_all.py saves CSVs and figures.

E2  pilot: DGS vs FCFS distribution on real listings + responses
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from clearsublet import config
from clearsublet.dgs import run_dgs
from clearsublet.explain import competitors
from clearsublet.fcfs import run_fcfs, run_fcfs_random
from clearsublet.market import Market
from clearsublet.metrics import buyer_payoffs, envy_count, gap_pct, match_rate, total_surplus

def edge_density(market: Market) -> float:
    """Share of (subletter, listing) pairs whose dates overlap enough."""
    pairs = len(market.buyers) * len(market.listings)
    return len(market.edges()) / pairs if pairs else 0.0


def evaluate(market: Market, n_orders: int = config.FCFS_ORDERS, seed: int = config.SEED) -> dict:
    """DGS vs the FCFS distribution on one market: the row every experiment reports."""
    dgs = run_dgs(market)
    fcfs = run_fcfs_random(market, n_orders, seed)
    dgs_surplus = total_surplus(market, dgs.assignment)
    fcfs_surplus = np.array([total_surplus(market, r.assignment) for r in fcfs])
    contested = [l for l in market.listings if dgs.prices[l.id] > l.floor]
    return {
        "n_buyers": len(market.buyers),
        "n_listings": len(market.listings),
        "edge_density": edge_density(market),
        "dgs_surplus": dgs_surplus,
        "fcfs_mean": fcfs_surplus.mean(),
        "fcfs_median": float(np.median(fcfs_surplus)),
        "fcfs_p5": float(np.percentile(fcfs_surplus, 5)),
        "fcfs_p95": float(np.percentile(fcfs_surplus, 95)),
        "gap_pct": 100 * gap_pct(dgs_surplus, fcfs_surplus.mean()),
        "dgs_envy": envy_count(market, dgs.assignment, dgs.prices),
        "fcfs_envy_mean": float(np.mean([envy_count(market, r.assignment, r.prices) for r in fcfs])),
        "dgs_match_rate": match_rate(market, dgs.assignment),
        "fcfs_match_rate_mean": float(np.mean([match_rate(market, r.assignment) for r in fcfs])),
        "dgs_rounds": len(dgs.rounds),
        "constricted_set_appeared": any(r.constricted_set for r in dgs.rounds),
        "contested_listings": len(contested),
    }


def e2_pilot(market: Market, submission_order: list[str],
             n_orders: int = config.FCFS_ORDERS) -> dict[str, pd.DataFrame]:
    """E2 on the real batch. Returns summary, FCFS surplus per random order, per-listing prices,
    and each respondent's gain under both mechanisms.

    Floors are private. A price that never rose equals the floor, so the per-listing table
    gives the lift over posted rent only for contested listings (price above floor).
    The gains table keeps respondent ids so run_all can join it to the ratings; it drops them before saving.
    """
    dgs = run_dgs(market)
    observed = run_fcfs(market, submission_order)
    dgs_gain = buyer_payoffs(market, dgs.assignment, dgs.prices)
    fcfs_gain = buyer_payoffs(market, observed.assignment, observed.prices)
    gains = pd.DataFrame([{"respondent_id": b, "dgs_gain": dgs_gain[b], "fcfs_gain_submission_order": fcfs_gain[b]}
                          for b in submission_order])
    summary = evaluate(market, n_orders)
    summary["fcfs_submission_order_surplus"] = total_surplus(market, observed.assignment)
    summary["fcfs_submission_order_envy"] = envy_count(market, observed.assignment, observed.prices)
    summary["fcfs_submission_order_gap_pct"] = 100 * gap_pct(summary["dgs_surplus"],
                                                             summary["fcfs_submission_order_surplus"])
    fcfs = run_fcfs_random(market, n_orders)
    orders = pd.DataFrame({"order": range(n_orders),
                           "fcfs_surplus": [total_surplus(market, r.assignment) for r in fcfs]})
    winners = {l: b for b, l in dgs.assignment.items() if l is not None}
    per_listing = pd.DataFrame([{
        "listing": l.id,
        "posted_rent": l.posted_rent,
        "assigned": l.id in winners,
        "contested": dgs.prices[l.id] > l.floor,
        "price_lift_over_posted": dgs.prices[l.id] - l.posted_rent if dgs.prices[l.id] > l.floor else None,
        "competitors": len(competitors(market, dgs, l.id)),
    } for l in market.listings])
    return {"summary": pd.DataFrame([summary]), "orders": orders, "listings": per_listing, "gains": gains}


def summarize(df: pd.DataFrame, by: str, cols: list[str]) -> pd.DataFrame:
    """Mean and 95% CI half-width of each column, per value of `by`."""
    g = df.groupby(by)[cols]
    out = g.mean().add_suffix("_mean")
    half = (1.96 * g.std(ddof=1) / np.sqrt(g.count())).add_suffix("_ci95")
    return pd.concat([out, half], axis=1).reset_index()

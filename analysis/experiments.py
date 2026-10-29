"""Experiments for the report. Each returns a DataFrame; run_all.py saves CSVs and figures.

E1  correctness: surplus / VCG-price / envy match rates over random instances
E2  pilot: DGS vs FCFS distribution on real listings + responses; until those exist,
    e2_synthetic runs pilot-sized synthetic batches
E3  network structure: FCFS gap % vs buyer-to-listing ratio and overlap density (synthetic)
E4  sensitivity: gap % under floor fractions 0.75 / 0.80 / 0.85 / 0.90 / 1.00 (synthetic)
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from clearsublet import config
from clearsublet.dgs import run_dgs
from clearsublet.explain import competitors
from clearsublet.fcfs import run_fcfs, run_fcfs_random
from clearsublet.market import Market
from clearsublet.metrics import buyer_payoffs, envy_count, gap_pct, match_rate, surplus_split, total_surplus
from clearsublet.vcg import optimal_surplus, vcg_prices
from data.synthetic import edge_density, generate

FLOOR_FRACTIONS = [0.75, 0.80, 0.85, 0.90, 1.00]

# Synthetic batch shape (D-13): 8 listings matches the proposal's 5-10 listing batch;
# ratio 1.5 matches its 10-15 respondents; density 0.6 is a mid-range default.
N_LISTINGS = 8
BASE_RATIO = 1.5
BASE_DENSITY = 0.6
E2_SEED = 1000  # first seed of the simulated-pilot batches, clear of the sweeps' seeds 0-199
RATIOS = [0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5, 3.0]
DENSITIES = [0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]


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


def e1_correctness(n_instances: int = 500, seed: int = 0) -> pd.DataFrame:
    """DGS vs the assignment optimum and VCG prices, for the minimal-set rule and the coarse ablation."""
    rng = np.random.default_rng(seed)
    markets = []
    for k in range(n_instances):
        n_listings = int(rng.integers(2, 11))
        markets.append(Market(*generate(
            n_listings=n_listings,
            buyer_ratio=float(rng.choice([0.5, 1.0, 1.5, 2.0, 3.0])),
            overlap_density=float(rng.uniform(0.2, 1.0)),
            value_spread=float(rng.choice([0.1, 0.2, 0.3])),
            floor_fraction=float(rng.choice(FLOOR_FRACTIONS)),
            seed=seed * 100_000 + k,
        )))
    reference = [(optimal_surplus(m)[0], vcg_prices(m)) for m in markets]

    rows = []
    for rule in ["minimal", "all-demanded"]:
        surplus_ok = prices_ok = envy_free = above_floor = 0
        overpriced_dollars = []
        for m, (best, vcg) in zip(markets, reference):
            r = run_dgs(m, rule=rule)
            surplus_ok += total_surplus(m, r.assignment) == best
            prices_ok += r.prices == vcg
            envy_free += envy_count(m, r.assignment, r.prices) == 0
            above_floor += any(r.prices[l.id] > l.floor for l in m.listings)
            overpriced_dollars.append(max(r.prices[l] - vcg[l] for l in vcg) if vcg else 0)
        rows.append({
            "rule": rule,
            "instances": n_instances,
            "instances_with_price_above_floor": above_floor,
            "surplus_optimal_rate": surplus_ok / n_instances,
            "vcg_price_match_rate": prices_ok / n_instances,
            "envy_free_rate": envy_free / n_instances,
            "max_overpricing_dollars": max(overpriced_dollars),
        })
    return pd.DataFrame(rows)


def _sweep(param: str, values: list[float], reps: int, n_orders: int, **fixed) -> pd.DataFrame:
    rows = []
    for v in values:
        kwargs = {"n_listings": N_LISTINGS, "buyer_ratio": BASE_RATIO, "overlap_density": BASE_DENSITY,
                  **fixed, param: v}
        for rep in range(reps):  # same seeds at every value: common random numbers
            market = Market(*generate(**kwargs, seed=rep))
            rows.append({param: v, "rep": rep, **evaluate(market, n_orders, seed=rep)})
    return pd.DataFrame(rows)


def e3_network_structure(reps: int = 100, n_orders: int = config.FCFS_ORDERS) -> pd.DataFrame:
    """Two one-at-a-time sweeps around the base batch: buyer-to-listing ratio, then overlap density."""
    ratio = _sweep("buyer_ratio", RATIOS, reps, n_orders).assign(sweep="buyer_ratio")
    density = _sweep("overlap_density", DENSITIES, reps, n_orders).assign(sweep="overlap_density")
    return pd.concat([ratio, density], ignore_index=True)


def e4_floor_sensitivity(reps: int = 200, n_orders: int = config.FCFS_ORDERS) -> pd.DataFrame:
    return _sweep("floor_fraction", FLOOR_FRACTIONS, reps, n_orders)


def e2_synthetic(reps: int = 200, n_orders: int = config.FCFS_ORDERS) -> pd.DataFrame:
    """E2 stand-in until pilot data exists: batches the size of the planned pilot (synthetic).

    Each row is one batch: the evaluate() row, who receives the surplus under each mechanism,
    and how contested listings are priced against posted rent. Seeds start at E2_SEED, so these
    batches are independent of the E3/E4 sweeps.
    """
    rows = []
    for rep in range(reps):
        market = Market(*generate(N_LISTINGS, BASE_RATIO, BASE_DENSITY, seed=E2_SEED + rep))
        dgs = run_dgs(market)
        fcfs_split = np.array([surplus_split(market, r.assignment, r.prices)
                               for r in run_fcfs_random(market, n_orders, seed=rep)])
        dgs_sublessors, dgs_subletters = surplus_split(market, dgs.assignment, dgs.prices)
        lifts = [dgs.prices[l.id] - l.posted_rent for l in market.listings if dgs.prices[l.id] > l.floor]
        rows.append({
            "rep": rep,
            **evaluate(market, n_orders, seed=rep),
            "dgs_sublessor_surplus": dgs_sublessors,
            "dgs_subletter_surplus": dgs_subletters,
            "fcfs_sublessor_surplus_mean": fcfs_split[:, 0].mean(),
            "fcfs_subletter_surplus_mean": fcfs_split[:, 1].mean(),
            "contested_above_posted": sum(x > 0 for x in lifts),
            "contested_lift_mean": float(np.mean(lifts)) if lifts else np.nan,
        })
    return pd.DataFrame(rows)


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

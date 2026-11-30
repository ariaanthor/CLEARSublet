"""Regenerate every result into results/.  Run from the repo root:  python -m analysis.run_all

Takes a few minutes; `--quick` runs tiny versions to check the pipeline end to end.
Every figure gets a CSV of the numbers it plots. Synthetic outputs say so in the file name and title.
"""

import argparse
import tempfile
from pathlib import Path

import pandas as pd

from analysis import experiments as E
from analysis import plots
from analysis import round2 as R2
from clearsublet import config
from clearsublet.dgs import run_dgs
from clearsublet.market import Market, load_market_json
from data.synthetic import generate

OUT = config.RESULTS_DIR
FIXTURE = config.ROOT / "tests" / "fixtures" / "ek_ch10.json"
SUMMARY_COLS = ["gap_pct", "fcfs_envy_mean", "dgs_match_rate", "fcfs_match_rate_mean",
                "edge_density", "contested_listings"]


def run_e1(quick: bool) -> None:
    df = E.e1_correctness(n_instances=50 if quick else 500)
    df.to_csv(OUT / "e1_correctness_synthetic.csv", index=False)
    print(df.to_string(index=False))


def run_e3(quick: bool) -> None:
    raw = E.e3_network_structure(reps=5 if quick else 100, n_orders=100 if quick else config.FCFS_ORDERS)
    raw.to_csv(OUT / "e3_network_structure_synthetic_raw.csv", index=False)
    sweeps = [
        ("buyer_ratio", "Subletters per listing", "FCFS loss vs. competition (synthetic)"),
        ("overlap_density", "Share of subletter-listing pairs whose dates overlap",
         "FCFS loss vs. date-overlap density (synthetic)"),
    ]
    summaries = {param: E.summarize(raw[raw.sweep == param], param, SUMMARY_COLS) for param, _, _ in sweeps}
    # The two panels sit side by side in the report (Figure 3), so they share a y-axis.
    ymax = 1.05 * max((s.gap_pct_mean + s.gap_pct_ci95).max() for s in summaries.values())
    for param, xlabel, title in sweeps:
        summary = summaries[param]
        summary.to_csv(OUT / f"e3_{param}_synthetic.csv", index=False)
        plots.gap_sweep(summary, param, OUT / f"e3_{param}_synthetic.png", title, xlabel, ymax=ymax)
        print(summary[[param, "gap_pct_mean", "gap_pct_ci95", "fcfs_envy_mean_mean"]].round(2).to_string(index=False))


def run_e4(quick: bool) -> None:
    raw = E.e4_floor_sensitivity(reps=5 if quick else 200, n_orders=100 if quick else config.FCFS_ORDERS)
    raw.to_csv(OUT / "e4_floor_sensitivity_synthetic_raw.csv", index=False)
    summary = E.summarize(raw, "floor_fraction", SUMMARY_COLS)
    summary.to_csv(OUT / "e4_floor_sensitivity_synthetic.csv", index=False)
    plots.gap_sweep(summary, "floor_fraction", OUT / "e4_floor_sensitivity_synthetic.png",
                    "FCFS loss vs. rent-floor rule (synthetic)", "Rent floor as a fraction of posted rent")
    print(summary[["floor_fraction", "gap_pct_mean", "gap_pct_ci95", "dgs_match_rate_mean",
                   "fcfs_match_rate_mean_mean"]].round(3).to_string(index=False))


def for_results(df: pd.DataFrame) -> pd.DataFrame:
    """Drop what must never reach results/: respondent ids, and rents that can equal a private floor (D-16, D-28)."""
    from app import storage

    return df.drop(columns=list(storage.NOT_FOR_RESULTS), errors="ignore")


def holds_demo_batch(buyers) -> bool:
    """True if the batch holds the synthetic demo subletters (S1, S2, ...), as round-2 sessions do (D-27)."""
    from app import storage

    return any(storage.SYNTHETIC_ID.fullmatch(b.id) for b in buyers)


def _e2_from_db(prefix: str, title: str, quick: bool) -> None:
    """E2 on whatever batch is in the app's database (config.DB_PATH); writes results/<prefix>_*."""
    from app import storage  # imported here so the other steps never create the database

    listings, everyone = storage.get_listings(), storage.get_buyers()
    # Made-up example renters (D-30) are shown to participants but never analyzed as real responses.
    buyers = [b for b in everyone if not storage.EXAMPLE_ID.fullmatch(b.id)]
    if len(buyers) < len(everyone):
        print(f"left out {len(everyone) - len(buyers)} example renters (X1, X2, ...); E2 uses real respondents only")
    if not listings or not buyers:
        print(f"skipped: {len(listings)} listings, {len(buyers)} responses")
        return
    market = Market(listings, buyers)
    out = E.e2_pilot(market, [b.id for b in buyers], n_orders=100 if quick else config.FCFS_ORDERS)
    meta = pd.DataFrame(storage.get_response_meta())
    meta = meta[~meta.respondent_id.str.fullmatch(storage.EXAMPLE_ID.pattern)]
    # Ratings and round-2 answers next to each respondent's own gains, so E2 can check whether ratings
    # track personal benefit. People who listed a place (role 'sublessor') keep their answers but get no
    # gain here: price minus their floor next to the listing prices could give the floor away (D-16).
    # Open-text answers never reach this table (storage.get_response_meta leaves them out).
    responses = meta.merge(out.pop("gains"), on="respondent_id", how="left")
    out["responses"] = for_results(responses)
    for name, df in out.items():
        df.to_csv(OUT / f"{prefix}_{name}.csv", index=False)
    s = out["summary"].iloc[0]
    plots.surplus_histogram(out["orders"]["fcfs_surplus"], s["dgs_surplus"], OUT / f"{prefix}_surplus.png",
                            f"{title}: {len(buyers)} respondents, {len(listings)} listings",
                            submission_surplus=s["fcfs_submission_order_surplus"])
    times = meta.seconds_to_complete.dropna()
    print(f"DGS ${s.dgs_surplus:.0f}, FCFS mean ${s.fcfs_mean:.0f} (gap {s.gap_pct:.1f}%), "
          f"submission order ${s.fcfs_submission_order_surplus:.0f}"
          + (f"; median completion {times.median() / 60:.1f} min" if len(times) else ""))


def run_e2(quick: bool) -> None:
    """Pilot results from the app's database. Skipped until listings and responses exist."""
    if not config.DB_PATH.exists():
        print("skipped: no pilot database yet (data/responses/clearsublet.db)")
        return
    from app import storage

    if holds_demo_batch(storage.get_buyers()):  # never label synthetic subletters as the real pilot
        print("skipped: this database holds the synthetic demo batch (round-2 sessions); E2 runs on real "
              "batches only. Use --only r2 for the round-2 answers.")
        return
    _e2_from_db("e2_pilot", "Pilot batch", quick)


def run_e2_synthetic(quick: bool) -> None:
    """E2 on pilot-sized synthetic batches, until real listings and responses exist."""
    raw = E.e2_synthetic(reps=20 if quick else 200, n_orders=100 if quick else config.FCFS_ORDERS)
    raw.to_csv(OUT / "e2_synthetic_batches.csv", index=False)
    cols = ["gap_pct", "dgs_envy", "fcfs_envy_mean", "dgs_match_rate", "fcfs_match_rate_mean",
            "contested_listings", "contested_above_posted", "contested_lift_mean",
            "dgs_sublessor_surplus", "fcfs_sublessor_surplus_mean",
            "dgs_subletter_surplus", "fcfs_subletter_surplus_mean", "dgs_surplus", "fcfs_mean"]
    summary = E.summarize(raw.assign(batch="all"), "batch", cols)
    summary.to_csv(OUT / "e2_synthetic_summary_over_batches.csv", index=False)
    print(summary.T.round(2).to_string(header=False))

    # The first of those batches, end to end through the app's storage exactly as the pilot will run,
    # in a throwaway database. Arrival order is the generator's order, which is independent of values.
    listings, buyers = generate(E.N_LISTINGS, E.BASE_RATIO, E.BASE_DENSITY, seed=E.E2_SEED)
    from app import storage

    real_db = config.DB_PATH
    with tempfile.TemporaryDirectory() as tmp:
        config.DB_PATH = Path(tmp) / "synthetic.db"
        try:
            for l in listings:
                storage.save_listing(l)
            for b in buyers:
                storage.save_response(b, None)
            _e2_from_db("e2_synthetic", "Synthetic pilot-sized batch", quick)
        finally:
            config.DB_PATH = real_db


def run_round2(quick: bool) -> None:
    """Round 2 (understanding and fairness) from the app's database. Skipped until someone has answered."""
    if not config.DB_PATH.exists():
        print("skipped: no database yet (data/responses/clearsublet.db)")
        return
    from app import storage  # imported here so the other steps never create the database

    meta = storage.get_response_meta()
    if not any(m["questionnaire_at"] for m in meta):
        print("skipped: nobody has answered the round-2 questions yet")
        return
    listings, buyers = storage.get_listings(), storage.get_buyers()
    market = Market(listings, buyers) if listings and buyers else None
    out = R2.summarize(meta, market)
    for name, df in out.items():
        for_results(df).to_csv(OUT / f"r2_{name}.csv", index=False)  # aggregates and id-free rows (D-16, D-26)
    rows = out.get("fairness_vs_gain")
    if rows is not None and len(rows):
        plots.fairness_vs_gain(rows, OUT / "r2_fairness_vs_gain.png",
                               f"Round 2: fairness vs. own gain ({len(rows)} "
                               f"{'person' if len(rows) == 1 else 'people'} who needed a place)")
    print(out["comprehension"].round(2).to_string(index=False))
    print(out["umux"].round(1).to_string(index=False))


def _figure_round(market: Market, min_buyers: int = 3, min_listings: int = 2):
    """First DGS round whose constricted set is big enough to be worth drawing."""
    return next((r for r in run_dgs(market).rounds
                 if len(r.constricted_set) >= min_buyers and len(r.neighborhood) >= min_listings), None)


def run_network_figures() -> None:
    ek, _ = load_market_json(FIXTURE)
    figures = {"ek_ch10": (run_dgs(ek).rounds[0], "E&K Ch. 10 example, round 0")}
    for seed in range(1000):
        log = _figure_round(Market(*generate(n_listings=4, buyer_ratio=1.25, overlap_density=0.8, seed=seed)))
        if log is not None:
            figures["synthetic"] = (log, f"Synthetic batch (seed {seed}), DGS round {log.round}")
            break
    for name, (log, title) in figures.items():
        plots.constricted_set_figure(log, OUT / f"fig_constricted_set_{name}.png", title)
        pd.DataFrame([{"buyer": b, "listing": l, "net_price": log.prices[l],
                       "in_matching": log.matching.get(b) == l,
                       "buyer_constricted": b in log.constricted_set,
                       "listing_price_rises": l in log.neighborhood}
                      for b, l in log.preferred_edges]).to_csv(OUT / f"fig_constricted_set_{name}.csv", index=False)
        print(f"fig_constricted_set_{name}: round {log.round}, constricted {log.constricted_set}, "
              f"raise {log.neighborhood} by {log.step}")


STEPS = {"e1": run_e1, "e2": run_e2, "e2s": run_e2_synthetic, "e3": run_e3, "e4": run_e4, "r2": run_round2, "figures": lambda quick: run_network_figures()}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true", help="tiny runs to check the pipeline")
    parser.add_argument("--only", choices=list(STEPS), nargs="+", help="run only these steps")
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    for name in args.only or STEPS:
        print(f"== {name}")
        STEPS[name](args.quick)


if __name__ == "__main__":
    main()

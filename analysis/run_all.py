"""Regenerate every result into results/.  Run from the repo root:  python -m analysis.run_all

Takes a few minutes; `--quick` runs tiny versions to check the pipeline end to end.
Every figure gets a CSV of the numbers it plots.
"""

import argparse

import pandas as pd

from analysis import experiments as E
from analysis import plots
from analysis import round2 as R2
from clearsublet import config
from clearsublet.dgs import run_dgs
from clearsublet.market import Market, load_market_json

OUT = config.RESULTS_DIR
FIXTURE = config.ROOT / "tests" / "fixtures" / "ek_ch10.json"


def for_results(df: pd.DataFrame) -> pd.DataFrame:
    """Drop what must never reach results/: respondent ids, and rents that can equal a private floor (D-16, D-28)."""
    from app import storage

    return df.drop(columns=list(storage.NOT_FOR_RESULTS), errors="ignore")


def _e2_from_db(prefix: str, title: str, quick: bool) -> None:
    """E2 on whatever batch is in the app's database (config.DB_PATH); writes results/<prefix>_*."""
    from app import storage  # imported here so the other steps never create the database

    listings, buyers = storage.get_listings(), storage.get_buyers()
    # Example renters (D-30) count in E2 like every other respondent (D-31).
    n_examples = sum(bool(storage.EXAMPLE_ID.fullmatch(b.id)) for b in buyers)
    if n_examples:
        print(f"includes {n_examples} example renters (X1, X2, ...)")
    if not listings or not buyers:
        print(f"skipped: {len(listings)} listings, {len(buyers)} responses")
        return
    market = Market(listings, buyers)
    out = E.e2_pilot(market, [b.id for b in buyers], n_orders=100 if quick else config.FCFS_ORDERS)
    meta = pd.DataFrame(storage.get_response_meta())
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
    _e2_from_db("e2_pilot", "Pilot batch", quick)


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


def run_network_figures() -> None:
    ek, _ = load_market_json(FIXTURE)
    figures = {"ek_ch10": (run_dgs(ek).rounds[0], "E&K Ch. 10 example, round 0")}
    for name, (log, title) in figures.items():
        plots.constricted_set_figure(log, OUT / f"fig_constricted_set_{name}.png", title)
        pd.DataFrame([{"buyer": b, "listing": l, "net_price": log.prices[l],
                       "in_matching": log.matching.get(b) == l,
                       "buyer_constricted": b in log.constricted_set,
                       "listing_price_rises": l in log.neighborhood}
                      for b, l in log.preferred_edges]).to_csv(OUT / f"fig_constricted_set_{name}.csv", index=False)
        print(f"fig_constricted_set_{name}: round {log.round}, constricted {log.constricted_set}, "
              f"raise {log.neighborhood} by {log.step}")


STEPS = {"e2": run_e2, "r2": run_round2, "figures": lambda quick: run_network_figures()}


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

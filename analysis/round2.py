"""Round 2 (understanding and fairness, FINAL_PLAN.md §5 B4) from the app's database. D-26.

Reads the questionnaire answers stored by the Results page (D-24) and writes aggregates only:
no respondent ids, no floors, no open text. With 5-8 people the point is to describe the pattern,
so there are no significance tests.

- comprehension: share right per question, by side.
- ratings: every 1-5 and 1-7 item, by side: n, mean, median, and how many picked each point.
- umux: UMUX-Lite per side, as 0-100 and as the SUS-equivalent from Lewis, Utesch & Maher (2013).
- fairness vs. gain: for people who needed a place, how their fairness ratings line up with how
  much better or worse they did under ClearSublet than under GroupMe. GroupMe is the mean over the
  random reply orders, as the Results page shows it (D-27), and both gains are the ones the person
  saw when they answered (D-28); a row saved without them falls back to the final batch.
- times: median minutes on the valuation, on each kind of step, on the listing form, and on the
  results page (D-28).
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from clearsublet.dgs import run_dgs
from clearsublet.fcfs import run_fcfs_random
from clearsublet.market import Market
from clearsublet.metrics import buyer_payoffs

COMPREHENSION = {
    "q_reason": "Why did your place cost what it did? (own price reason)",
    "q_higher": "Typing a higher number would not raise your rent",
    "q_above": "Prices above listed rent mean more than one person wanted the place",
    "q_floor": "ClearSublet never rents below your lowest rent (people leaving a place)",
}
SCALES = {
    "fair_outcome": ("Outcome fairness", 5),
    "fair_procedure": ("Procedural fairness", 5),
    "fair_above_rent": ("Prices above listed rent are fair", 5),
    "prefer_over_groupme": ("Would use ClearSublet over GroupMe", 5),
    "umux_capabilities": ("UMUX-Lite: does what I need", 7),
    "umux_easy": ("UMUX-Lite: easy to use", 7),
}
SIDE = {"subletter": "needs a place", "sublessor": "leaving a place"}
ROUND1_USABILITY = 3.5  # round 1's informal 1-5 usability average (FEEDBACK.md), the baseline


def answered(meta: pd.DataFrame) -> pd.DataFrame:
    """Rows with round-2 answers, with a readable side column (old rows without a role are subletters)."""
    df = meta[meta.questionnaire_at.notna()].copy()
    df["side"] = df.role.fillna("subletter").map(SIDE)
    return df


def _by_side(df: pd.DataFrame):
    yield "all", df
    for side in SIDE.values():
        part = df[df.side == side]
        if len(part):
            yield side, part


def comprehension(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for side, part in _by_side(df):
        for col, question in COMPREHENSION.items():
            asked = part[f"{col}_correct"].dropna()
            if len(asked):
                rows.append({"side": side, "question": col, "text": question, "n_asked": len(asked),
                             "n_right": int(asked.sum()), "share_right": asked.mean()})
    return pd.DataFrame(rows)


def ratings(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for side, part in _by_side(df):
        for col, (text, points) in SCALES.items():
            x = part[col].dropna().astype(int)
            if len(x):
                rows.append({"side": side, "item": col, "text": text, "scale_max": points, "n": len(x),
                             "mean": x.mean(), "median": x.median(),
                             **{f"n_{k}": int((x == k).sum()) for k in range(1, points + 1)}})
    return pd.DataFrame(rows)


def umux_lite(df: pd.DataFrame) -> pd.DataFrame:
    """UMUX-Lite = (item1 - 1 + item2 - 1) / 12 * 100; SUS-equivalent = 0.65 * that + 22.9."""
    rows = []
    for side, part in _by_side(df):
        both = part[["umux_capabilities", "umux_easy"]].dropna()
        if len(both):
            score = (both.umux_capabilities - 1 + both.umux_easy - 1) / 12 * 100
            rows.append({"side": side, "n": len(score), "umux_lite_mean": score.mean(),
                         "umux_lite_median": score.median(), "sus_equivalent_mean": (0.65 * score + 22.9).mean(),
                         "round1_usability_1to5": ROUND1_USABILITY})
    return pd.DataFrame(rows)


def gains(market: Market) -> pd.DataFrame:
    """Each buyer's gain in the final batch: under ClearSublet, and the mean under GroupMe over the same
    seeded random reply orders the Results page uses (ids kept for the join). Only a fallback for rows
    saved without the gains the person was shown."""
    dgs = run_dgs(market)
    g_dgs = buyer_payoffs(market, dgs.assignment, dgs.prices)
    runs = run_fcfs_random(market)
    mean_fcfs = {b.id: np.mean([buyer_payoffs(market, r.assignment, r.prices)[b.id] for r in runs])
                 for b in market.buyers} if runs else {}
    return pd.DataFrame([{"respondent_id": b.id, "final_dgs_gain": g_dgs[b.id],
                          "final_groupme_gain": mean_fcfs.get(b.id, 0.0),
                          "final_got_place": dgs.assignment[b.id] is not None} for b in market.buyers])


def fairness_vs_gain(df: pd.DataFrame, gain: pd.DataFrame | None) -> pd.DataFrame:
    """People who needed a place: their fairness ratings next to (ClearSublet gain - GroupMe gain).
    Sorted by that difference, ids dropped, so rows can't be matched back to the submission order."""
    rows = df[df.side == SIDE["subletter"]].copy()
    if gain is not None:
        rows = rows.merge(gain, on="respondent_id", how="left")
    else:
        rows[["final_dgs_gain", "final_groupme_gain", "final_got_place"]] = np.nan
    seen = rows.shown_gain.notna() & rows.shown_groupme_gain.notna()
    rows["gain_difference"] = np.where(seen, rows.shown_gain - rows.shown_groupme_gain,
                                       rows.final_dgs_gain - rows.final_groupme_gain)
    rows["gain_source"] = np.where(seen, "as shown", "final batch")
    rows["got_place"] = np.where(seen, rows.shown_listing.notna(), rows.final_got_place)
    rows["groupme_place_share"] = rows.shown_groupme_share
    cols = ["gain_difference", "gain_source", "got_place", "groupme_place_share", "fair_outcome", "fair_procedure",
            "fair_above_rent", "prefer_over_groupme", "q_reason_correct", "q_higher_correct", "q_above_correct"]
    rows = rows[rows.gain_difference.notna()]
    return rows[cols].sort_values(["gain_difference", "fair_outcome"]).reset_index(drop=True)


def _median_minutes(x) -> float:
    x = pd.Series(x, dtype=float).dropna()
    return round(x.median() / 60, 2) if len(x) else np.nan


def times(df: pd.DataFrame) -> pd.DataFrame:
    """Median minutes per side: whole valuation or listing, the results page, and each kind of step."""
    rows = []
    for side, part in _by_side(df):
        steps = [json.loads(s) for s in part.step_seconds_json.dropna()] if "step_seconds_json" in part else []
        per_kind = {"dates": [], "place (one screen)": [], "check": []}
        for st in steps:
            for key, sec in st.items():
                per_kind["dates" if key == "dates" else "check" if key == "review" else "place (one screen)"].append(sec)
        measures = [("valuation or listing, whole", part.seconds_to_complete),
                    ("results page and questions", part.results_seconds),
                    *[(f"step: {k}", v) for k, v in per_kind.items()]]
        for what, x in measures:
            x = pd.Series(x, dtype=float).dropna()
            if len(x):
                rows.append({"side": side, "measure": what, "n": len(x), "median_minutes": _median_minutes(x)})
    return pd.DataFrame(rows)


def summarize(meta: list[dict], market: Market | None) -> dict[str, pd.DataFrame]:
    """Every round-2 table. meta is storage.get_response_meta(); market is the batch (None if empty)."""
    df = answered(pd.DataFrame(meta))
    gain = gains(market) if market is not None and market.buyers else None
    return {"comprehension": comprehension(df), "ratings": ratings(df), "umux": umux_lite(df),
            "fairness_vs_gain": fairness_vs_gain(df, gain), "times": times(df)}

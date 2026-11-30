"""Summarize the rent survey's Google Form export and suggest RENT_MEDIAN / RENT_SPREAD (D-13, D-26).

Run from the repo root, with the CSV downloaded from Google Forms (keep it in data/responses/,
which is git-ignored):

    python -m data.calibrate_rents data/responses/rent_survey.csv

It prints the suggested values and writes aggregates only to results/rent_survey_summary.csv
(no rows, no free text). It never edits data/synthetic.py: changing the rent model changes every
synthetic number in the report, so the author does that on purpose, then reruns
`python -m analysis.run_all` and updates the quoted numbers.

Columns are found by the question wording in surveys/rent_survey.md, so small edits to the
form's wording are fine as long as these key phrases stay.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import numpy as np
import pandas as pd

from clearsublet import config

COLUMNS = {  # key phrase in the Google Forms column header -> short name
    "uiuc student": "student",
    "where do you live": "housing",
    "rent each month": "rent",
    "how many bedrooms": "bedrooms",
    "ever sublet your place": "has_sublet",
    "rented someone else": "has_rented_sublet",
    "next summer": "next_summer",
    "where did you look": "channels",
    "how long did it take": "time_to_find",
}
RENT_RANGE = (100, 5000)  # outside this, an answer is a typo or a whole-building figure; it is dropped


def find_columns(df: pd.DataFrame) -> dict[str, str]:
    found = {}
    for phrase, short in COLUMNS.items():
        hits = [c for c in df.columns if phrase in c.lower()]
        if hits:
            found[short] = hits[0]
    if "rent" not in found:
        raise ValueError("no rent column found; expected a header containing 'rent each month'")
    return found


def parse_rent(value) -> float | None:
    """'$650', '650/mo', '1,050' -> a number; anything without a number -> None."""
    m = re.search(r"\d[\d,]*(?:\.\d+)?", str(value))
    return float(m.group().replace(",", "")) if m else None


def lognormal_fit(rents: pd.Series) -> tuple[float, float]:
    """Median and sigma of log(rent), the two parameters of the synthetic rent model."""
    logs = np.log(rents)
    return float(np.exp(np.median(logs))), float(logs.std(ddof=1)) if len(logs) > 1 else float("nan")


def summarize(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    cols = find_columns(df)
    data = df.rename(columns={v: k for k, v in cols.items()})
    if "student" in data:
        data = data[data.student.astype(str).str.strip().str.lower() == "yes"]
    rents = data.rent.map(parse_rent).dropna()
    rents = rents[rents.between(*RENT_RANGE)]
    rows = [("respondents (UIUC students)", len(data)), ("rents used", len(rents)),
            ("rents dropped (blank, unreadable or out of range)", len(data) - len(rents))]
    fit = {}
    if len(rents):
        median, sigma = lognormal_fit(rents)
        fit = {"RENT_MEDIAN": int(25 * round(median / 25)), "RENT_SPREAD": round(sigma, 2)}
        rows += [("rent median", float(rents.median())), ("rent 25th percentile", float(rents.quantile(0.25))),
                 ("rent 75th percentile", float(rents.quantile(0.75))), ("log-rent sigma", sigma)]
    for short in ("housing", "bedrooms", "has_sublet", "has_rented_sublet", "next_summer", "time_to_find"):
        if short in data:
            for answer, share in data[short].dropna().value_counts(normalize=True).items():
                rows.append((f"{short}: {answer}", share))
    if "channels" in data:  # checkboxes: Google Forms joins the picks with ", "
        picks = data.channels.dropna().str.split(", ").explode()
        for answer, n in picks.value_counts().items():
            rows.append((f"channels: {answer} (share of respondents)", n / len(data)))
    return pd.DataFrame(rows, columns=["measure", "value"]), fit


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("csv", type=Path, help="the Google Forms CSV export")
    args = parser.parse_args()
    summary, fit = summarize(pd.read_csv(args.csv))
    out = config.RESULTS_DIR / "rent_survey_summary.csv"
    summary.to_csv(out, index=False)
    print(summary.to_string(index=False))
    print(f"\nwrote {out}")
    if fit:
        print(f"\nSuggested for data/synthetic.py (now RENT_MEDIAN = 800, RENT_SPREAD = 0.25):\n"
              f"    RENT_MEDIAN = {fit['RENT_MEDIAN']}\n    RENT_SPREAD = {fit['RENT_SPREAD']}\n"
              "Change them by hand, record it in DECISIONS.md (D-13), then rerun `python -m analysis.run_all`.")


if __name__ == "__main__":
    main()

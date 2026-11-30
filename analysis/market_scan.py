"""Summarize the public listing scan in data/market_scan/ (D-29).

    python -m analysis.market_scan [data/market_scan/listings_2026-11-30.csv]

Writes results/market_scan_summary.csv and prints the same tables. It compares the sublet
asking rents with the synthetic model's placeholders (RENT_MEDIAN, RENT_SPREAD in
data/synthetic.py) and with the 75% floor placeholder (D-05), but never edits either.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

DEFAULT = Path("data/market_scan/listings_2026-11-30.csv")
OUT = Path("results/market_scan_summary.csv")


def _stats(rents: pd.Series) -> dict:
    r = rents.dropna().astype(float)
    if r.empty:
        return {"n": 0}
    return {"n": len(r), "median": r.median(), "q1": r.quantile(0.25), "q3": r.quantile(0.75),
            "min": r.min(), "max": r.max(),
            "log_sd": float(np.std(np.log(r), ddof=1)) if len(r) > 1 else np.nan}


def summarize(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    sub = df[df.kind == "sublet"]
    lease = df[(df.kind == "lease_asking") & (df.verified == "Y")]
    groups = {
        "sublet: all": sub,
        "sublet: open, covers summer 2027": sub[(sub.status == "open") & (sub.covers_summer_2027 == "Y")],
        "sublet: room in shared unit": sub[sub.room_or_unit == "room"],
        "sublet: whole unit (studio/1BR+)": sub[sub.room_or_unit == "unit"],
    }
    for area, g in sub.groupby("area"):
        groups[f"sublet area: {area}"] = g
    groups["lease asking (verified): all"] = lease
    for area, g in lease.groupby("area"):
        groups[f"lease asking area: {area}"] = g
    for name, g in groups.items():
        rows.append({"group": name, **_stats(g["rent"])})
    both = sub.dropna(subset=["rent", "lease_rent"])
    ratio = (both.rent / both.lease_rent)
    rows.append({"group": "sublet rent / lease rent (both posted)", "n": len(ratio),
                 "median": ratio.median(), "q1": ratio.quantile(0.25), "q3": ratio.quantile(0.75),
                 "min": ratio.min(), "max": ratio.max()})
    return pd.DataFrame(rows)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("csv", nargs="?", type=Path, default=DEFAULT)
    args = ap.parse_args()
    df = pd.read_csv(args.csv)
    out = summarize(df)
    OUT.parent.mkdir(exist_ok=True)
    out.round(3).to_csv(OUT, index=False)
    with pd.option_context("display.width", 140, "display.max_columns", 20):
        print(out.round(2).to_string(index=False))
    print(f"\nWrote {OUT}. Synthetic placeholders now: RENT_MEDIAN = 800, RENT_SPREAD = 0.25; floor = 0.75 x posted.")


if __name__ == "__main__":
    main()

"""Score the chat-administered round-2 responses (surveys/round2_async.md).

These people answered questions about one worked example (they tried the app only informally,
unrecorded), so they are scored and reported apart from the in-app round 2 (analysis/round2.py),
and have no UMUX-Lite.
A skipped item is left out of that item's n; "Not sure" counts as wrong.

    python -m analysis.round2_chat [path/to/round2_chat.csv]
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / "data" / "responses" / "round2_chat.csv"
OUT = ROOT / "results"

KEY = {"q1_answer": "wanted", "q2_answer": "No", "q3_answer": "wanted", "q4_answer": "No"}
LABEL = {"q1_answer": "Q1 why A cost $930", "q2_answer": "Q2 higher bid -> pay more?",
         "q3_answer": "Q3 why above listed rent", "q4_answer": "Q4 below lowest rent?"}
LIKERT = ["fair_outcome", "fair_procedure", "fair_above_rent", "prefer_over_groupme"]


def score(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    comp = []
    for col, right in KEY.items():
        answered = df[col].dropna()
        comp.append(dict(item=LABEL[col], n=len(answered), correct=int((answered == right).sum()),
                         share_correct=round((answered == right).mean(), 2) if len(answered) else None))
    comp = pd.DataFrame(comp)

    rows = []
    for col in LIKERT:
        s = df[col].dropna().astype(int)
        rows.append(dict(item=col, n=len(s), median=s.median(), mean=round(s.mean(), 2),
                         **{f"n_{k}": int((s == k).sum()) for k in range(1, 6)}))
    likert = pd.DataFrame(rows)

    per_person = df[["respondent_id", "situation"]].copy()
    answered = df[list(KEY)].notna()
    per_person["comp_answered"] = answered.sum(axis=1)
    per_person["comp_correct"] = sum((df[c] == r).astype(int) for c, r in KEY.items())
    return comp, likert, per_person


def main(path: Path = DEFAULT) -> None:
    df = pd.read_csv(path, dtype=str)
    for col in LIKERT:
        df[col] = pd.to_numeric(df[col])
    comp, likert, per_person = score(df)
    OUT.mkdir(exist_ok=True)
    comp.to_csv(OUT / "r2_chat_comprehension.csv", index=False)
    likert.to_csv(OUT / "r2_chat_ratings.csv", index=False)
    per_person.to_csv(OUT / "r2_chat_per_person.csv", index=False)  # codes only, no open text
    print(f"n = {len(df)}\n")
    print(comp.to_string(index=False), "\n")
    print(likert.to_string(index=False), "\n")
    print(per_person.to_string(index=False))


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT)

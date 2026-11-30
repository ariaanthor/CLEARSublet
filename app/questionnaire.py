"""Round-2 questions on the Results page (FINAL_PLAN.md §5 B3, D-24).

Comprehension questions are scored right or wrong; the fairness items separate the outcome
("the price I got") from the procedure ("the way prices are set") and ask the grader's question
about prices above listed rent; usability is UMUX-Lite. Answers go into new columns of the
responses table (storage.QUESTION_COLUMNS), so they join to each person's own gain. What the person
was shown (their place, rent, gain, and the GroupMe comparison) is saved with the answers (D-28),
because later people can change the batch's outcome after someone has answered.
"""

from __future__ import annotations

import random
import time

import streamlit as st

import storage
import ui
from clearsublet.market import Listing

T = ui.T


def build(respondent_id: str, role: str, kind: str, got_outcome: bool) -> list[dict]:
    """The questions for one person, in order. role is 'renter' or 'leaver'; kind is the
    explain.reason_kind of their own place, or 'none' for a renter who got no place."""
    situation = role if got_outcome else f"{role}_none"
    reason_choices = {"right": ui.REASON_RIGHT[kind], **ui.REASON_WRONG[kind]}
    keys = list(reason_choices)
    random.Random(respondent_id).shuffle(keys)  # the right answer isn't always first; same order on reruns
    reason_choices = {k: reason_choices[k] for k in keys} | {"not_sure": ui.NOT_SURE}

    qs = [dict(col="q_reason", text=ui.REASON_QUESTION[situation], choices=reason_choices, right="right",
               kind=kind)]
    if role == "renter" and got_outcome:
        qs.append(dict(col="q_higher", text=ui.HIGHER[0], choices=ui.HIGHER[1], right=ui.HIGHER[2]))
    qs.append(dict(col="q_above", text=ui.ABOVE[0], choices=ui.ABOVE[1], right=ui.ABOVE[2]))
    if role == "leaver":
        qs.append(dict(col="q_floor", text=ui.FLOOR[0], choices=ui.FLOOR[1], right=ui.FLOOR[2]))
    for col, text in [("fair_outcome", ui.FAIR_OUTCOME[situation]), ("fair_procedure", ui.FAIR_PROCEDURE),
                      ("fair_above_rent", ui.FAIR_ABOVE_RENT), ("prefer_over_groupme", ui.PREFER)]:
        qs.append(dict(col=col, text=text, choices=ui.AGREE_5))
    for col, text in [("umux_capabilities", ui.UMUX_CAPABILITIES), ("umux_easy", ui.UMUX_EASY)]:
        qs.append(dict(col=col, text=text, choices=ui.AGREE_7))
    return qs


def answers_to_columns(qs: list[dict], picked: dict, role: str, open_hard: str = "", open_change: str = "") -> dict:
    """Map picked choice keys (by question col) to storage columns, scoring the comprehension items."""
    out = {"role": "subletter" if role == "renter" else "sublessor"}
    for q in qs:
        value = picked[q["col"]]
        if "right" in q:
            out[f"{q['col']}_answer"] = value
            out[f"{q['col']}_correct"] = int(value == q["right"])
            if "kind" in q:
                out["q_reason_kind"] = q["kind"]
        else:
            out[q["col"]] = int(value)
    out["open_hard"] = open_hard.strip() or None
    out["open_change"] = open_change.strip() or None
    return out


def render(respondent_id: str, role: str, kind: str, got_outcome: bool, listing: Listing | None = None,
           shown: dict | None = None) -> None:
    """Draw the questions and save them once every required one is answered.

    shown: what the Results page showed this person (storage.QUESTION_COLUMNS shown_*), saved with the answers.
    """
    ss = st.session_state
    ss.setdefault("q_t0", time.time())  # when they first saw their results
    qs = build(respondent_id, role, kind, got_outcome)
    missing = ss.get("q_missing", set())

    st.divider()
    st.header(T["q_title"], anchor=False)
    st.markdown(T["q_intro"])
    picked = {}
    for n, q in enumerate(qs, 1):
        if "right" in q:  # a choice question: one answer per line
            picked[q["col"]] = st.radio(f"{n}. {q['text']}", list(q["choices"]), index=None,
                                        format_func=q["choices"].get, key=f"q_{q['col']}")
        else:  # an agree scale: numbers in a row, with the words under them
            picked[q["col"]] = st.radio(f"{n}. {q['text']}", list(q["choices"]), index=None, horizontal=True,
                                        captions=list(q["choices"].values()), key=f"q_{q['col']}")
        if q["col"] in missing and picked[q["col"]] is None:
            st.error(T["q_missing"], icon=":material/error:")
    st.caption(T["q_open_note"])
    n = len(qs)
    hard = st.text_area(f"{n + 1}. {ui.OPEN_HARD}", key="q_open_hard", height=90)
    change = st.text_area(f"{n + 2}. {ui.OPEN_CHANGE}", key="q_open_change", height=90)

    if st.button(T["q_save"], type="primary", icon=":material/send:", width="stretch"):
        ss.q_missing = {col for col, v in picked.items() if v is None}
        if not ss.q_missing:
            answers = {**answers_to_columns(qs, picked, role, hard, change), **(shown or {}),
                       "results_seconds": round(time.time() - ss.q_t0, 1)}
            storage.save_questionnaire(respondent_id, answers, listing=listing if role == "leaver" else None,
                                       seconds_to_complete=ss.get("list_seconds") if role == "leaver" else None)
            ss.answered = True
        st.rerun()

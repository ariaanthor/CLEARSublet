"""Round-2 summaries (D-26) and the rent-survey calibration, on made-up test rows only."""

import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))

import storage  # noqa: E402
from analysis import round2 as R2  # noqa: E402
from clearsublet import config  # noqa: E402
from clearsublet.market import Buyer, Listing, Market  # noqa: E402
from data import calibrate_rents as C  # noqa: E402

SUMMER = (date(2027, 5, 15), date(2027, 8, 15))


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "RESPONSES_DIR", tmp_path)
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "test.db")


def _answers(role, correct, fair, umux):
    a = {"role": role, "q_reason_kind": "contested", "q_reason_answer": "right" if correct else "random",
         "q_reason_correct": int(correct), "q_above_answer": "wanted", "q_above_correct": 1,
         "fair_outcome": fair, "fair_procedure": fair, "fair_above_rent": fair, "prefer_over_groupme": fair,
         "umux_capabilities": umux, "umux_easy": umux, "open_hard": "secret text"}
    if role == "subletter":
        a |= {"q_higher_answer": "no", "q_higher_correct": 1}
    else:
        a |= {"q_floor_answer": "yes", "q_floor_correct": 0}
    return a


def _batch():
    """Two test renters who both want L1, one test sublessor; one renter never answers round 2.

    R-b's answers carry what they were shown (D-28); R-a's don't, so R-a falls back to the final batch.
    """
    l1, l2 = Listing("L1", "a", *SUMMER, 800, 600), Listing("L2", "b", *SUMMER, 700, 600)
    for l in (l1, l2):
        storage.save_listing(l)
    steps = {"R-a": {"dates": 30, "L1": 60, "L2": 90, "review": 12}, "R-b": {"dates": 90, "L1": 30, "review": 24}}
    for rid, v in [("R-a", {"L1": 1000, "L2": 0}), ("R-b", {"L1": 900, "L2": 650}), ("R-c", {"L1": 0, "L2": 0})]:
        storage.save_response(Buyer(rid, *SUMMER, v), 180.0 if rid == "R-a" else 120.0, step_seconds=steps.get(rid))
    storage.save_questionnaire("R-a", _answers("subletter", True, 5, 7) | {"results_seconds": 240.0})
    storage.save_questionnaire("R-b", _answers("subletter", False, 2, 4) | {
        "shown_listing": None, "shown_rent": None, "shown_gain": 0, "shown_groupme_share": 0.5,
        "shown_groupme_gain": 40.0, "shown_buyers": 2, "results_seconds": 120.0})
    storage.save_questionnaire("R-s", _answers("sublessor", True, 4, 6) | {"shown_listing": "L1", "shown_rent": 850},
                               listing=l1, seconds_to_complete=300.0)
    return R2.summarize(storage.get_response_meta(), Market(storage.get_listings(), storage.get_buyers()))


def test_comprehension_by_side_and_question():
    c = _batch()["comprehension"].set_index(["side", "question"])
    assert c.loc[("all", "q_reason"), "n_asked"] == 3 and c.loc[("all", "q_reason"), "n_right"] == 2
    assert c.loc[("needs a place", "q_higher"), "share_right"] == 1.0
    assert c.loc[("leaving a place", "q_floor"), "share_right"] == 0.0
    assert ("needs a place", "q_floor") not in c.index  # never asked of renters


def test_ratings_and_umux_lite_scores():
    out = _batch()
    r = out["ratings"].set_index(["side", "item"])
    assert r.loc[("needs a place", "fair_outcome"), "mean"] == 3.5
    assert r.loc[("needs a place", "fair_outcome"), ["n_2", "n_5"]].tolist() == [1, 1]
    assert r.loc[("all", "umux_easy"), "scale_max"] == 7 and "n_7" in r.columns
    u = out["umux"].set_index("side")
    assert u.loc["needs a place", "umux_lite_mean"] == pytest.approx((100 + 50) / 2)  # 7,7 -> 100; 4,4 -> 50
    assert u.loc["leaving a place", "sus_equivalent_mean"] == pytest.approx(0.65 * (10 / 12 * 100) + 22.9)


def test_fairness_vs_gain_uses_what_people_saw_and_has_no_ids_or_text():
    rows = _batch()["fairness_vs_gain"]
    assert len(rows) == 2  # renters who answered; the sublessor and the non-answering renter are left out
    assert "respondent_id" not in rows.columns and not rows.isin(["secret text"]).any().any()
    assert not {"shown_rent", "shown_listing", "listing_id"} & set(rows.columns)
    assert rows.gain_difference.is_monotonic_increasing
    by = rows.set_index("fair_outcome")
    # R-b: what the page showed, 0 under ClearSublet against a $40 mean under GroupMe.
    assert by.loc[2, "gain_source"] == "as shown" and by.loc[2, "gain_difference"] == -40
    assert by.loc[2, "groupme_place_share"] == 0.5 and not by.loc[2, "got_place"]
    # R-a: recomputed from the final batch. Under ClearSublet R-a wins L1 at $850 (R-b would switch to L2
    # at a net of 50, so L1 rises $250 above its $600 floor): gain 150. Under GroupMe R-a gets L1 at $800
    # (gain 200) only when R-a replies before R-b, about half the random orders: a mean near 100.
    assert by.loc[5, "gain_source"] == "final batch" and by.loc[5, "got_place"]
    assert by.loc[5, "gain_difference"] == pytest.approx(150 - 100, abs=10)


def test_times_summarize_steps_listing_and_results_page():
    t = _batch()["times"].set_index(["side", "measure"])
    renters = "needs a place"
    assert t.loc[(renters, "valuation or listing, whole"), "median_minutes"] == pytest.approx(2.5)  # 180 s, 120 s
    assert t.loc[(renters, "step: dates"), "median_minutes"] == pytest.approx(1.0)  # 30 s, 90 s
    assert t.loc[(renters, "step: place (one screen)"), "n"] == 3  # L1, L2 for R-a; L1 for R-b
    assert t.loc[(renters, "step: place (one screen)"), "median_minutes"] == pytest.approx(1.0)  # 30, 60, 90 s
    assert t.loc[(renters, "results page and questions"), "median_minutes"] == pytest.approx(3.0)
    assert t.loc[("leaving a place", "valuation or listing, whole"), "median_minutes"] == pytest.approx(5.0)


def test_results_tables_never_hold_open_text():
    for df in _batch().values():
        assert not df.isin(["secret text"]).any().any()


# ---- rent survey -------------------------------------------------------------------------------

def _form(rents, students=None):
    n = len(rents)
    return pd.DataFrame({
        "Timestamp": ["2026/11/20"] * n,
        "Are you a UIUC student?": students or ["Yes"] * n,
        "Where do you live now?": ["Apartment"] * n,
        "About how much is your rent each month?": rents,
        "How many bedrooms does your place have?": ["2"] * n,
        "Last time you looked for a place or for someone to take yours, where did you look?":
            ["GroupMe, Friends"] + ["GroupMe"] * (n - 1),
    })


def test_rent_parsing_and_lognormal_fit():
    assert [C.parse_rent(x) for x in ["$650", "650/mo", "1,050", "about 700", "idk"]] == [650, 650, 1050, 700, None]
    rents = pd.Series([600.0, 700, 800, 900, 1000])
    median, sigma = C.lognormal_fit(rents)
    assert median == pytest.approx(800) and sigma == pytest.approx(np.log(rents).std(ddof=1))


def test_survey_summary_drops_non_students_and_bad_rents():
    summary, fit = C.summarize(_form(["$600", "700", "800", "50000", "", "900"],
                                     students=["Yes", "Yes", "Yes", "Yes", "Yes", "No"]))
    s = dict(zip(summary.measure, summary.value))
    assert s["respondents (UIUC students)"] == 5 and s["rents used"] == 3
    assert s["rent median"] == 700 and fit["RENT_MEDIAN"] == 700
    assert s["channels: GroupMe (share of respondents)"] == 1.0
    assert s["channels: Friends (share of respondents)"] == pytest.approx(1 / 5)


def test_survey_needs_a_rent_column():
    with pytest.raises(ValueError):
        C.summarize(pd.DataFrame({"Timestamp": ["x"]}))

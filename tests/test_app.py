"""Storage and the participant flow on a shared laptop, against a throwaway database."""

import json
import sqlite3
import sys
from datetime import date
from pathlib import Path

import pytest

APP = Path(__file__).resolve().parent.parent / "app"
sys.path.insert(0, str(APP))

import storage  # noqa: E402
from clearsublet import config  # noqa: E402
from clearsublet.market import Buyer, Listing  # noqa: E402

SUMMER = (date(2027, 5, 15), date(2027, 8, 15))
TIMEOUT = 30


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "RESPONSES_DIR", tmp_path)
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "test.db")


# ---- storage -----------------------------------------------------------------------------------

def test_responses_keep_submission_order_and_are_never_overwritten():
    for b in ["R-c", "R-a", "R-b"]:  # all within the same second
        assert storage.save_response(Buyer(b, *SUMMER, {"L1": 900}), 60.0)
    assert not storage.save_response(Buyer("R-a", *SUMMER, {"L1": 1}), 1.0)
    buyers = storage.get_buyers()
    assert [b.id for b in buyers] == ["R-c", "R-a", "R-b"]
    assert buyers[1].values == {"L1": 900}


def test_results_flag_and_archive():
    assert not storage.results_open()
    storage.set_results_open(True)
    assert storage.results_open()
    name = storage.archive_batch()
    assert name and (config.RESPONSES_DIR / name).exists()
    assert not storage.results_open() and storage.get_buyers() == []


def test_demo_batch_loads_synthetic_listings_and_responses():
    assert storage.load_demo_batch() == (8, 12)
    assert len(storage.get_listings()) == 8
    assert [b.id for b in storage.get_buyers()][:2] == ["S1", "S2"]


def test_questionnaire_is_stored_once_next_to_the_response():
    storage.save_response(Buyer("R-a", *SUMMER, {"L1": 900}), 60.0)
    answers = {"role": "subletter", "q_reason_kind": "contested", "q_reason_answer": "right", "q_reason_correct": 1,
               "fair_outcome": 4, "fair_above_rent": 2, "umux_easy": 6, "open_hard": "the dates"}
    assert storage.save_questionnaire("R-a", answers)
    assert not storage.save_questionnaire("R-a", {**answers, "fair_outcome": 1})  # never overwritten
    (row,) = storage.get_response_meta()
    assert row["respondent_id"] == "R-a" and row["seconds_to_complete"] == 60.0
    assert (row["q_reason_correct"], row["fair_outcome"], row["fair_above_rent"], row["umux_easy"]) == (1, 4, 2, 6)
    assert row["questionnaire_at"] is not None
    assert "open_hard" not in row  # free text stays out of anything that can reach results/
    assert storage.get_open_answers()[0]["hard_or_confusing"] == "the dates"
    with pytest.raises(ValueError):
        storage.save_questionnaire("R-a", {"name": "x"})


def test_sublessor_answers_get_their_own_row_but_are_not_buyers():
    listing = Listing("L1", "unit", *SUMMER, 800, 680)
    storage.save_listing(listing)
    storage.save_response(Buyer("R-renter", *SUMMER, {"L1": 900}), 60.0)
    assert storage.save_questionnaire("R-leaver", {"role": "sublessor", "q_floor_answer": "no", "q_floor_correct": 1},
                                      listing=listing)
    assert [b.id for b in storage.get_buyers()] == ["R-renter"]
    meta = {m["respondent_id"]: m for m in storage.get_response_meta()}
    assert meta["R-leaver"]["role"] == "sublessor" and meta["R-leaver"]["listing_id"] == "L1"
    assert meta["R-renter"]["role"] == "subletter"


def test_old_database_gains_the_new_columns_and_keeps_the_old_ones():
    config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(config.DB_PATH) as conn:  # the schema before D-24
        conn.execute("CREATE TABLE responses (respondent_id TEXT PRIMARY KEY, submitted_at TEXT NOT NULL, "
                     "start TEXT NOT NULL, end TEXT NOT NULL, values_json TEXT NOT NULL, "
                     "seconds_to_complete REAL, likert_fairness INTEGER, likert_ease INTEGER)")
        conn.execute("INSERT INTO responses VALUES ('R-old', '2026-10-20T10:00:00', '2027-05-15', '2027-08-15', "
                     "'{\"L1\": 900}', 90.0, 4, 3)")
    (row,) = storage.get_response_meta()
    assert (row["likert_fairness"], row["likert_ease"], row["role"]) == (4, 3, None)
    assert [b.id for b in storage.get_buyers()] == ["R-old"]  # a NULL role counts as a subletter


# ---- the app -----------------------------------------------------------------------------------

def _app():
    from streamlit.testing.v1 import AppTest

    return AppTest.from_file(str(APP / "streamlit_app.py"), default_timeout=TIMEOUT)


def _click(at, label=None, key=None):
    if key is not None:
        at.button(key=key).click().run()
    else:
        next(b for b in at.button if b.label == label).click().run()
    assert not at.exception, at.exception
    return at


def _texts(at) -> str:
    return " ".join(e.value for kind in ("markdown", "success", "info", "error", "warning", "caption", "title",
                                          "header", "subheader") for e in getattr(at, kind))


def test_start_screen_asks_the_side_and_hides_study_controls():
    at = _app().run()
    assert not at.exception
    labels = [b.label for b in at.button]
    assert "I want to rent a place for the summer" in labels
    assert "I'm leaving my place and want someone to take it" in labels
    assert "Start next participant" not in [b.label for b in at.sidebar.button] + labels
    assert at.session_state.respondent_id not in _texts(at)  # no participant id on screen


def test_leaver_goes_to_the_listing_form_and_renter_to_the_dates():
    storage.save_listing(Listing("L1", "unit", *SUMMER, 800, 680))
    at = _click(_app().run(), key="role_leaver")
    assert any(t.value == "Tell us about your place" for t in at.title)
    assert not any(n.label.startswith("Most you'd pay") for n in at.number_input)
    _click(at, "Back to the start")
    _click(at, key="role_renter")
    assert "When do you need a place?" in _texts(at)
    assert at.session_state.role == "renter"


def _renter_to_first_place(at):
    _click(at, key="role_renter")
    return _click(at, "Next")  # dates -> first place


def test_blank_amount_is_rejected_next_to_the_field():
    storage.save_listing(Listing("L1", "unit", *SUMMER, 800, 680))
    at = _renter_to_first_place(_app().run())
    _click(at, "Next")
    assert at.error and "I don't want this place" in at.error[0].value
    assert at.session_state.wiz_step == "L1"
    assert storage.get_buyers() == []


def test_review_step_lists_answers_and_change_keeps_them():
    for k in (1, 2):
        storage.save_listing(Listing(f"L{k}", f"unit {k}", *SUMMER, 800, 680))
    at = _renter_to_first_place(_app().run())
    at.number_input(key="w_v_L1").set_value(650).run()
    _click(at, "Next")
    _click(at, "I don't want this place")
    assert at.session_state.wiz_step == "review"
    page = _texts(at)
    assert "Place 1: unit 1" in page and "650 a month" in page and "I don't want this place" in page

    _click(at, key="wiz_change_L1")  # back to Place 1 with the answer still there
    assert at.number_input(key="w_v_L1").value == 650
    at.number_input(key="w_v_L1").set_value(700).run()
    _click(at, "Next")  # straight back to the check screen
    assert at.session_state.wiz_step == "review"
    _click(at, "Back")  # back to Place 2, still marked "don't want"
    assert at.session_state.wiz_step == "L2" and at.session_state.ni_L2

    at.session_state.wiz_step = "review"
    at.run()
    _click(at, "Send my answers")
    (b,) = storage.get_buyers()
    assert b.values == {"L1": 700, "L2": 0}
    assert any("You're done for now" in i.value for i in at.info)  # results closed: no dead end
    steps = json.loads(storage.get_response_meta()[0]["step_seconds_json"])  # seconds per step (D-28)
    assert set(steps) == {"dates", "L1", "L2", "review"} and all(v >= 0 for v in steps.values())


def test_next_participant_gets_a_fresh_id_and_blank_form():
    storage.save_listing(Listing("L1", "unit", *SUMMER, 800, 680))
    at = _renter_to_first_place(_app().run())
    at.number_input(key="w_v_L1").set_value(900).run()
    _click(at, "Next")
    _click(at, "Send my answers")
    first = at.session_state.respondent_id

    _click(at, key="next_person")
    assert at.session_state.respondent_id != first
    _renter_to_first_place(at)
    assert at.number_input(key="w_v_L1").value is None
    at.number_input(key="w_v_L1").set_value(1200).run()
    _click(at, "Next")
    _click(at, "Send my answers")

    second = at.session_state.respondent_id
    assert [(b.id, b.values) for b in storage.get_buyers()] == [(first, {"L1": 900}), (second, {"L1": 1200})]


def _answer_every_question(at):
    """'Not sure' on every comprehension question (each has one) and 3 on every scale."""
    for r in at.radio:
        r.set_value(3 if r.key.startswith(("q_fair", "q_prefer", "q_umux")) else "not_sure")
    at.run()


def test_results_lead_with_own_place_then_save_the_questions():
    storage.load_demo_batch()
    storage.set_results_open(True)
    at = _app()
    at.session_state.respondent_id = "S1"
    at.session_state.role = "renter"
    at.switch_page("views/results.py").run()
    assert not at.exception
    first_big = at.subheader[0].value
    assert first_big.startswith("You got **Place") or "did not get a place" in first_big
    assert "Each person" not in [s.value for s in at.subheader]  # other people's rows stay hidden
    assert any(e.label == "How did the whole group do?" for e in at.expander)

    _click(at, "Save my answers")  # nothing picked: an error under each question, nothing saved
    assert len(at.error) >= 7
    assert storage.get_response_meta()[0]["questionnaire_at"] is None

    page = _texts(at)
    assert "We tried 1,000 different reply orders" in page  # GroupMe over random orders, not arrival order
    assert "These are averages over the 1,000 reply orders" in page

    _answer_every_question(at)
    _click(at, "Save my answers")
    assert "You're all done" in _texts(at)
    row = storage.get_response_meta()[0]
    assert row["role"] == "subletter" and row["fair_outcome"] == 3 and row["umux_easy"] == 3
    assert row["q_reason_correct"] in (0, 1) and row["q_above_answer"] is not None

    # What S1 was shown is stored with the answers: their place, rent and gain, and GroupMe's numbers.
    from clearsublet.dgs import run_dgs
    from clearsublet.fcfs import run_fcfs_random
    from clearsublet.market import Market
    from clearsublet.metrics import buyer_payoffs

    m = Market(storage.get_listings(), storage.get_buyers())
    r = run_dgs(m)
    runs = run_fcfs_random(m)
    assert row["shown_listing"] == r.assignment["S1"] and row["shown_buyers"] == 12
    assert row["shown_gain"] == buyer_payoffs(m, r.assignment, r.prices)["S1"]
    assert row["shown_groupme_share"] == pytest.approx(sum(x.assignment["S1"] is not None for x in runs) / len(runs))
    assert row["shown_groupme_gain"] == pytest.approx(
        sum(buyer_payoffs(m, x.assignment, x.prices)["S1"] for x in runs) / len(runs))
    assert row["results_seconds"] is not None


def test_leaver_lists_a_place_and_answers_about_it():
    storage.load_demo_batch()
    at = _click(_app().run(), key="role_leaver")
    _click(at, "Add my place")  # empty form: errors next to the name and the rent
    assert {e.value for e in at.error} >= {"Please tell us a few words about your place.",
                                           "Please type the listed rent, like 800."}
    at.text_input(key="list_name").input("2-bedroom near Green Street")
    at.number_input(key="list_rent").set_value(800)
    at.number_input(key="list_floor").set_value(900)  # form values go in with the button press
    _click(at, "Add my place")
    assert any("can't be more than your listed rent" in e.value for e in at.error)
    at.number_input(key="list_floor").set_value(700)
    _click(at, "Add my place")
    assert at.session_state.my_listing == "L9"
    assert storage.get_listings()[-1].floor == 700
    # In the demo batch the synthetic subletters also say what they'd pay for the new place (D-27).
    assert all("L9" in b.values for b in storage.get_buyers())
    assert sum(b.values["L9"] >= 700 for b in storage.get_buyers()) >= 2  # several want it: it can be bid up

    _click(at, "See what happened to my place")  # results still closed: a friendly wait, not a dead end
    assert any("You're done for now" in i.value for i in at.info)
    storage.set_results_open(True)
    _click(at, "Check for my results")
    assert at.subheader[0].value.startswith("Your place, **Place 9**")
    assert any(r.key == "q_q_floor" for r in at.radio)
    assert not any(r.key == "q_q_higher" for r in at.radio)  # renter-only question
    _answer_every_question(at)
    _click(at, "Save my answers")
    meta = {m["respondent_id"]: m for m in storage.get_response_meta()}
    mine = meta[at.session_state.respondent_id]
    assert mine["role"] == "sublessor" and mine["listing_id"] == "L9" and mine["q_floor_answer"] is not None
    assert len(storage.get_buyers()) == 12  # the leaver's row is not a buyer
    assert mine["seconds_to_complete"] is not None  # time on the listing form (D-28)
    assert mine["shown_listing"] == "L9" and mine["shown_groupme_share"] is not None and mine["shown_gain"] is None


def test_synthetic_demand_touches_only_synthetic_rows_and_never_overwrites():
    storage.load_demo_batch()
    storage.save_response(Buyer("R-real", *SUMMER, {"L1": 900}), 60.0)
    place = Listing("L9", "listed in a session", *SUMMER, 800, 600)
    storage.save_listing(place)
    keen = storage.add_synthetic_demand(place)
    buyers = {b.id: b for b in storage.get_buyers()}
    assert "L9" not in buyers["R-real"].values  # a real person's answers are never changed
    synthetic = [b for b in buyers.values() if b.id.startswith("S")]
    assert len(synthetic) == 12 and all("L9" in b.values for b in synthetic)
    assert keen == sum(b.values["L9"] >= 600 for b in synthetic)
    before = {b.id: b.values["L9"] for b in synthetic}
    storage.add_synthetic_demand(place)  # a second call changes nothing
    assert {b.id: b.values["L9"] for b in storage.get_buyers() if b.id.startswith("S")} == before


def test_synthetic_demand_does_nothing_in_a_real_batch():
    storage.save_listing(Listing("L1", "real", *SUMMER, 800, 600))
    storage.save_response(Buyer("R-a", *SUMMER, {"L1": 900}), 60.0)
    place = Listing("L2", "new", *SUMMER, 700, 500)
    storage.save_listing(place)
    assert storage.add_synthetic_demand(place) == 0
    assert storage.get_buyers()[0].values == {"L1": 900}


def test_admin_cannot_mix_real_listings_into_the_demo_batch():
    storage.load_demo_batch()
    at = _app()
    at.session_state.admin = True
    at.switch_page("views/admin.py").run()
    assert not at.exception
    assert next(b for b in at.button if b.label == "Load data/listings.csv into the batch").disabled


def test_e2_refuses_the_demo_batch_and_results_never_get_ids_or_floor_rents(tmp_path, monkeypatch, capsys):
    import pandas as pd

    from analysis import run_all as RA

    monkeypatch.setattr(RA, "OUT", tmp_path / "results")
    storage.load_demo_batch()
    RA.run_e2(quick=True)
    assert "synthetic demo batch" in capsys.readouterr().out
    assert not (tmp_path / "results").exists()
    df = pd.DataFrame([{"respondent_id": "R-a", "listing_id": "L1", "shown_listing": "L1", "shown_rent": 600,
                        "fair_outcome": 4}])
    assert list(RA.for_results(df).columns) == ["fair_outcome"]


# ---- example renters (D-30) --------------------------------------------------------------------

def _real_batch():
    storage.save_listing(Listing("L1", "real one", *SUMMER, 800, 600))
    storage.save_listing(Listing("L2", "real two", *SUMMER, 1000, 750))
    storage.save_response(Buyer("R-a", *SUMMER, {"L1": 900, "L2": 0}), 60.0)


def test_example_renters_join_a_real_batch_and_come_out_cleanly():
    with pytest.raises(ValueError):
        storage.add_example_renters()  # no listings yet
    _real_batch()
    assert storage.add_example_renters(30) == 30
    ids = [b.id for b in storage.get_buyers()]
    assert ids[0] == "R-a" and ids[1:] == [f"X{i}" for i in range(1, 31)]
    assert all(set(b.values) == {"L1", "L2"} for b in storage.example_renters())
    with pytest.raises(ValueError):
        storage.add_example_renters()  # never twice
    assert storage.remove_example_renters() == 30
    assert [b.id for b in storage.get_buyers()] == ["R-a"]


def test_example_renters_are_refused_in_the_demo_batch():
    storage.load_demo_batch()
    with pytest.raises(ValueError):
        storage.add_example_renters()


def test_e2_leaves_out_example_renters(tmp_path, monkeypatch, capsys):
    import pandas as pd

    from analysis import run_all as RA

    monkeypatch.setattr(RA, "OUT", tmp_path / "results")
    (tmp_path / "results").mkdir()
    _real_batch()
    storage.add_example_renters(30)
    RA.run_e2(quick=True)
    assert "left out 30 example renters" in capsys.readouterr().out
    responses = pd.read_csv(tmp_path / "results" / "e2_pilot_responses.csv")
    assert len(responses) == 1


def test_admin_adds_example_renters_and_results_still_render():
    _real_batch()
    at = _app()
    at.session_state.admin = True
    at.switch_page("views/admin.py").run()
    _click(at, "Add example renters")
    assert not at.exception
    assert len(storage.example_renters()) == 30
    at.switch_page("views/results.py").run()
    assert not at.exception
    assert "example" not in _texts(at).lower()  # not marked on screen (D-30)

"""Storage and the pilot flow on a shared laptop, against a throwaway database."""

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


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "RESPONSES_DIR", tmp_path)
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "test.db")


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


def _value_page():
    from streamlit.testing.v1 import AppTest

    # The page imports app modules by bare name, as streamlit_app.py arranges.
    return AppTest.from_file(str(APP / "views" / "value_batch.py"))


def test_blank_value_is_rejected():
    storage.save_listing(Listing("L1", "unit", *SUMMER, 800, 680))
    at = _value_page().run()
    at.button[0].click().run()
    assert at.error and "L1" in at.error[0].value
    assert storage.get_buyers() == []


def test_next_participant_gets_a_fresh_id_and_blank_form():
    from streamlit.testing.v1 import AppTest

    storage.save_listing(Listing("L1", "unit", *SUMMER, 800, 680))
    at = AppTest.from_file(str(APP / "streamlit_app.py"))
    at.switch_page("views/value_batch.py").run()
    at.number_input(key="v_L1").set_value(900).run()
    next(b for b in at.button if b.label == "Submit").click().run()
    first = at.session_state.respondent_id

    next(b for b in at.sidebar.button if b.label == "Start next participant").click().run()
    assert at.session_state.respondent_id != first
    assert at.number_input(key="v_L1").value is None
    at.number_input(key="v_L1").set_value(1200).run()
    next(b for b in at.button if b.label == "Submit").click().run()

    second = at.session_state.respondent_id
    assert [(b.id, b.values) for b in storage.get_buyers()] == [(first, {"L1": 900}), (second, {"L1": 1200})]


def test_results_page_summarizes_the_viewers_own_outcome():
    from streamlit.testing.v1 import AppTest

    storage.load_demo_batch()
    storage.set_results_open(True)
    at = AppTest.from_file(str(APP / "views" / "results.py"))
    at.session_state.respondent_id = "S1"
    at.run()
    assert not at.exception
    assert any("With ClearSublet you" in m.value for m in [*at.success, *at.info])
    assert "Each person" not in [s.value for s in at.subheader]  # other people's rows stay hidden


def test_demo_batch_loads_synthetic_listings_and_responses():
    assert storage.load_demo_batch() == (8, 12)
    assert len(storage.get_listings()) == 8
    assert [b.id for b in storage.get_buyers()][:2] == ["S1", "S2"]

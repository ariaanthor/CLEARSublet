"""Participant-facing text stays at about a grade 7 reading level, with no study jargon (D-22, D-25).

Flesch-Kincaid grade = 0.39 (words / sentences) + 11.8 (syllables / words) - 15.59, with a simple
vowel-group syllable count (no new dependency). The count is rough on single words, so the target
(grade <= 7) is checked on all the text together, with a looser cap on each string to catch outliers.
"""

import re
import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))

import ui  # noqa: E402
from clearsublet import explain  # noqa: E402
from clearsublet.dgs import run_dgs  # noqa: E402
from clearsublet.market import Buyer, Listing, Market  # noqa: E402

TARGET_GRADE = 7.0
STRING_CAP = 10.0  # one long sentence can score high on its own; the overall grade is what matters
MAX_SENTENCE_WORDS = 20


def syllables(word: str) -> int:
    word = word.lower()
    if len(word) <= 3:
        return 1
    word = re.sub(r"(?:[^laeiouy]es|ed|[^laeiouy]e)$", "", word)  # silent endings: "takes", "used", "place"
    word = re.sub(r"^y", "", word)
    return max(1, len(re.findall(r"[aeiouy]+", word)))


def words(text: str) -> list[str]:
    return re.findall(r"[A-Za-z]+(?:'[A-Za-z]+)?", text)


def sentences(text: str) -> list[str]:
    parts = [s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if words(s)]
    return parts or [text]


def fk_grade(texts: list[str]) -> float:
    w = [x for t in texts for x in words(t)]
    n_sent = sum(len(sentences(t)) for t in texts)
    return 0.39 * len(w) / n_sent + 11.8 * sum(map(syllables, w)) / len(w) - 15.59


def explanation_strings() -> list[str]:
    """Every kind of price explanation, generated on a tiny market."""
    summer = (date(2027, 5, 15), date(2027, 8, 15))
    m = Market([Listing("L1", "a", *summer, 800, 700), Listing("L2", "b", *summer, 600, 500),
                Listing("L3", "c", *summer, 900, 850)],
               [Buyer("B1", *summer, {"L1": 1000, "L2": 550, "L3": 0}),
                Buyer("B2", *summer, {"L1": 950, "L2": 520, "L3": 0})])
    return [*explain_prices_all(m), explain.ROSE.format(vs="$25 above the listed rent")]


def explain_prices_all(m):
    return list(explain.explain_prices(m, run_dgs(m)).values())


ALL = ui.participant_strings() + explanation_strings()


def test_syllable_counter_on_known_words():
    assert [syllables(w) for w in ["place", "rent", "summer", "apartment", "people", "everyone"]] == [1, 1, 2, 3, 2, 3]


def test_participant_text_is_about_grade_7():
    assert fk_grade(ALL) <= TARGET_GRADE, f"grade {fk_grade(ALL):.1f}"


@pytest.mark.parametrize("text", [t for t in ALL if len(words(t)) >= 8])
def test_no_string_is_far_above_the_target(text):
    assert fk_grade([text]) <= STRING_CAP, f"grade {fk_grade([text]):.1f}: {text}"


@pytest.mark.parametrize("text", ALL)
def test_sentences_are_short(text):
    for s in sentences(text):
        assert len(words(s)) <= MAX_SENTENCE_WORDS, s


@pytest.mark.parametrize("text", ALL)
def test_no_study_jargon(text):
    low = text.lower()
    for old in ui.OLD_WORDS:
        assert not re.search(rf"\b{re.escape(old)}", low), f"{old!r} in: {text}"


def test_every_place_label_and_amount_is_plain():
    l = Listing("L3", "2-bedroom near Green Street", date(2027, 5, 15), date(2027, 8, 15), 800, 600)
    assert ui.place_label(l) == "Place 3: 2-bedroom near Green Street"
    assert ui.date_range(l.start, l.end) == "May 15 to August 15"
    assert ui.money(787) == "$787" and ui.money(1250) == "$1,250"

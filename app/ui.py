"""Every word a participant sees, plus the shared look of the participant pages (D-20, D-22, D-23).

The wording is written for a middle schooler or someone who rarely uses a computer: short
sentences, no jargon, numbers as "$650 a month" and dates as "May 15 to August 15".
`tests/test_readability.py` checks it stays at about a grade 7 reading level, so add new
participant-facing text here, not in the page files.

Colors match the report figures: blue = ClearSublet, orange = GroupMe (first come, first served).
Color is never the only signal: every badge also has a word or a symbol.
"""

from __future__ import annotations

from datetime import date

import streamlit as st

# Old word -> the word participants see now (FINAL_PLAN.md §6 C2). Kept as a record, and the
# readability test checks that no old word shows up in the text below.
GLOSSARY = {
    "value the batch": "tell us what you'd pay",
    "batch": "this group of places",
    "posted rent": "listed rent",
    "floor / lowest rent you'd accept": "the lowest rent you'll take (only you see this)",
    "total value created": "how well the places matched people",
    "people who'd rather have another place": "wished for another place",
    "first come, first served / FCFS": "if people just replied to a GroupMe post",
    "L1 · Synthetic unit 1": "Place 1: 2-bedroom near Green Street",
    "not interested": "I don't want this place",
    "submit": "send my answers",
    "sublessor": "the person leaving the place",
    "subletter": "someone who needs a place",
    "unit": "place",
}
OLD_WORDS = ["batch", "posted rent", "floor", "fcfs", "first come", "submit", "unit", "sublessor",
             "subletter", "valuation", "respondent", "surplus", "envy", "/mo"]

CLEARSUBLET = ":blue[**ClearSublet**]"
GROUPME = ":orange[**GroupMe**]"

T = {
    # Start screen (choose a side)
    "start_title": "Summer places at UIUC",
    "start_intro": "ClearSublet matches people with summer places. It sets a fair price for each place.",
    "start_ask": "What do you want to do?",
    "role_renter": "I want to rent a place for the summer",
    "role_leaver": "I'm leaving my place and want someone to take it",
    "disclosure": "This is a class project for CS 470 at the University of Illinois. "
                  "Nobody pays or rents anything for real. We don't ask for your name. "
                  "We save your answers under a random code. We use them only for our class report. "
                  "You can skip a question or stop at any time.",
    "back_to_start": "Back to the start",

    # Someone leaving their place
    "list_title": "Tell us about your place",
    "list_intro": "People who need a place will see your listed rent. "
                  "Only you see your lowest rent. ClearSublet will never rent your place for less than that. "
                  "If many people want your place, its rent can go above the listed rent.",
    "list_name": "Describe your place in a few words",
    "list_name_example": "2-bedroom near Green Street, own bathroom",
    "list_from": "Free from",
    "list_until": "Free until",
    "list_rent": "Listed rent, in dollars a month",
    "list_floor": "The lowest rent you'll take, in dollars a month (only you see this)",
    "list_floor_help": "You can leave this empty. Then we use {pct} percent of your listed rent.",
    "list_add": "Add my place",
    "err_name": "Please tell us a few words about your place.",
    "err_dates": "The last day must come after the first day.",
    "err_rent": "Please type the listed rent, like 800.",
    "err_floor": "Your lowest rent can't be more than your listed rent.",
    "list_done": "Your place is added as {place}!",
    "list_next": "Next, people who need a place will say what they would pay. "
                 "When the helper says the results are ready, tap the button below.",
    "list_see": "See what happened to my place",
    "list_another": "Add another place",

    # Someone who needs a place: dates, then each place, then a check
    "value_title": "Tell us what you'd pay",
    "dates_ask": "When do you need a place?",
    "dates_from": "First day",
    "dates_until": "Last day",
    "dates_fit_one": "1 place fits your dates.",
    "dates_fit_many": "{n} places fit your dates.",
    "dates_none": "No places fit these dates. You can try other dates, or go on and send your answers.",
    "dates_skip": "Places that don't fit your dates ({n})",
    "dates_rule": "A place fits if it is free for at least {days} days while you need it.",
    "next": "Next",
    "back": "Back",
    "tip": "Tell the truth. You will never pay more than the number you type. "
           "Your rent depends on what other people want, not on your own number.",
    "place_ask": "What's the most you'd pay each month for this place?",
    "amount_label": "Most you'd pay each month, in dollars",
    "amount_placeholder": "Type a number",  # no example amount: it could anchor answers (D-07)
    "amount_needed": "Type a number, or tap \"I don't want this place\".",
    "no_want": "I don't want this place",
    "no_want_set": "You said you don't want this place. To change that, type a number and tap Next.",
    "place_dates": "Free {dates}",
    "place_rent": "Listed rent: {rent} a month",
    "progress": "{done} of {total} places done",
    "review_title": "Check your answers",
    "review_intro": "Look over your answers. Tap Change to fix one.",
    "review_amount": "{amount} a month",
    "review_none": "No places fit your dates, so there is nothing to check.",
    "change": "Change",
    "send": "Send my answers",
    "sent": "Your answers are sent. Thank you!",
    "already_sent": "These answers were already sent. Please ask the helper.",
    "no_places_yet": "There are no places to look at yet. Please ask the helper.",

    # Results
    "results_title": "Your results",
    "not_ready": "You're done for now! Please hand the laptop back. "
                 "Your results will be ready soon.",
    "check_again": "Check for my results",
    "see_results": "See my results",
    "nothing_sent": "You haven't sent any answers yet. Go back to the start to begin.",
    "got": "You got **{place}** for **{rent} a month**.",
    "got_none": "You did not get a place this time.",
    "why_none": "Every place that fit your dates cost as much as you said you'd pay, or more.",
    "place_rented": "Your place, **{place}**, rents for **{rent} a month**.",
    "place_unrented": "Your place, **{place}**, did not get rented this time.",
    # The GroupMe comparison is over many random reply orders, not the order people came in (D-27):
    # in a session, people arrive in the order they were scheduled, and in a demo batch a real person
    # always comes after the synthetic subletters, which would make GroupMe look worse than it is.
    "groupme_intro": "With GroupMe, the first person to reply gets the place. We tried {orders} different reply orders.",
    "groupme_got": "You got a place {freq}. Most often it was {place} for {rent} a month.",
    "groupme_none": "You never got a place.",
    "groupme_rented": "Your place got rented {freq}, always for its listed rent of {rent} a month.",
    "groupme_unrented": "Your place never got rented.",
    "group_title": "How did the whole group do?",
    "group_matched": "How well the places matched people",
    "group_matched_help": "For each person who got a place: the most they'd pay, minus the lowest rent "
                          "the person leaving would take. Then we add these up.",
    "group_housed": "People who got a place",
    "group_wished": "Wished for another place",
    "group_wished_help": "People who would rather have someone else's place at that place's rent.",
    "group_place": "Place",
    "group_listed": "Listed rent",
    "group_rent": "ClearSublet rent",
    "group_why": "Why",
    "group_not_rented": "Not rented",
    "group_average": "These are averages over the {orders} reply orders.",
    "group_private": "Only the renter sees this",
    "group_private_note": "If a price never went up, it is the lowest rent the person leaving would take. "
                          "So only the person who rents that place sees it.",
    "group_luck": "With GroupMe, who gets a place depends on who replies first. "
                  "We tried {orders} made-up reply orders. On average the places matched people "
                  "{gap} percent less well than with ClearSublet.",

    # Questions after the results (round 2, D-24)
    "q_title": "A few questions",
    "q_intro": "Please answer on your own. It's fine to pick \"Not sure\".",
    "q_missing": "Please answer this question.",
    "q_save": "Save my answers",
    "q_open_note": "These last two are up to you. Please don't use any names.",
    "all_done": "You're all done. Thank you! Please hand the laptop back.",
    "helper": "For the helper:",
    "next_person": "Start the next person",
}

# Sample values used to fill the {placeholders} when the readability test scores the text.
SAMPLE = dict(place="Place 3", rent="$787", amount="$650", dates="May 15 to August 15", n=3, done=2, total=5,
              days=30, pct=75, orders="1,000", gap=12, freq="about 4 times out of 10")

NOT_SURE = "Not sure"
# Agree scales: the number is the choice, the words sit under it, so a row never wraps out of order.
AGREE_5 = {1: "Strongly disagree", 2: "Disagree", 3: "In between", 4: "Agree", 5: "Strongly agree"}
AGREE_7 = {1: "Strongly disagree", 2: "", 3: "", 4: "In between", 5: "", 6: "", 7: "Strongly agree"}

# Q1: "why did your place cost what it did?" The right answer depends on the person's own price
# (explain.reason_kind); the two wrong answers are chosen so they are clearly wrong for that kind.
# For a price that never rose, "the person leaving picked it" is close to true (it equals their
# lowest rent), so that kind gets a different wrong answer.
REASON_QUESTION = {
    "renter": "Why did your place cost what it did?",
    "renter_none": "Why didn't you get a place?",
    "leaver": "Why did your place rent for what it did?",
    "leaver_none": "Why didn't your place get rented?",
}
REASON_RIGHT = {
    "contested": "More than one person wanted it, so the price went up.",
    "rose": "People wanted places like it, so the price went up.",
    "flat": "There were enough places for everyone, so the price did not go up.",
    "unrented": "Everyone who could take it got a place they liked more, or would not pay enough.",
    "none": "Every place that fit me cost as much as I said I'd pay, or more.",
}
REASON_WRONG = {
    "contested": {"picked": "The person leaving the place picked this price.",
                  "random": "The app picked a price at random."},
    "rose": {"picked": "The person leaving the place picked this price.",
             "random": "The app picked a price at random."},
    "flat": {"many": "Many people wanted it, so the price went up.",
             "random": "The app picked a price at random."},
    "unrented": {"mistake": "The app made a mistake.",
                 "random": "The app picked people at random."},
    "none": {"late": "I sent my answers too late.",
             "random": "The app picked people at random."},
}

# Q2-Q4: fixed choices; the right one is marked. Q2 is for renters who got a place, Q4 for people leaving.
HIGHER = ("If you had typed a higher number for your place, would you have paid more?",
          {"yes": "Yes", "no": "No", "not_sure": NOT_SURE}, "no")
ABOVE = ("Some places cost more than their listed rent. Why?",
         {"wanted": "More than one person wanted them", "mistake": "The app made a mistake",
          "raised": "The person leaving the place raised the price", "not_sure": NOT_SURE}, "wanted")
FLOOR = ("Can ClearSublet rent your place for less than your lowest rent?",
         {"yes": "Yes", "no": "No", "not_sure": NOT_SURE}, "no")

# Q5-Q8 on a 1-5 agree scale. Q5's wording depends on the person's side and outcome.
FAIR_OUTCOME = {
    "renter": "The price I got was fair.",
    "renter_none": "The result I got was fair.",
    "leaver": "The price my place got was fair.",
    "leaver_none": "The result for my place was fair.",
}
FAIR_PROCEDURE = "The way ClearSublet sets prices is fair."
FAIR_ABOVE_RENT = "ClearSublet's prices sometimes go above the listed rent. That is fair."
PREFER = "I would use ClearSublet instead of posting in GroupMe."

# UMUX-Lite (Lewis, Utesch & Maher 2013), 1-7 agree scale, in plain words. The published items are
# "This system's capabilities meet my requirements" and "This system is easy to use".
UMUX_CAPABILITIES = "ClearSublet does what I need it to do."
UMUX_EASY = "ClearSublet is easy to use."

OPEN_HARD = "What was hard or confusing?"
OPEN_CHANGE = "What would you change?"

STEPS = {"renter": ["Your dates", "The places", "Check and send", "Your results"],
         "leaver": ["Your place", "Your results"]}


def participant_strings() -> list[str]:
    """Every participant-facing string, with sample values in the {placeholders} (for the readability test)."""
    out = [s.format(**SAMPLE) for s in T.values()]
    out += list(REASON_QUESTION.values()) + list(REASON_RIGHT.values())
    out += [s for wrong in REASON_WRONG.values() for s in wrong.values()]
    for question, choices, _ in (HIGHER, ABOVE, FLOOR):
        out += [question, *choices.values()]
    out += list(FAIR_OUTCOME.values()) + [FAIR_PROCEDURE, FAIR_ABOVE_RENT, PREFER, UMUX_CAPABILITIES, UMUX_EASY,
                                          OPEN_HARD, OPEN_CHANGE]
    out += list(AGREE_5.values()) + [label for steps in STEPS.values() for label in steps]
    out += [frequency(k, 1000) for k in (1000, 990, 600, 100, 20)]
    return out


# ---- Formatting -------------------------------------------------------------------------------

def frequency(k: int, n: int) -> str:
    """How often something happened in k of n tries, in words: 'every time', 'about 4 times out of 10'.

    Used only when 0 < k; 'never' is its own sentence (T['groupme_none'], T['groupme_unrented']).
    """
    if k >= n:
        return "every time"
    tenths = round(10 * k / n)
    if tenths >= 10:
        return "almost every time"
    if tenths == 0:
        return "less than 1 time out of 10"
    return f"about {tenths} {'time' if tenths == 1 else 'times'} out of 10"


def money(amount: int | float) -> str:
    return f"${amount:,.0f}"


def date_range(start: date, end: date) -> str:
    """'May 15 to August 15' (the year is the same summer for everyone)."""
    return f"{start:%B} {start.day} to {end:%B} {end.day}"


def place_number(listing) -> str:
    """'Place 3' for listing L3; other ids are shown as they are."""
    lid = listing.id
    return f"Place {lid[1:]}" if lid[:1] == "L" and lid[1:].isdigit() else f"Place {lid}"


def place_label(listing) -> str:
    return f"{place_number(listing)}: {listing.name}"


def md(text: str) -> str:
    """Escape dollar signs, which Streamlit's markdown reads as math."""
    return text.replace("$", "\\$")


# ---- Shared page parts ------------------------------------------------------------------------

STYLE = """
<style>
/* Big, easy-to-hit buttons, and labels and choices as big as the body text (D-23). */
.stButton button, .stFormSubmitButton button { min-height: 3rem; }
.stButton button p, .stFormSubmitButton button p, [data-testid="stWidgetLabel"] p,
[role="radiogroup"] label p { font-size: 1rem; }
[data-testid="stWidgetLabel"] p { font-weight: 600; }
.stButton button[kind="primary"] { font-weight: 600; }
/* No -/+ steppers on amount boxes: people type the number (FINAL_PLAN.md §6 C3). */
[data-testid="stNumberInputStepUp"], [data-testid="stNumberInputStepDown"] { display: none; }
</style>
"""


def apply_style() -> None:
    st.html(STYLE)


def step_header(role: str, step: int, title: str) -> None:
    """Page title and the steps for this side, with the current one marked by a ▶ as well as color."""
    st.title(title, anchor=False)
    st.markdown("  ".join(
        f":blue-badge[▶ {k}. {name}]" if k == step else f":gray-badge[{k}. {name}]"
        for k, name in enumerate(STEPS[role], 1)))


def progress(done: int, total: int) -> None:
    if total:
        st.progress(done / total, text=T["progress"].format(done=done, total=total))


def big(text: str) -> None:
    """One important sentence, larger than body text."""
    st.subheader(md(text), anchor=False)


def back_to_start_button(key: str = "back_to_start") -> None:
    if st.button(T["back_to_start"], key=key, icon=":material/home:"):
        st.switch_page("views/start.py")


def how_it_works() -> None:
    """Admin sidebar: the whole flow in three lines."""
    st.markdown("#### How it works")
    st.markdown(
        "1. People leaving their place **list** it, with a private lowest rent.\n"
        "2. People who need a place say the **most they'd pay** for each place.\n"
        f"3. {CLEARSUBLET} sets prices from what everyone wants and shows the result next to "
        f"{GROUPME} (first come, first served)."
    )

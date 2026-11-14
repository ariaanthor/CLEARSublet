"""One participant at a time on a shared laptop (D-08, D-17, D-22).

Every participant uses the same browser tab, so each one gets a fresh anonymous id,
a blank form, and a new completion timer. A new participant starts when someone picks a
side on the start screen after the previous person has finished, or when the helper taps
"Start the next person" on the final screen. Reloading the tab also starts fresh.
"""

import uuid

import streamlit as st

# Persistent answers (v_, ni_, need_), their widgets (w_), wizard state (wiz_), questionnaire
# widgets (q_) and the listing form (list_).
FORM_KEY_PREFIXES = ("v_", "ni_", "need_", "w_", "wiz_", "q_", "list_")


def current_id() -> str:
    if "respondent_id" not in st.session_state:
        start_new()
    return st.session_state.respondent_id


def start_new() -> None:
    """Forget the previous participant's answers and give the next one a new id."""
    for key in list(st.session_state):
        if key.startswith(FORM_KEY_PREFIXES):
            del st.session_state[key]
    st.session_state.respondent_id = "R-" + uuid.uuid4().hex[:6]
    st.session_state.started_at = None  # set when the valuation form is first shown
    st.session_state.submitted = False  # sent their valuation
    st.session_state.role = None  # 'renter' (needs a place) or 'leaver' (leaving their place)
    st.session_state.my_listing = None  # id of the place a leaver listed
    st.session_state.answered = False  # saved the round-2 questions


def has_started() -> bool:
    """Whether this participant has saved anything, so picking a side again means a new person."""
    ss = st.session_state
    return bool(ss.get("submitted") or ss.get("my_listing") or ss.get("answered"))


def choose_role(role: str) -> None:
    """Start screen: the person picked a side. Once the last person saved anything, this is a new
    person; before that (someone who went back mid-way), their answers so far are kept."""
    if has_started():
        start_new()
    st.session_state.role = role

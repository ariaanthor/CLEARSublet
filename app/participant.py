"""One participant at a time on a shared laptop (D-08, D-17).

Every participant uses the same browser tab, so each one gets a fresh anonymous id,
a blank valuation form, and a new completion timer.
"""

import uuid

import streamlit as st

FORM_KEY_PREFIXES = ("v_", "ni_", "need_")


def current_id() -> str:
    if "respondent_id" not in st.session_state:
        start_new()
    return st.session_state.respondent_id


def start_new() -> None:
    """Forget the previous participant's form and give the next one a new id."""
    for key in list(st.session_state):
        if key.startswith(FORM_KEY_PREFIXES):
            del st.session_state[key]
    st.session_state.respondent_id = "R-" + uuid.uuid4().hex[:6]
    st.session_state.started_at = None  # set when the valuation form is first shown
    st.session_state.submitted = False

"""Start screen: which side are you on? (D-22) Each side gets its own short path."""

import streamlit as st

import participant
import ui

T = ui.T

st.title(T["start_title"], anchor=False)
st.markdown(T["start_intro"])
st.markdown(f"#### {T['start_ask']}")

if st.button(T["role_renter"], type="primary", icon=":material/search:", width="stretch", key="role_renter"):
    participant.choose_role("renter")
    st.switch_page("views/value_batch.py")
if st.button(T["role_leaver"], type="primary", icon=":material/key:", width="stretch", key="role_leaver"):
    participant.choose_role("leaver")
    st.switch_page("views/list_unit.py")

st.info(T["disclosure"], icon=":material/lock:")

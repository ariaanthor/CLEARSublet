"""ClearSublet prototype. Run from the repo root:  streamlit run app/streamlit_app.py

Participants use the default tab. The study admin opens a second tab at
http://localhost:8501/?admin=1, which adds the Admin page.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for p in (ROOT, ROOT / "app"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import streamlit as st

import participant
import ui

st.set_page_config(page_title="ClearSublet", page_icon=":material/home_work:", layout="wide")

if st.query_params.get("admin") == "1":
    st.session_state.admin = True  # sticky for this tab, since page links drop the query string

value_page = st.Page("views/value_batch.py", title="2. Value the batch", icon=":material/edit_note:")
pages = [
    st.Page("views/list_unit.py", title="1. List a unit", icon=":material/add_home:", default=True),
    value_page,
    st.Page("views/results.py", title="3. See the results", icon=":material/insights:"),
]
if st.session_state.get("admin"):
    pages.append(st.Page("views/admin.py", title="Admin", icon=":material/settings:"))

with st.sidebar:
    ui.how_it_works()
    st.divider()
    st.caption(f"Participant {participant.current_id()}")
    if st.button("Start next participant"):
        participant.start_new()
        st.switch_page(value_page)

st.navigation(pages).run()

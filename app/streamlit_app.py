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

st.set_page_config(page_title="ClearSublet", layout="wide")

if st.query_params.get("admin") == "1":
    st.session_state.admin = True  # sticky for this tab, since page links drop the query string

value_page = st.Page("views/value_batch.py", title="Value the batch")
pages = [
    st.Page("views/list_unit.py", title="List a unit", default=True),
    value_page,
    st.Page("views/results.py", title="Results"),
]
if st.session_state.get("admin"):
    pages.append(st.Page("views/admin.py", title="Admin"))

with st.sidebar:
    st.caption(f"Participant {participant.current_id()}")
    if st.button("Start next participant"):
        participant.start_new()
        st.switch_page(value_page)

st.navigation(pages).run()

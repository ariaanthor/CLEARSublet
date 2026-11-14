"""ClearSublet prototype. Run from the repo root:  streamlit run app/streamlit_app.py

Participants use the default tab. It opens on a start screen that asks which side they are on, and
it has no menu: each screen leads to the next (D-22). The study admin opens a second tab at
http://localhost:8501/?admin=1, which shows every page in a sidebar menu, plus the Admin page.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for p in (ROOT, ROOT / "app"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import streamlit as st

if st.query_params.get("admin") == "1":
    st.session_state.admin = True  # sticky for this tab, since page links drop the query string
admin = st.session_state.get("admin", False)

# Participants get a narrow column so lines stay short (D-23); the admin's tables need the width.
st.set_page_config(page_title="ClearSublet", page_icon=":material/home_work:",
                   layout="wide" if admin else "centered",
                   initial_sidebar_state="expanded" if admin else "collapsed")

import participant  # noqa: E402
import ui  # noqa: E402

pages = [
    st.Page("views/start.py", title="Start", icon=":material/home:", default=True),
    st.Page("views/list_unit.py", title="Leaving my place", icon=":material/add_home:"),
    st.Page("views/value_batch.py", title="Need a place", icon=":material/edit_note:"),
    st.Page("views/results.py", title="Results", icon=":material/insights:"),
]
if admin:
    pages.append(st.Page("views/admin.py", title="Admin", icon=":material/settings:"))
    with st.sidebar:
        ui.how_it_works()

ui.apply_style()
participant.current_id()
st.navigation(pages, position="sidebar" if admin else "hidden").run()

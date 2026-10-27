"""ClearSublet prototype. Run from the repo root:  streamlit run app/streamlit_app.py"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for p in (ROOT, ROOT / "app"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import streamlit as st

st.set_page_config(page_title="ClearSublet", layout="wide")

pages = [
    st.Page("views/list_unit.py", title="List a unit", default=True),
    st.Page("views/value_batch.py", title="Value the batch"),
    st.Page("views/results.py", title="Results"),
]
st.navigation(pages).run()

"""Page 1: a sublessor lists a unit. The rent floor is private and never shown to buyers."""

from datetime import date

import streamlit as st

import storage
from clearsublet import config
from clearsublet.market import Listing, default_floor

st.title("List a unit")

with st.form("list_unit"):
    name = st.text_input("Unit", placeholder="2BR near Green St, private bath")
    c1, c2 = st.columns(2)
    start = c1.date_input("Available from", value=config.SUMMER_START)
    end = c2.date_input("Available until", value=config.SUMMER_END)
    posted_rent = st.number_input("Posted rent ($/month)", min_value=0, step=25, value=800)
    floor = st.number_input(
        "Lowest rent you'd accept ($/month) — private, never shown to subletters",
        min_value=0, step=25, value=None,
        help=f"Leave blank to use {int(config.FLOOR_FRACTION * 100)}% of posted rent.",
    )
    submitted = st.form_submit_button("Add to batch")

if submitted:
    if not name or end <= start:
        st.error("Enter a unit description and a valid date range.")
    else:
        listing_id = f"L{len(storage.get_listings()) + 1}"
        storage.save_listing(Listing(
            id=listing_id, name=name, start=start, end=end, posted_rent=int(posted_rent),
            floor=int(floor) if floor is not None else default_floor(int(posted_rent)),
        ))
        st.success(f"Added {listing_id} to the current batch.")

st.divider()
st.subheader("Current batch")
listings = storage.get_listings()
if listings:
    st.table([{"id": l.id, "unit": l.name, "from": l.start, "until": l.end, "posted rent": l.posted_rent}
              for l in listings])
else:
    st.caption("No listings yet.")

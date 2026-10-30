"""Page 1: a sublessor lists a unit. The rent floor is private and never shown to buyers."""

import streamlit as st

import storage
import ui
from clearsublet import config
from clearsublet.market import Listing, default_floor, listing_problems

ui.step_header(1, "List a unit", "Subletting your place? Add it to this batch in under a minute.")
st.info("**Posted rent** is what subletters see. **Lowest rent you'd accept** stays private: "
        "ClearSublet never rents your place below it, and if several people want your place, "
        "its rent rises, possibly above the posted rent.", icon=":material/lock:")

with st.form("list_unit"):
    name = st.text_input("Unit", placeholder="2BR near Green St, private bath")
    c1, c2 = st.columns(2)
    start = c1.date_input("Available from", value=config.SUMMER_START)
    end = c2.date_input("Available until", value=config.SUMMER_END)
    posted_rent = st.number_input("Posted rent ($/month)", min_value=1, step=25, value=800)
    floor = st.number_input(
        "Lowest rent you'd accept ($/month) — private, never shown to subletters",
        min_value=1, step=25, value=None,
        help=f"Leave blank to use {int(config.FLOOR_FRACTION * 100)}% of posted rent. "
             "It can't be higher than the posted rent.",
    )
    submitted = st.form_submit_button("Add to batch", type="primary")

if submitted:
    listing = Listing(
        id=storage.next_listing_id(), name=name.strip(), start=start, end=end, posted_rent=int(posted_rent),
        floor=int(floor) if floor is not None else default_floor(int(posted_rent)),
    )
    problems = listing_problems(listing) + ([] if listing.name else ["enter a unit description"])
    if problems:
        st.error("Can't add this unit: " + "; ".join(problems) + ".")
    else:
        storage.save_listing(listing)
        st.success(f"Added {listing.id} to the current batch. Next, subletters value the batch.")

st.divider()
st.subheader("Current batch")
listings = storage.get_listings()
if listings:
    st.table([{"id": l.id, "unit": l.name, "from": l.start, "until": l.end, "posted rent": f"${l.posted_rent:,}"}
              for l in listings])
else:
    st.caption("No listings yet.")

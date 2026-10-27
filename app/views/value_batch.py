"""Page 2: a prospective subletter values every listing in the batch."""

import time
import uuid

import streamlit as st

import storage
from clearsublet import config
from clearsublet.market import Buyer, Market

st.title("Value the batch")
st.caption("Responses are anonymous: we store a random ID, your dates, and your values. "
           "No names or emails. By submitting you agree to their use in a CS 470 class project.")

if "respondent_id" not in st.session_state:
    st.session_state.respondent_id = "R-" + uuid.uuid4().hex[:6]
    st.session_state.started_at = time.time()

listings = storage.get_listings()
if not listings:
    st.info("No listings in the batch yet.")
    st.stop()

c1, c2 = st.columns(2)
start = c1.date_input("I need a place from", value=config.SUMMER_START)
end = c2.date_input("until", value=config.SUMMER_END)

st.write("For each listing, what is the most you'd pay per month? Tick *not interested* to record 0.")

probe = Market(listings, [])
values: dict[str, int] = {}
for l in listings:
    fits = probe.compatible(Buyer("probe", start, end), l)
    with st.container(border=True):
        st.markdown(f"**{l.id} · {l.name}**  \n{l.start} → {l.end} · posted ${l.posted_rent}/mo")
        if not fits:
            st.caption(f"Dates don't overlap by at least {config.MIN_OVERLAP_DAYS} days.")
        cols = st.columns([3, 1])
        not_interested = cols[1].checkbox("Not interested", key=f"ni_{l.id}", disabled=not fits)
        # TODO(pilot): slider + number input pair; decide the default anchor (D-07).
        v = cols[0].number_input("Max $/month", min_value=0, step=25, value=None,
                                 key=f"v_{l.id}", disabled=not fits or not_interested)
        values[l.id] = 0 if (not fits or not_interested or v is None) else int(v)

if st.button("Submit", type="primary"):
    if end <= start:
        st.error("Enter a valid date range.")
    else:
        buyer = Buyer(st.session_state.respondent_id, start, end, values)
        storage.save_response(buyer, seconds_to_complete=time.time() - st.session_state.started_at)
        st.success(f"Saved. Your anonymous ID is {buyer.id}.")

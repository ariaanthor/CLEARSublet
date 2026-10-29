"""Admin page, shown only in a tab opened at /?admin=1. Floors are visible here."""

import streamlit as st

import storage

st.title("Admin")

st.subheader("Results")
is_open = storage.results_open()
st.write(f"The Results page is **{'open' if is_open else 'closed'}** to participants.")
if st.button("Close results" if is_open else "Open results", type="primary"):
    storage.set_results_open(not is_open)
    st.rerun()

st.subheader("Listings")
if st.button("Load data/listings.csv into the batch"):
    try:
        st.success(f"Imported {storage.import_listings_csv()} listings.")
    except ValueError as e:
        st.error(f"listings.csv has problems, nothing imported: {e}")
listings = storage.get_listings()
empty = not listings and not storage.get_buyers()
if st.button("Load a synthetic demo batch", disabled=not empty,
             help="8 synthetic listings and 12 synthetic subletters (S1–S12), for feedback sessions "
                  "before real listings exist. Only available on an empty batch, so it never mixes with real data."):
    n_listings, n_responses = storage.load_demo_batch()
    st.success(f"Loaded {n_listings} synthetic listings and {n_responses} synthetic responses.")
    st.rerun()
if listings:
    st.dataframe([{"id": l.id, "unit": l.name, "from": l.start, "until": l.end,
                   "posted rent": l.posted_rent, "floor (private)": l.floor} for l in listings], hide_index=True)
    c1, c2 = st.columns([3, 1])
    to_delete = c1.selectbox("Remove a listing", [l.id for l in listings], index=None,
                             placeholder="Choose a listing")
    if c2.button("Remove", disabled=to_delete is None):
        storage.delete_listing(to_delete)
        st.rerun()
else:
    st.caption("No listings yet.")

st.subheader("Responses")
meta = storage.get_response_meta()
st.write(f"{len(meta)} responses, {sum(m['likert_fairness'] is not None for m in meta)} with ratings.")
if meta:
    st.dataframe(meta, hide_index=True)

st.subheader("Batch")
st.caption("Archiving renames the database (it stays in data/responses/, git-ignored) and starts an empty batch. "
           "Use it to discard practice runs before a real session.")
confirm = st.checkbox("I want to archive this batch")
if st.button("Archive and start empty", disabled=not confirm):
    name = storage.archive_batch()
    st.success(f"Archived as {name}." if name else "There was no batch to archive.")

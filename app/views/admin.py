"""Admin page, shown only in a tab opened at /?admin=1. Floors, ids and open-text answers are visible here."""

import pandas as pd
import streamlit as st

import storage

st.title("Admin")

st.subheader("Participants")
st.markdown(
    "Participants use the other tab, which has no menu and no participant id on screen (D-22). "
    "**To start the next person:** tap *Start the next person* at the bottom of the participant's last screen, "
    "or reload that tab. Picking a side on the start screen after someone has finished also starts a new person. "
    "The newest row in **Responses** below is the person who just finished.")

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

st.subheader("Example renters")
examples = storage.example_renters()
st.caption("Made-up renters (ids X1, X2, …), so participants can see how prices work when many people want "
           "the same places (D-30). They count in the results like real people and are not marked on participant "
           "screens. E2 counts them like everyone else.")
st.write(f"This batch has **{len(examples)}** example renters.")

st.subheader("Responses")
meta = storage.get_response_meta()
st.write(f"{len(meta)} rows ({sum(m['role'] == 'sublessor' for m in meta)} from people who listed a place), "
         f"{sum(m['questionnaire_at'] is not None for m in meta)} with round-2 answers.")
if meta:
    df = pd.DataFrame(meta).dropna(axis=1, how="all")  # hide questionnaire columns nobody has answered yet
    st.dataframe(df, hide_index=True)
    st.caption("`*_correct`: 1 = right, 0 = wrong. `fair_*`: 1–5. `umux_*`: 1–7. Blank = not asked.")
opens = storage.get_open_answers()
if opens:
    st.markdown("**Open-text answers** (never written to `results/`)")
    st.dataframe(opens, hide_index=True)

st.subheader("Batch")
st.caption("Archiving renames the database (it stays in data/responses/, git-ignored) and starts an empty batch. "
           "Use it to discard practice runs before a real session.")
confirm = st.checkbox("I want to archive this batch")
if st.button("Archive and start empty", disabled=not confirm):
    name = storage.archive_batch()
    st.success(f"Archived as {name}." if name else "There was no batch to archive.")

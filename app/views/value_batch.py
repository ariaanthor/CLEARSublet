"""Page 2: a prospective subletter values every listing in the batch."""

import time

import streamlit as st

import participant
import storage
import ui
from clearsublet import config
from clearsublet.market import Buyer, Market

ui.step_header(2, "Value the batch", "Enter your dates, then the **most you'd pay per month** for each place.")
st.caption("Responses are anonymous: we store a random ID, your dates, and your values. "
           "No names or emails. By submitting you agree to their use in a CS 470 class project.")

respondent_id = participant.current_id()

if st.session_state.get("submitted"):
    st.success(f"Saved. Your anonymous ID is {respondent_id}.")
    st.page_link("views/results.py", label="See the results", icon=":material/insights:")
    st.stop()

listings = storage.get_listings()
if not listings:
    st.info("No listings in the batch yet.")
    st.stop()

if st.session_state.get("started_at") is None:
    st.session_state.started_at = time.time()

st.info("**How to pick a number:** the highest monthly rent at which you'd still want the place. "
        "Being honest is safe: you never pay more than you enter, and the rent you pay depends on what "
        "others want, not on your own number. Not for you? Tick **Not interested**.",
        icon=":material/lightbulb:")

c1, c2 = st.columns(2)
start = c1.date_input("I need a place from", value=config.SUMMER_START, key="need_start")
end = c2.date_input("until", value=config.SUMMER_END, key="need_end")
st.caption(f"Places whose dates overlap yours by less than {config.MIN_OVERLAP_DAYS} days are greyed out.")

probe = Market(listings, [])
values: dict[str, int] = {}
missing = []
for l in listings:
    fits = probe.compatible(Buyer("probe", start, end), l)
    with st.container(border=True):
        head, badge = st.columns([4, 1])
        head.markdown(f"**{l.id} · {l.name}**  \n{l.start:%b %d} → {l.end:%b %d, %Y} · "
                      f"posted **\\${l.posted_rent:,}**/month")
        badge.markdown(":green-badge[Dates fit]" if fits else ":gray-badge[Dates don't fit]")
        cols = st.columns([3, 1])
        not_interested = cols[1].checkbox("Not interested", key=f"ni_{l.id}", disabled=not fits)
        # TODO(pilot): decide the default anchor (D-07); the field starts blank so posted rent doesn't anchor it.
        v = cols[0].number_input("Most you'd pay ($/month)", min_value=0, step=25, value=None,
                                 placeholder="Type an amount", key=f"v_{l.id}",
                                 disabled=not fits or not_interested)
        if fits and not not_interested and v is None:
            missing.append(l.id)
        values[l.id] = 0 if (not fits or not_interested or v is None) else int(v)

to_answer = sum(probe.compatible(Buyer("probe", start, end), l) for l in listings)
if to_answer:
    done = to_answer - len(missing)
    st.progress(done / to_answer, text=f"{done} of {to_answer} places answered")

if st.button("Submit", type="primary"):
    if end <= start:
        st.error("Enter a valid date range.")
    elif missing:
        st.error(f"Enter an amount or tick *not interested* for: {', '.join(missing)}.")
    elif not storage.save_response(Buyer(respondent_id, start, end, values),
                                   seconds_to_complete=time.time() - st.session_state.started_at):
        st.error("This participant has already submitted. Click *Start next participant* in the sidebar.")
    else:
        st.session_state.submitted = True
        st.rerun()

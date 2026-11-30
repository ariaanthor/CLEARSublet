"""Someone leaving their place lists it. The lowest rent (floor) is private and never shown to others.

In a demo batch, the synthetic subletters also say what they'd pay for the new place (D-27), so the
person can see what happens when several people want it. The time spent on the form is kept and
stored with their round-2 answers (D-28).
"""

import time

import streamlit as st

import participant
import storage
import ui
from clearsublet import config
from clearsublet.market import Listing, default_floor, listing_problems

T = ui.T
ss = st.session_state
participant.current_id()
ui.step_header("leaver", 1, T["list_title"])


def done_screen(listing_id: str) -> None:
    listing = next((l for l in storage.get_listings() if l.id == listing_id), None)
    if listing is None:  # removed by the admin in the meantime
        ss.my_listing = None
        st.rerun()
    st.success(T["list_done"].format(place=ui.place_number(listing)), icon=":material/check_circle:")
    st.markdown(T["list_next"])
    if st.button(T["list_see"], type="primary", icon=":material/insights:", width="stretch"):
        st.switch_page("views/results.py")
    if st.button(T["list_another"], icon=":material/add_home:"):
        ss.list_adding = True
        st.rerun()
    st.divider()
    st.caption(T["helper"])
    if st.button(T["next_person"], key="next_person"):
        participant.start_new()
        st.switch_page("views/start.py")


if ss.get("my_listing") and not ss.get("list_adding"):
    done_screen(ss.my_listing)
    st.stop()

st.info(T["list_intro"], icon=":material/lock:")
errs: dict = ss.get("list_errs", {})
ss.setdefault("list_t0", time.time())  # when this person first saw the form


def field_error(name: str) -> None:
    """The error message goes right under the field it is about (D-23)."""
    if name in errs:
        st.error(errs[name], icon=":material/error:")


with st.form("list_unit", border=False):
    name = st.text_input(T["list_name"], placeholder=T["list_name_example"], key="list_name")
    field_error("name")
    c1, c2 = st.columns(2)
    start = c1.date_input(T["list_from"], value=config.SUMMER_START, format="MM/DD/YYYY", key="list_start")
    end = c2.date_input(T["list_until"], value=config.SUMMER_END, format="MM/DD/YYYY", key="list_end")
    field_error("dates")
    posted_rent = st.number_input(T["list_rent"], min_value=1, step=25, value=None, icon=":material/attach_money:",
                                  placeholder=T["amount_placeholder"], key="list_rent")
    field_error("rent")
    floor = st.number_input(T["list_floor"], min_value=1, step=25, value=None, icon=":material/attach_money:",
                            placeholder=T["amount_placeholder"], key="list_floor")
    st.caption(T["list_floor_help"].format(pct=int(config.FLOOR_FRACTION * 100)))  # shown, not behind a hover
    field_error("floor")
    submitted = st.form_submit_button(T["list_add"], type="primary", icon=":material/check:", width="stretch")

if not ss.get("my_listing"):
    ui.back_to_start_button()

if submitted:
    errs = {}
    if not name.strip():
        errs["name"] = T["err_name"]
    if end <= start:
        errs["dates"] = T["err_dates"]
    if posted_rent is None:
        errs["rent"] = T["err_rent"]
    elif floor is not None and floor > posted_rent:
        errs["floor"] = T["err_floor"]
    if not errs:
        listing = Listing(
            id=storage.next_listing_id(), name=name.strip(), start=start, end=end, posted_rent=int(posted_rent),
            floor=int(floor) if floor is not None else default_floor(int(posted_rent)),
        )
        assert not listing_problems(listing), listing_problems(listing)  # the checks above cover every rule
        storage.save_listing(listing)
        storage.add_synthetic_demand(listing)  # demo batches only; does nothing in a real batch
        ss.setdefault("list_seconds", time.time() - ss.list_t0)  # time to list their first place
        ss.my_listing, ss.list_adding = listing.id, False
        for key in ("list_name", "list_rent", "list_floor"):
            ss.pop(key, None)
    ss.list_errs = errs
    st.rerun()

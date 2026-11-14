"""Results: "What did I get, and why?" first, then the round-2 questions (D-22, D-24).

A participant sees, in this order: what they got (or what their place rented for), one sentence on
why, what a GroupMe post would have given them, the questions, and the whole group's numbers in an
expander. A price that never rose equals the private floor, so only the person renting that place
(or the person who listed it) sees it. The admin tab sees everything, including each person's row.
"""

import numpy as np
import pandas as pd
import streamlit as st

import participant
import questionnaire
import storage
import ui
from clearsublet import config
from clearsublet.dgs import run_dgs
from clearsublet.explain import explain_prices, reason_kind
from clearsublet.fcfs import run_fcfs, run_fcfs_random
from clearsublet.market import Market
from clearsublet.metrics import buyer_payoffs, envy_count, gap_pct, match_rate, total_surplus

T = ui.T
ss = st.session_state
admin = ss.get("admin", False)
mine = participant.current_id()
role = ss.get("role") or ("leaver" if ss.get("my_listing") else "renter")


def next_person_button() -> None:
    st.divider()
    st.caption(T["helper"])
    if st.button(T["next_person"], key="next_person"):
        participant.start_new()
        st.switch_page("views/start.py")


if admin:
    st.title("Results (admin view)")
else:
    ui.step_header(role, len(ui.STEPS[role]), T["results_title"])

if ss.get("answered") and not admin:
    ui.big(T["all_done"])
    next_person_button()
    st.stop()

listings, buyers = storage.get_listings(), storage.get_buyers()
listing_ids = {l.id for l in listings}
is_renter = mine in {b.id for b in buyers}
is_leaver = not is_renter and ss.get("my_listing") in listing_ids

if not admin and not (is_renter or is_leaver):
    st.info(T["nothing_sent"], icon=":material/info:")
    ui.back_to_start_button()
    st.stop()
if not admin and (not storage.results_open() or not buyers):
    st.info(T["not_ready"], icon=":material/schedule:")
    if st.button(T["check_again"], type="primary", width="stretch"):
        st.rerun()
    next_person_button()
    st.stop()
if not listings or not buyers:
    st.warning("The batch needs at least one listing and one response.")
    st.stop()

market = Market(listings, buyers)
dgs = run_dgs(market)
reasons = explain_prices(market, dgs)
submission_order = [b.id for b in buyers]
order = submission_order
if admin:
    with st.expander("First come, first served depends on who replies first. Try another order"):
        order_choice = st.radio("Arrival order", ["Actual submission order", "A random order"], horizontal=True)
        if order_choice == "A random order":
            seed = st.number_input("Random order #", min_value=0, value=0, step=1)
            order = [submission_order[k] for k in np.random.default_rng(int(seed)).permutation(len(submission_order))]
fcfs = run_fcfs(market, order)
rented = {l for l in dgs.assignment.values() if l}
fcfs_rented = {l for l in fcfs.assignment.values() if l}


def place_name(lid: str) -> str:
    return ui.place_label(market.listing_by_id[lid])


# ---- 1. What did I get, and why? ----------------------------------------------------------------
if is_renter:
    unit = dgs.assignment[mine]
    if unit:
        ui.big(T["got"].format(place=ui.place_number(market.listing_by_id[unit]), rent=ui.money(dgs.prices[unit])))
        st.caption(place_name(unit))
        st.info(ui.md(reasons[unit]), icon=":material/lightbulb:")
        kind = reason_kind(market, dgs, unit)
    else:
        ui.big(T["got_none"])
        st.info(T["why_none"], icon=":material/lightbulb:")
        kind = "none"
    other = fcfs.assignment[mine]
    groupme = (T["groupme_got"].format(place=place_name(other), rent=ui.money(fcfs.prices[other])) if other
               else T["groupme_none"])
    st.markdown(f":orange-badge[GroupMe] {ui.md(groupme)}")
    questionnaire.render(mine, "renter", kind, got_outcome=unit is not None)
elif is_leaver:
    unit = ss.my_listing
    got = unit in rented
    if got:
        ui.big(T["place_rented"].format(place=ui.place_number(market.listing_by_id[unit]),
                                        rent=ui.money(dgs.prices[unit])))
    else:
        ui.big(T["place_unrented"].format(place=ui.place_number(market.listing_by_id[unit])))
    st.caption(place_name(unit))
    st.info(ui.md(reasons[unit]), icon=":material/lightbulb:")
    groupme = (T["groupme_rented"].format(rent=ui.money(market.listing_by_id[unit].posted_rent))
               if unit in fcfs_rented else T["groupme_unrented"])
    st.markdown(f":orange-badge[GroupMe] {ui.md(groupme)}")
    questionnaire.render(mine, "leaver", reason_kind(market, dgs, unit), got_outcome=got,
                         listing=market.listing_by_id[unit])

# ---- 2. The whole group (an expander for participants, open for the admin) ----------------------
my_unit = dgs.assignment.get(mine) if is_renter else ss.get("my_listing") if is_leaver else None


def shown_rent(l) -> str:
    if l.id not in rented:
        return T["group_not_rented"]
    if admin or dgs.prices[l.id] > l.floor or l.id == my_unit:
        return ui.money(dgs.prices[l.id])
    return T["group_private"]


def group_view() -> None:
    dgs_total, fcfs_total = total_surplus(market, dgs.assignment), total_surplus(market, fcfs.assignment)
    c1, c2 = st.columns(2)
    for col, label, assignment, prices, total in [
        (c1, ui.CLEARSUBLET, dgs.assignment, dgs.prices, dgs_total),
        (c2, f"{ui.GROUPME} (first reply wins)", fcfs.assignment, fcfs.prices, fcfs_total),
    ]:
        with col.container(border=True):
            st.markdown(f"##### {label}")
            st.metric(T["group_matched"], f"${total:,} a month", help=T["group_matched_help"],
                      delta=None if total == dgs_total else f"{total - dgs_total:,} compared with ClearSublet")
            st.metric(T["group_housed"], f"{match_rate(market, assignment):.0%}")
            st.metric(T["group_wished"], envy_count(market, assignment, prices), help=T["group_wished_help"])

    st.table(pd.DataFrame([{
        T["group_place"]: ui.place_label(l),
        T["group_listed"]: ui.money(l.posted_rent),
        T["group_rent"]: shown_rent(l),
        T["group_why"]: reasons[l.id],
    } for l in listings]).set_index(T["group_place"]))
    st.caption(T["group_private_note"])

    runs = run_fcfs_random(market)
    totals = np.array([total_surplus(market, r.assignment) for r in runs])
    st.markdown(ui.md(T["group_luck"].format(orders=f"{config.FCFS_ORDERS:,}",
                                             gap=f"{100 * gap_pct(dgs_total, totals.mean()):.0f}")))
    if admin:
        st.caption(f"FCFS mean ${totals.mean():,.0f}/mo (5th–95th percentile ${np.percentile(totals, 5):,.0f}–"
                   f"${np.percentile(totals, 95):,.0f}) vs. DGS ${dgs_total:,}/mo; "
                   f"{config.FCFS_ORDERS} orders, seed {config.SEED}.")


if admin:
    group_view()
    # Every person's row, admin only: another person's gain plus their rent would reveal their value (D-09).
    dgs_pay, fcfs_pay = buyer_payoffs(market, dgs.assignment, dgs.prices), buyer_payoffs(market, fcfs.assignment,
                                                                                          fcfs.prices)
    st.subheader("Each person")
    st.table(pd.DataFrame([{
        "respondent": b.id,
        "ClearSublet unit": dgs.assignment[b.id] or "none",
        "ClearSublet rent": dgs.prices.get(dgs.assignment[b.id]) if dgs.assignment[b.id] else None,
        "ClearSublet gain": dgs_pay[b.id],
        "FCFS unit": fcfs.assignment[b.id] or "none",
        "FCFS rent": fcfs.prices.get(fcfs.assignment[b.id]) if fcfs.assignment[b.id] else None,
        "FCFS gain": fcfs_pay[b.id],
    } for b in buyers]).set_index("respondent"))
    st.caption("Gain = the most they said they'd pay minus the rent they pay; 0 if they get no unit.")
else:
    st.divider()
    with st.expander(T["group_title"], icon=":material/groups:"):
        group_view()

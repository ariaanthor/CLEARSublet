"""Page 3: DGS clearing-price outcome side by side with one FCFS outcome.

Participants see a one-line summary of their own outcome, the totals, and listing prices that
were bid up. A price that never rose equals the sublessor's private floor, so only the person
renting that unit sees it. The admin tab sees everything.
"""

import numpy as np
import pandas as pd
import streamlit as st

import storage
import ui
from clearsublet import config
from clearsublet.dgs import run_dgs
from clearsublet.explain import explain_prices
from clearsublet.fcfs import run_fcfs, run_fcfs_random
from clearsublet.market import Market
from clearsublet.metrics import buyer_payoffs, envy_count, gap_pct, match_rate, total_surplus

ui.step_header(3, "Results", f"Who gets which place under {ui.CLEARSUBLET}, next to what "
                             f"{ui.FCFS} would have done with the same answers.")

admin = st.session_state.get("admin", False)
listings, buyers = storage.get_listings(), storage.get_buyers()
st.caption(f"{len(listings)} listings · {len(buyers)} responses")

if not admin and not storage.results_open():
    st.info("Results appear once the study admin opens them.")
    st.stop()
if not listings or not buyers:
    st.warning("The batch needs at least one listing and one response.")
    st.stop()

market = Market(listings, buyers)
dgs = run_dgs(market)
submission_order = [b.id for b in buyers]
with st.expander("First come, first served depends on who replies first. Try another order"):
    order_choice = st.radio("Arrival order", ["Actual submission order", "A random order"], horizontal=True)
    if order_choice == "A random order":
        seed = st.number_input("Random order #", min_value=0, value=0, step=1)
        order = [submission_order[k] for k in np.random.default_rng(int(seed)).permutation(len(submission_order))]
    else:
        order = submission_order
fcfs = run_fcfs(market, order)
dgs_pay, fcfs_pay = buyer_payoffs(market, dgs.assignment, dgs.prices), buyer_payoffs(market, fcfs.assignment, fcfs.prices)


def place(unit: str | None, rent: int | None, gain: int) -> str:
    if unit is None:
        return "no place"
    # Markdown reads a pair of "$" as math, so dollar signs are escaped.
    return f"**{unit} · {market.listing_by_id[unit].name}** for **\\${rent:,}/month** (\\${gain:,} under your maximum)"


# The viewer's own outcome in one sentence each, before any table.
mine = st.session_state.get("respondent_id")
if mine in market.buyer_by_id:
    unit = dgs.assignment[mine]
    if unit:
        st.success(f"With ClearSublet you get {place(unit, dgs.prices[unit], dgs_pay[mine])}.",
                   icon=":material/check_circle:")
    else:
        st.info("With ClearSublet you don't get a place this time: every place whose dates fit you ended up "
                "costing at least the most you said you'd pay.", icon=":material/info:")
    other = fcfs.assignment[mine]
    st.markdown(f"With first come, first served you would get "
                f"{place(other, fcfs.prices.get(other), fcfs_pay[mine])}.")

# Headline: the two mechanisms on the same responses, in their colors.
dgs_total, fcfs_total = total_surplus(market, dgs.assignment), total_surplus(market, fcfs.assignment)
help_value = ("What each matched person would pay minus the sublessor's minimum, summed. "
              "Rent payments move money between people, so they don't change it.")
help_envy = "People who would rather have someone else's place at that place's rent."
c1, c2 = st.columns(2)
for col, label, assignment, prices, total in [
    (c1, ui.CLEARSUBLET, dgs.assignment, dgs.prices, dgs_total),
    (c2, ui.FCFS, fcfs.assignment, fcfs.prices, fcfs_total),
]:
    with col.container(border=True):
        st.markdown(f"##### {label}")
        st.metric("Total value created", f"${total:,}/mo", help=help_value,
                  delta=None if total == dgs_total else f"{total - dgs_total:,} vs. ClearSublet")
        st.metric("People housed", f"{match_rate(market, assignment):.0%}")
        st.metric("People who'd rather have another place", envy_count(market, assignment, prices), help=help_envy)

# The admin sees every person; a participant sees only the summary above, because another
# person's gain plus their rent would reveal their value.
if admin:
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

# Per listing, with the reason for each price.
st.subheader("Each place and why it costs what it does")
reasons = explain_prices(market, dgs)
my_unit = dgs.assignment.get(mine)


def shown_rent(l) -> str:
    if l.id not in dgs.assignment.values():
        return "not rented"
    if admin or dgs.prices[l.id] > l.floor or l.id == my_unit:
        return f"${dgs.prices[l.id]:,}"
    return "private"


st.table(pd.DataFrame([{
    "place": f"{l.id} · {l.name}",
    "posted rent": f"${l.posted_rent:,}",
    "ClearSublet rent": shown_rent(l),
    "why": reasons[l.id],
} for l in listings]).set_index("place"))
st.caption("A rent that was never bid up equals the sublessor's private minimum, "
           "so only the person who rents that unit sees it.")

with st.expander("Across 1,000 random arrival orders"):
    runs = run_fcfs_random(market)
    totals = np.array([total_surplus(market, r.assignment) for r in runs])
    st.write(f"First come, first served creates **\\${totals.mean():,.0f}/mo** on average "
             f"(5th–95th percentile \\${np.percentile(totals, 5):,.0f}–\\${np.percentile(totals, 95):,.0f}), "
             f"versus **\\${dgs_total:,}/mo** under ClearSublet: a gap of "
             f"**{100 * gap_pct(dgs_total, totals.mean()):.1f}%**.")
    st.caption(f"{config.FCFS_ORDERS} orders, seed {config.SEED}.")

# Ratings from the person who just submitted (stored with their anonymous response).
if mine and mine in market.buyer_by_id:
    st.divider()
    st.subheader("Your ratings")
    st.caption("Compared with subletting through GroupMe or Discord posts, how would you rate this outcome?")
    with st.form("ratings"):
        scale = [1, 2, 3, 4, 5]
        fairness = st.radio("Fairness (1 = much less fair, 5 = much fairer)", scale, index=None, horizontal=True)
        ease = st.radio("Ease (1 = much harder, 5 = much easier)", scale, index=None, horizontal=True)
        if st.form_submit_button("Save ratings", type="primary"):
            if fairness is None or ease is None:
                st.error("Pick a rating for both.")
            else:
                storage.save_ratings(mine, fairness, ease)
                st.success("Thanks, your ratings are saved. Please hand the laptop back.")

"""Page 3: DGS clearing-price outcome side by side with one FCFS outcome.

Participants see the totals, their own row, and listing prices that were bid up.
A price that never rose equals the sublessor's private floor, so only the person
renting that unit sees it. The admin tab sees everything.
"""

import numpy as np
import pandas as pd
import streamlit as st

import storage
from clearsublet import config
from clearsublet.dgs import run_dgs
from clearsublet.explain import explain_prices
from clearsublet.fcfs import run_fcfs, run_fcfs_random
from clearsublet.market import Market
from clearsublet.metrics import buyer_payoffs, envy_count, gap_pct, match_rate, total_surplus

st.title("Results")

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
order_choice = st.radio("First-come-first-served arrival order",
                        ["Actual submission order", "A random order"], horizontal=True)
if order_choice == "A random order":
    seed = st.number_input("Random order #", min_value=0, value=0, step=1)
    order = [submission_order[k] for k in np.random.default_rng(int(seed)).permutation(len(submission_order))]
else:
    order = submission_order
fcfs = run_fcfs(market, order)

# Headline: the two mechanisms on the same responses.
dgs_total, fcfs_total = total_surplus(market, dgs.assignment), total_surplus(market, fcfs.assignment)
c1, c2, c3 = st.columns(3)
c1.metric("Total value created, ClearSublet", f"${dgs_total:,}/mo")
c1.metric("Total value created, first come first served", f"${fcfs_total:,}/mo",
          delta=f"{fcfs_total - dgs_total:,}", delta_color="normal")
c2.metric("People housed, ClearSublet", f"{match_rate(market, dgs.assignment):.0%}")
c2.metric("People housed, first come first served", f"{match_rate(market, fcfs.assignment):.0%}")
c3.metric("People who'd rather have someone else's unit, ClearSublet",
          envy_count(market, dgs.assignment, dgs.prices))
c3.metric("People who'd rather have someone else's unit, first come first served",
          envy_count(market, fcfs.assignment, fcfs.prices))
st.caption("Value created = what each matched person would pay minus the sublessor's minimum, summed. "
           "Rent payments move money between people, so they don't change it.")

# Per person: other people's rows would reveal their values (value = gain + rent), so only the admin sees all.
mine = st.session_state.get("respondent_id")
dgs_pay, fcfs_pay = buyer_payoffs(market, dgs.assignment, dgs.prices), buyer_payoffs(market, fcfs.assignment, fcfs.prices)
shown = buyers if admin else [b for b in buyers if b.id == mine]
st.subheader("Each person" if admin else "Your outcome")
if shown:
    # Static tables wrap long text, so the reasons stay readable on a narrow screen.
    st.table(pd.DataFrame([{
        "respondent": b.id + (" (you)" if b.id == mine else ""),
        "ClearSublet unit": dgs.assignment[b.id] or "none",
        "ClearSublet rent": dgs.prices.get(dgs.assignment[b.id]) if dgs.assignment[b.id] else None,
        "ClearSublet gain": dgs_pay[b.id],
        "FCFS unit": fcfs.assignment[b.id] or "none",
        "FCFS rent": fcfs.prices.get(fcfs.assignment[b.id]) if fcfs.assignment[b.id] else None,
        "FCFS gain": fcfs_pay[b.id],
    } for b in shown]).set_index("respondent"))
    st.caption("Gain = the most you said you'd pay minus the rent you pay; 0 if you get no unit.")
else:
    st.caption("Submit your values on *Value the batch* to see your own outcome here.")

# Per listing, with the reason for each price.
st.subheader("Each listing")
reasons = explain_prices(market, dgs)
my_unit = dgs.assignment.get(mine)


def shown_rent(l) -> str:
    if l.id not in dgs.assignment.values():
        return "not rented"
    if admin or dgs.prices[l.id] > l.floor or l.id == my_unit:
        return f"${dgs.prices[l.id]:,}"
    return "private"


st.table(pd.DataFrame([{
    "unit": f"{l.id} · {l.name}",
    "posted rent": f"${l.posted_rent:,}",
    "ClearSublet rent": shown_rent(l),
    "why": reasons[l.id],
} for l in listings]).set_index("unit"))
st.caption("A rent that was never bid up equals the sublessor's private minimum, "
           "so only the person who rents that unit sees it.")

with st.expander("Across 1,000 random arrival orders"):
    runs = run_fcfs_random(market)
    totals = np.array([total_surplus(market, r.assignment) for r in runs])
    st.write(f"First come, first served creates **${totals.mean():,.0f}/mo** on average "
             f"(5th–95th percentile ${np.percentile(totals, 5):,.0f}–${np.percentile(totals, 95):,.0f}), "
             f"versus **${dgs_total:,}/mo** under ClearSublet: a gap of "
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
        if st.form_submit_button("Save ratings"):
            if fairness is None or ease is None:
                st.error("Pick a rating for both.")
            else:
                storage.save_ratings(mine, fairness, ease)
                st.success("Thanks, your ratings are saved. Please hand the laptop back.")

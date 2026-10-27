"""Page 3: DGS clearing-price outcome side by side with one FCFS outcome."""

import streamlit as st

import storage
from clearsublet.dgs import run_dgs
from clearsublet.fcfs import run_fcfs
from clearsublet.market import Market

st.title("Results")

with st.expander("Admin"):
    if st.button("Load data/listings.csv into the batch"):
        st.success(f"Imported {storage.import_listings_csv()} listings.")
    run = st.button("Run market", type="primary")

listings, buyers = storage.get_listings(), storage.get_buyers()
st.caption(f"{len(listings)} listings · {len(buyers)} responses")

if run:
    market = Market(listings, buyers)
    try:
        dgs = run_dgs(market)
        fcfs = run_fcfs(market, order=[b.id for b in buyers])  # actual submission order
    except NotImplementedError as e:
        st.warning(f"Market engine not implemented yet ({e}).")
        st.stop()

    # TODO(M3): per-person surplus, totals, envy count, and a plain-language
    # explanation for every price above posted rent ("two people wanted this unit").
    left, right = st.columns(2)
    left.subheader("ClearSublet (market-clearing prices)")
    left.table([{"respondent": b, "listing": l, "price": dgs.prices.get(l) if l else None}
                for b, l in dgs.assignment.items()])
    right.subheader("First come, first served")
    right.table([{"respondent": b, "listing": l, "price": fcfs.prices.get(l) if l else None}
                 for b, l in fcfs.assignment.items()])

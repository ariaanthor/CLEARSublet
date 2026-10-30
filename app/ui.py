"""Shared look of the participant pages: the step tracker, mechanism colors, and help text (D-20).

Colors match the report figures: blue = ClearSublet, orange = first come, first served.
"""

import streamlit as st

STEPS = ["List a unit", "Value the batch", "See the results"]
CLEARSUBLET = ":blue[**ClearSublet**]"
FCFS = ":orange[**First come, first served**]"


def step_header(step: int, title: str, intro: str) -> None:
    """Page title, the three steps with the current one highlighted, and one line saying what to do here."""
    st.title(title)
    st.markdown(" → ".join(f":{'blue' if k == step else 'gray'}-badge[{k}. {name}]"
                           for k, name in enumerate(STEPS, 1)))
    st.markdown(intro)


def how_it_works() -> None:
    """Sidebar summary of the whole flow, for someone who has never seen the app."""
    st.markdown("#### How it works")
    st.markdown(
        "1. Sublessors **list** their places, each with a private lowest rent.\n"
        "2. Subletters say the **most they'd pay** for each place.\n"
        f"3. {CLEARSUBLET} sets prices from what everyone wants and shows the result next to "
        f"{FCFS}, which is how GroupMe posts work today."
    )

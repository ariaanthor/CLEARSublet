"""Someone who needs a place says what they'd pay, one step at a time (D-22):
their dates, then one screen per place that fits, then a check of every answer before sending.

Answers live in session_state under need_start / need_end / v_<id> / ni_<id>. The widgets use
separate w_ keys, because Streamlit forgets a widget's value once it leaves the screen; copying it
back every run means going Back or tapping Change never loses an answer. Amount boxes start blank
for everyone (D-07): no posted rent, quick-pick amounts or other people's numbers are suggested.

The seconds spent on each step (dates, each place, the check screen) are added up as the person
moves between steps and stored with the answers (D-28), to show where people slow down.
"""

import time

import streamlit as st

import participant
import storage
import ui
from clearsublet import config
from clearsublet.market import Buyer, Market

T = ui.T
ss = st.session_state
respondent_id = participant.current_id()
ss.setdefault("need_start", config.SUMMER_START)
ss.setdefault("need_end", config.SUMMER_END)
ss.setdefault("wiz_step", "dates")  # "dates", a listing id, or "review"


def clock_step() -> None:
    """Add the time since the current step was shown to that step's total."""
    now = time.time()
    times = ss.setdefault("wiz_times", {})
    times[ss.wiz_step] = times.get(ss.wiz_step, 0.0) + now - ss.get("wiz_t0", now)
    ss.wiz_t0 = now


def go(step: str) -> None:
    clock_step()
    ss.wiz_step, ss.wiz_error = step, False
    st.rerun()


def next_person_button() -> None:
    st.divider()
    st.caption(T["helper"])
    if st.button(T["next_person"], key="next_person"):
        participant.start_new()
        st.switch_page("views/start.py")


# Sent already: results, or a friendly "done for now" (never a dead end).
if ss.get("submitted"):
    ui.step_header("renter", 3, T["value_title"])
    st.success(T["sent"], icon=":material/check_circle:")
    if storage.results_open():
        if st.button(T["see_results"], type="primary", width="stretch"):
            st.switch_page("views/results.py")
    else:
        st.info(T["not_ready"], icon=":material/schedule:")
        if st.button(T["check_again"], type="primary", width="stretch"):
            st.rerun()
    next_person_button()
    st.stop()

listings = storage.get_listings()
if not listings:
    ui.step_header("renter", 1, T["value_title"])
    st.info(T["no_places_yet"], icon=":material/info:")
    ui.back_to_start_button()
    st.stop()

if ss.get("started_at") is None:
    ss.started_at = ss.wiz_t0 = time.time()

probe = Market(listings, [])


def fits(l) -> bool:
    return probe.compatible(Buyer("probe", ss.need_start, ss.need_end), l)


fitting = [l for l in listings if fits(l)]
fit_ids = [l.id for l in fitting]


def answered(lid: str) -> bool:
    return ss.get(f"v_{lid}") is not None or ss.get(f"ni_{lid}", False)


def show_progress() -> None:
    ui.progress(sum(answered(i) for i in fit_ids), len(fit_ids))


step = ss.wiz_step
if step not in ("dates", "review") and step not in fit_ids:
    step = ss.wiz_step = "dates"  # e.g. the dates changed and this place no longer fits

# ---- Step 1: dates ----------------------------------------------------------------------------
if step == "dates":
    ui.step_header("renter", 1, T["value_title"])
    ui.big(T["dates_ask"])
    c1, c2 = st.columns(2)
    ss.need_start = c1.date_input(T["dates_from"], value=ss.need_start, format="MM/DD/YYYY", key="w_need_start")
    ss.need_end = c2.date_input(T["dates_until"], value=ss.need_end, format="MM/DD/YYYY", key="w_need_end")
    valid = ss.need_end > ss.need_start
    if not valid:
        st.error(T["err_dates"], icon=":material/error:")
    else:
        fitting = [l for l in listings if fits(l)]
        fit_ids = [l.id for l in fitting]
        if fitting:
            st.success(T["dates_fit_one"] if len(fitting) == 1 else T["dates_fit_many"].format(n=len(fitting)),
                       icon=":material/check_circle:")
        else:
            st.warning(T["dates_none"], icon=":material/event_busy:")
        st.caption(T["dates_rule"].format(days=config.MIN_OVERLAP_DAYS))
        skipped = [l for l in listings if l.id not in fit_ids]
        if skipped:
            with st.expander(T["dates_skip"].format(n=len(skipped))):
                for l in skipped:
                    st.markdown(f"- ✗ {ui.md(ui.place_label(l))} ({ui.date_range(l.start, l.end)})")
    c1, c2 = st.columns(2)
    if c1.button(T["back"], icon=":material/arrow_back:", width="stretch"):
        st.switch_page("views/start.py")
    if c2.button(T["next"], type="primary", icon=":material/arrow_forward:", icon_position="right",
                 width="stretch", disabled=not valid):
        go(fit_ids[0] if fit_ids else "review")

# ---- Step 2: one place per screen -------------------------------------------------------------
elif step in fit_ids:
    k = fit_ids.index(step)
    l = fitting[k]
    ui.step_header("renter", 2, T["value_title"])
    show_progress()
    with st.container(border=True):
        st.subheader(ui.place_label(l))
        st.markdown(f"✓ {T['place_dates'].format(dates=ui.date_range(l.start, l.end))}  \n"
                    + ui.md(T["place_rent"].format(rent=ui.money(l.posted_rent))))
        st.markdown(f"**{T['place_ask']}**")
        amount = st.number_input(T["amount_label"], min_value=0, step=25, value=ss.get(f"v_{l.id}"),
                                 placeholder=T["amount_placeholder"], icon=":material/attach_money:",
                                 key=f"w_v_{l.id}", label_visibility="collapsed")  # the question above is the label
        ss[f"v_{l.id}"] = None if amount is None else int(amount)
        if ss.get("wiz_error") and amount is None:
            st.error(T["amount_needed"], icon=":material/error:")
        elif ss.get(f"ni_{l.id}") and amount is None:
            st.info(T["no_want_set"], icon=":material/block:")
    st.info(T["tip"], icon=":material/lightbulb:")  # on every place, so skipping the first never hides it

    after = "review" if ss.get("wiz_return_review") or k == len(fit_ids) - 1 else fit_ids[k + 1]
    c1, c2, c3 = st.columns([1, 1.6, 1])
    if c1.button(T["back"], icon=":material/arrow_back:", width="stretch"):
        go("dates" if k == 0 else fit_ids[k - 1])
    if c2.button(T["no_want"], icon=":material/close:", width="stretch"):
        ss[f"ni_{l.id}"], ss[f"v_{l.id}"] = True, None
        go(after)
    if c3.button(T["next"], type="primary", icon=":material/arrow_forward:", icon_position="right",
                 width="stretch"):
        if amount is not None:
            ss[f"ni_{l.id}"] = False
            go(after)
        elif ss.get(f"ni_{l.id}"):
            go(after)
        else:
            ss.wiz_error = True
            st.rerun()

# ---- Step 3: check, then send -----------------------------------------------------------------
else:
    ss.wiz_return_review = True  # after a Change, Next comes straight back here
    ui.step_header("renter", 3, T["value_title"])
    show_progress()
    ui.big(T["review_title"])
    if fitting:
        st.markdown(T["review_intro"])
    else:
        st.info(T["review_none"], icon=":material/info:")
    for l in fitting:
        with st.container(border=True):
            c1, c2 = st.columns([4, 1], vertical_alignment="center")
            v = ss.get(f"v_{l.id}")
            answer = (T["review_amount"].format(amount=ui.money(v)) if v is not None
                      else T["no_want"] if ss.get(f"ni_{l.id}") else "—")
            c1.markdown(f"**{ui.md(ui.place_label(l))}**  \n{ui.md(answer)}")
            if c2.button(T["change"], key=f"wiz_change_{l.id}", width="stretch"):
                go(l.id)
    missing = [l for l in fitting if not answered(l.id)]
    c1, c2 = st.columns([1, 2])
    if c1.button(T["back"], icon=":material/arrow_back:", width="stretch"):
        ss.wiz_return_review = False
        go(fit_ids[-1] if fit_ids else "dates")
    if c2.button(T["send"], type="primary", icon=":material/send:", width="stretch"):
        if missing:  # only possible if the batch changed under them; send them to the first gap
            go(missing[0].id)
        values = {l.id: (ss.get(f"v_{l.id}") or 0) if l.id in fit_ids and not ss.get(f"ni_{l.id}") else 0
                  for l in listings}
        clock_step()
        if storage.save_response(Buyer(respondent_id, ss.need_start, ss.need_end, values),
                                 seconds_to_complete=time.time() - ss.started_at, step_seconds=ss.wiz_times):
            ss.submitted = True
            if storage.results_open():
                st.switch_page("views/results.py")
            st.rerun()
        else:
            st.error(T["already_sent"], icon=":material/error:")

# Design decisions

Each entry records what was decided, why, and what it traces to: **Problem**, **Related work**, **Pilot feedback**, or **Course concept**. The status is *locked* (from the proposal), *decided*, *proposed* (needs confirmation), or *open*.

---

### D-01 Priced allocation (DGS) instead of a better listing board — *locked*
- **What:** Model listings and subletters as a bipartite matching market. Compute market-clearing prices and an assignment with the DGS ascending auction.
- **Why:** The surplus is lost at allocation, not discovery. Under FCFS the earliest respondent wins regardless of who values the unit most.
- **Traces to:**
  - *Problem:* the GroupMe/Discord "first reply wins" process.
  - *Related work:* Homey, Subleasier, SublettingU, and SubleaseIV all reduce search friction, but none of them compute an allocation.
  - *Course concept:* E&K Ch. 10 and Worksheet 4.2.

### D-02 Unit demand, integer valuations, quasilinear utility — *locked*
- **What:** Each subletter gets at most one listing. Valuations are whole dollars per month, and payoff = value − price.
- **Why:** A summer sublet is a one-unit decision. Integer values make the auction terminate in unit steps. This is the course's standard treatment of the model.
- **Traces to:** *Problem* (one place per person) and *Course concept* (E&K Ch. 10).

### D-03 Raise prices on a minimal over-demanded set — *locked*
- **What:** Each DGS round raises prices only on the neighborhood of a *minimal* over-demanded set, not on any constricted set.
- **Why:** This guarantees the final prices are the minimum clearing prices, which equal VCG prices, so a subletter has no incentive to misreport. The textbook "any constricted set" rule doesn't guarantee minimum prices. `tests/test_dgs.py::test_dgs_prices_equal_vcg` checks this property.
- **Limit:** the guarantee covers subletters only. Floors are reports too, and a sublessor can raise a price by overstating the floor. The design treats floors as given.
- **Verified 2026-10-27, re-run 2026-10-28 with the 0.75 floor in the mix (E1):** DGS prices equal independently computed VCG prices on all 500 synthetic E1 markets; 415 of them have at least one price above its floor.
- **Counter-check:** raising prices on a coarser constricted set (every listing anyone demands) over-priced 85 of the same 500 markets, by up to $247. The test catches this, so the minimal-set rule matters in practice, not just in theory.
- **How the minimal set is found:** Start from the listings reachable by alternating paths from unmatched buyers. Then repeatedly drop a listing whenever what remains still contains an over-demanded subset, using Hall's theorem: a set has one iff the buyers who demand only inside it can't all be matched.
- **Traces to:** *Related work:* Demange, Gale & Sotomayor (1986) and Leonard (1983).

### D-04 Edge iff date overlap ≥ 30 days — *proposed*
- **What:** A buyer and a listing are connected only if their date ranges overlap by at least `MIN_OVERLAP_DAYS = 30`.
- **Why:** A sublet that covers less than about a month is unlikely to be acceptable to either side. The threshold is a config value so E3 can vary graph density.
- **Traces to:** *Problem* (sublets are date-constrained). **Needs confirmation.**

### D-05 Rent floors are reserve prices; a missing floor is 0.75 × posted rent — *decided 2026-10-28, to be reconsidered*
- **What:** Run DGS on net values w = v − f with prices starting at 0. Reported price = f + p′. A blank floor becomes `round(0.75 × posted_rent)`. A floor must be between $1 and the posted rent (`market.listing_problems`): $1 keeps "not interested" ($0) below every floor, and the upper bound keeps FCFS, which charges posted rent, from renting below the floor.
- **Why:** The proposal's listing form collects a floor, and sublessors under-price out of urgency. The 0.75 default is arbitrary: no source was found for the earlier 0.85 figure, so the default was lowered to a round placeholder and is stated as arbitrary in the report. It will be reconsidered once real listings (and sublessors' stated floors) are in. The E4 sweep (0.75 / 0.80 / 0.85 / 0.90 / 1.00) shows how the results depend on it.
- **Traces to:** *Problem* (protecting the sublessor's minimum).

### D-06 FCFS baseline: actual submission order and 1,000 random orders — *proposed*
- **What:** Each arriving buyer takes the remaining compatible listing with the highest v − posted rent, if that payoff is ≥ 0, with ties going to the lowest listing id. Report the actual submission-order outcome (as in the proposal) and the distribution over 1,000 seeded random orders.
- **Why:** One order is a single anecdote. The distribution shows whether the gap is systematic. FCFS with random arrival is random serial dictatorship at fixed prices.
- **Traces to:**
  - *Problem:* this is what a GroupMe post implements.
  - *Related work:* Abdulkadiroğlu & Sönmez (1998).

### D-07 Valuation input and default anchor — *open*
- **What:** How subletters enter values (slider, number input, or both) and what the default is (blank vs. posted rent).
- **Why:** A posted-rent default anchors responses. A blank field avoids the anchor but is harder to answer. The skeleton uses a blank number input plus "not interested."
- **Traces to:** to be settled by *pilot feedback*.

### D-08 Pilot runs locally, in person, on the author's laptop — *decided 2026-10-27*
- **What:** No cloud deployment for the pilot. Participants use the app on the author's laptop.
- **Why:**
  - Streamlit Community Cloud's filesystem resets on restart, so SQLite responses would be lost.
  - In-person sessions also support the think-aloud protocol.
- **Traces to:** the *Users & feedback* protocol.
- **Open follow-up:** how the wider 10–15 person survey is collected (more in-person sessions, or a Google Form imported into the database).

### D-09 Privacy: pseudonymous IDs, no PII, responses kept out of git — *decided*
- **What:**
  - Respondents get a random `R-xxxxxx` ID, and no names or emails are collected.
  - The valuation page carries a one-line consent note.
  - `data/responses/` is git-ignored.
  - On the Results page a participant sees only their own row, because another person's gain plus their rent gives away that person's stated value. The admin tab sees every row.
- **Why:** This is a class project with student participants, and the repository will be pushed to GitHub.
- **Traces to:** the *Users* population.

### D-10 Single Streamlit app with SQLite storage — *decided*
- **What:** A single Streamlit app with three pages (List / Value / Results), backed by a SQLite file. An Admin page appears only in a tab opened at `/?admin=1` (D-17).
- **Why:** It matches the proposal's three-screen design. It needs no accounts, payments, or live feed (non-goals). It is fast to iterate on between pilot sessions.
- **Traces to:** *Problem* scope (a static-batch prototype).

### D-11 Accelerated price steps and augmenting-path matching — *decided*
- **What:**
  - Each DGS round raises the minimal over-demanded set S by the number of unit steps until some buyer in S's constricted set becomes indifferent to a listing outside S, instead of always raising by 1.
  - Maximum matchings use simple augmenting paths (Kuhn's algorithm) rather than Hopcroft–Karp.
- **Why:**
  - Prices are in whole dollars, so unit steps would mean hundreds of near-identical rounds.
  - While S's constricted buyers keep the same demand sets, no subset of S changes status, so S stays a minimal over-demanded set and the skipped unit rounds would all have been identical.
  - `tests/test_dgs.py::test_accelerated_steps_match_unit_steps` confirms both give the same prices and surplus.
  - The round log becomes readable (one row per distinct round), which suits the network figure.
  - At 5–15 nodes per side, Kuhn's algorithm is fast and much simpler to explain than Hopcroft–Karp.
- **Traces to:** *Course concept* (Worksheet 4.2 DGS, unchanged outcome); a practical constraint of the report figures.

### D-12 Missing and negative net values become 0 in the padded matrix — *decided*
- **What:** In the square, dummy-padded net-value matrix, a pair with no date-overlap edge, or with value at or below the floor, gets net value 0. If DGS or the optimal assignment pairs a buyer with such a listing, the buyer is reported as unassigned. Both use the same rule (net value > 0), so they agree on the match rate as well as on surplus.
- **Why:** A 0 entry is equivalent to the buyer's outside option of staying unassigned, so total surplus and minimum prices are unchanged. It keeps the matrix square and lets the dummy-padding argument from E&K Ch. 10 apply directly.
- **Traces to:** *Course concept* (dummy nodes for unequal sides).

### D-13 Synthetic market generator and experiment design — *decided*
- **What:**
  - **Listings:** posted rent is lognormal around $800 (σ 0.25), rounded to $25.
  - **Values:** a subletter's value for a listing = posted rent × a per-subletter willingness factor (lognormal, σ 0.1) × a per-listing taste (lognormal, σ 0.2). Listings whose dates don't fit are valued at 0, as the app records them.
  - **Dates:** every window starts at a uniform point in a "season" and lasts 60–92 days (listings) or 45–92 days (subletters). The target overlap density is reached by bisection on the season width, and the realized density is within 0.03 of the target on average.
  - **Experiments:** one-at-a-time sweeps around a base batch of 8 listings, 1.5 subletters per listing and 0.6 overlap density. The same seeds are reused at every swept value (common random numbers).
    - E3: 100 markets per point; E4: 200 markets per point.
    - Each market is compared against 1,000 FCFS orders.
    - Results are reported as a mean with a 95% CI.
- **Why:**
  - The base batch mirrors the proposal: a batch of 5–10 listings and 10–15 respondents.
  - The per-subletter factor captures that some students simply have bigger budgets.
  - Common random numbers make differences between sweep points reflect the parameter, not resampling noise.
  - **Caveat:** densities below about 0.4 need windows spread over more than a summer (the season reaches 185 days at 0.4 and 404 at 0.2). Read the low end of the density sweep as abstract "date mismatch," not literal calendar dates.
- **Traces to:** *Course concept* (the network structure that E3 varies); the *Problem* scale from the proposal.

### D-14 Network figure shows the first sizeable constricted set — *decided*
- **What:** `fig_constricted_set_*.png` draws the preferred-seller graph at the first DGS round whose constricted set has at least 3 subletters and 2 listings. One version uses a synthetic 4-listing batch; the other uses round 0 of the E&K Ch. 10 example, which readers can check by hand.
- **Why:** It ties the app's pricing step visually to the constricted-set concept from Ch. 10. A small batch keeps the figure readable at column width.
- **Traces to:** *Course concept* (E&K Ch. 10).

### D-15 Results page: both outcomes, plain-language reasons, ratings at the end — *decided*
- **What:**
  - Headline totals for value created, share of people housed, and envy, for both mechanisms.
  - The viewer's own outcome under each mechanism: unit, rent and gain. The admin sees every person (D-09).
  - A per-listing table with a one-sentence reason for each price. A rent that was never bid up equals the floor, so it shows as "private" to everyone except the person renting that unit and the admin.
  - An arrival-order switch (actual submission order, or a numbered random order).
  - The FCFS spread over 1,000 orders.
  - The fairness and ease ratings form at the bottom, saved against the respondent's anonymous ID.
- **Why:**
  - Participants rate the outcome against GroupMe right after seeing it.
  - The reasons speak of competition and posted rent. A price that never rose equals the floor, so its reason gives no dollar figure ("there were enough similar units for everyone who wanted one"). Only the person who rents such a unit learns its floor, which is inherent to a reserve price.
  - The reasons must stay true in edge cases: an unrented unit may have been wanted by someone who got a unit they liked more, and a price can stay put even when several people want it, if there are enough similar units. `tests/test_explain.py` covers both.
  - The order switch lets a participant see that FCFS outcomes depend on luck.
- **Traces to:** *Related work:* Lee & Baykal (2017) on how fair algorithmic division is perceived; *Problem:* FCFS is a matter of arrival luck. Revisit after pilot feedback.

### D-16 E2 reads the app's database; pilot results carry no IDs or floors — *decided*
- **What:** `python -m analysis.run_all --only e2` loads the batch from `data/responses/clearsublet.db` and runs only once that database exists. It writes:
  - `e2_pilot_summary.csv`: DGS against FCFS in the actual submission order and over 1,000 random orders.
  - `e2_pilot_orders.csv` and `e2_pilot_surplus.png`: FCFS surplus for each random order, plotted against the DGS value.
  - `e2_pilot_listings.csv`: whether each listing was rented and contested, its number of competitors, and its price lift over posted rent for contested listings only. An uncontested price equals the floor, so posted rent plus its lift would reveal the floor; that cell is left blank.
  - `e2_pilot_responses.csv`: completion times and Likert ratings next to the respondent's own gain under DGS and under FCFS in submission order, without respondent IDs. This lets E2 check whether ratings simply track who personally did better.
- **Why:** `results/` is committed to the repository, which is pushed to GitHub (a private repository for now) and could be shared or made public later. Aggregates are fine there; pseudonymous IDs and private floors are not.
- **Traces to:** D-09 privacy.

### D-17 One participant at a time on a shared laptop; admin in a separate tab — *decided 2026-10-27*
- **What:**
  - Participants use one browser tab. A sidebar button, "Start next participant", clears the valuation form and issues a new anonymous ID; the completion timer starts when that participant's form first appears.
  - A response is inserted, never replaced: a second submit under the same ID is refused. Submission order is the database insertion order, not a one-second timestamp.
  - Every listing whose dates fit needs either an amount or "not interested"; a blank is no longer recorded silently as $0.
  - The admin opens a second tab at `/?admin=1`. The Admin page opens or closes Results for participants (a flag shared by every tab), imports `listings.csv` (rejecting invalid rows), removes listings, shows floors and responses, and archives the batch to start empty.
- **Why:** In-person sessions share one Streamlit session per tab. Without a reset, the next participant inherited the previous one's ID and form, and their submission overwrote the previous response (reproduced in the Streamlit test harness before the fix; `tests/test_app.py` now covers it).
- **Traces to:** D-08 (local in-person pilot); the *Users & feedback* protocol.

### D-18 Results tables wrap; report screenshots use a synthetic demo batch — *decided 2026-10-28*
- **What:**
  - The Results page shows its per-person and per-listing tables as static tables that wrap text, instead of scrolling data grids.
  - `report/screenshots.py` captures Figure 1 from the real app on a synthetic demo batch held in a temporary database (`CLEARSUBLET_DB`), and the caption says so.
- **Why:** On a narrow window the data grid cut the price reasons off mid-sentence. The screenshots must not present invented listings as real ones (no real listings exist yet), and the real batch database must not be touched.
- **Traces to:** D-15 (price reasons); the handoff rule against inventing real listings.

### D-19 Simulated pilot (E2 on synthetic data) until real responses exist; demo batch for feedback sessions — *decided 2026-10-28*
- **What:**
  - `python -m analysis.run_all --only e2s` runs E2 on 200 synthetic batches the size of the planned pilot (8 listings, 12 subletters, overlap density 0.6, seeds from 1000 so they don't overlap E3/E4). It also adds who receives the surplus (sublessors above their floors vs. subletters above their rent) and how contested listings price against posted rent.
  - The first of those batches is pushed through the app's storage in a throwaway database and analysed by the same code as the real pilot, producing `results/e2_synthetic_*` and `e2_synthetic_surplus.png`.
  - The Admin page can load a synthetic demo batch (8 listings, 12 synthetic subletters S1–S12) into an empty batch, so feedback sessions can run before real listings exist.
- **Why:** The midterm report needs E2 numbers before real listings are collected. Every synthetic output says so in its file name, plot title, and the report text. The demo batch is only offered on an empty batch so synthetic and real responses never mix.
- **Finding that feeds back into the design:** most of the efficiency gain goes to sublessors (+32% above floors) rather than subletters (+6%), and individual subletters split roughly evenly between doing better under DGS or FCFS. This motivates logging each respondent's own gain next to their ratings (D-16) and is a question for the pilot.
- **Traces to:** D-13 (synthetic generator), D-16 (E2 pipeline).

### D-20 Interface redesign for first-time users, with a color theme — *decided 2026-10-29*
- **What:**
  - Every participant page shows the three steps (List → Value → Results) with the current one highlighted, and the sidebar explains the whole flow in three lines (`app/ui.py`).
  - List page: a note explains what posted rent and the private lowest rent each do.
  - Value page: a tip on how to pick a number and why honest reporting is safe (you never pay more than you enter; your rent depends on others' answers, not yours), a "Dates fit" / "Dates don't fit" badge per place, a count of places left, and the field renamed "Most you'd pay ($/month)". It still starts blank (D-07 open).
  - Results page: one sentence on the participant's own place and rent under each mechanism before any table; ClearSublet and first come, first served side by side in their own colors; the arrival-order control moved into an expander; other people's rows shown only to the admin.
  - A color theme in `.streamlit/config.toml`: blue for ClearSublet, orange for first come, first served, as in the report figures.
- **Why:** Feedback round 1 (FEEDBACK.md) rated usability 3.5 of 5, below the process (4 of 5) and below the median-4 ease target, and the complaints were about readability: monotonous color, janky boxes, a prototype look. Each change answers one of those: the color theme and badges (monotone), bordered cards whose labels fit (janky boxes), and the step tracker, tips and summary line (prototype look). The redesign aims at someone who has never seen the app.
- **Traces to:** *Pilot feedback* (round 1); G2 and G3; D-15 (Results page).

### D-21 Remote rent survey as a Google Form, with contact details in a separate form and a data-use disclosure — *decided 2026-11-13*
- **What:**
  - `surveys/rent_survey.md`: paste-ready Google Form text for the rent and housing survey (FINAL_PLAN.md §4 A2), at a grade 6–8 reading level. It collects no names, emails, phone numbers or addresses (the "collect email addresses" setting is off). One question was added to the plan's list, the number of bedrooms, so a reported rent can be read as a room or a whole apartment when calibrating `RENT_MEDIAN`/`RENT_SPREAD` (D-13).
  - `surveys/contact_signup.md`: a separate form for people who want a round-2 session, so contact details never sit next to survey answers. The rent survey links to it from its confirmation message.
  - The forms, the app's start screen and the session script (`surveys/round2_session_script.md`) carry the same disclosure: a CS 470 class project, nothing is paid or rented for real, no names, answers saved under a random code and used only for the class report, and anyone can skip a question or stop.
- **Why:** The author chose a Google Form because it is easy to share through the round-1 referral network. The author confirmed the course needs no IRB step because answering is voluntary, and asked for a disclosure of what the data is used for instead.
- **Open:** the author's contact line and the date the contact form's answers will be deleted are `_fill in_` placeholders in the drafts.
- **Traces to:** FINAL_PLAN.md §4 A2 and §10 (author's decisions 2 and 5); D-09 privacy.

### D-22 A start screen that asks which side you're on, a step-by-step valuation, and no study controls on participant screens — *decided 2026-11-13*
- **What:**
  - **Start screen** (`app/views/start.py`) with two big buttons: "I want to rent a place for the summer" and "I'm leaving my place and want someone to take it". Each side gets its own short path, so someone who needs a place never sees the listing form. Participants get no menu (`st.navigation(position="hidden")`). The admin tab (`/?admin=1`) keeps the sidebar menu and every page.
  - **Valuation as a wizard** (`app/views/value_batch.py`):
    1. "When do you need a place?" with only the dates and a count of the places that fit. Places that don't fit are listed in a collapsed list and skipped.
    2. One place per screen with one question, "What's the most you'd pay each month for this place?", plus "I don't want this place". A progress bar ("2 of 5 places done") sits at the top.
    3. A check screen listing every answer with a Change button next to each, and a big "Send my answers" button.
    - There are Back buttons on every step. Answers are kept in session state under `need_*`, `v_*` and `ni_*` and copied from separate `w_*` widget keys, because Streamlit drops a widget's value once it leaves the screen. Going Back or tapping Change never loses an answer.
  - **No study controls for participants.** The "Start next participant" sidebar button and the participant id are gone from participant screens. Before, a participant could reset their own session mid-form. The next person now starts in one of three ways (`app/participant.py`):
    - the helper taps "Start the next person" on the last screen (it appears only after someone has finished);
    - someone picks a side after the last person saved anything;
    - the tab is reloaded.
  - **No dead ends:** every screen says what to do next. "Results appear once the study admin opens them" became "You're done for now! Please hand the laptop back." with a "Check for my results" button. An empty batch says to ask the helper and has a button back to the start.
  - **Results lead with the person's own outcome** (`app/views/results.py`): "You got **Place 3** for **$787 a month**." (or what their place rented for), then one sentence on why from `clearsublet/explain.py`, then what a GroupMe post would have given them, then the round-2 questions (D-24). The whole group's numbers moved into one "How did the whole group do?" expander: totals, people who wished for another place, every place's price and reason, and the spread over 1,000 reply orders. Each person's row and the arrival-order switch are admin-only.
  - **Plain words** everywhere, kept in one place, `app/ui.py`. It holds `T`, the questionnaire wording, and `GLOSSARY`, the old → new word table from FINAL_PLAN.md §6 C2. Examples:
    - "Place 3: 2-bedroom near Green Street" instead of "L3 · …"
    - "listed rent" for posted rent
    - "the lowest rent you'll take (only you see this)" for the floor
    - "If people had just replied to a GroupMe post" for FCFS
    - "Send my answers" for Submit
    - "$650 a month" and "May 15 to August 15" for amounts and dates
  - The price explanations in `explain.py` use the same words ("place", "listed rent", "went up").
  - **The honesty tip** makes the same two claims as before and nothing stronger: you never pay more than the number you type, and your rent depends on what other people want, not on your own number. It now appears on every place screen, not only the first.
- **Why:** The author wants the app usable by a middle schooler or someone with little computer experience (FINAL_PLAN.md §6). Round 1 rated usability 3.5 of 5, and its complaints were about readability. The grader's note means round 2 tests whether people understand the prices, which needs the reason for *their own* price up front. The author chose the wizard over one improved page, with no quick-pick amounts (§10, decisions 4 and 6).
- **Unchanged on purpose:**
  - Amount boxes start blank and show no example number (D-07): the placeholder is just "Type a number". There are no quick-pick buttons.
  - Floors stay private (D-15).
  - The mechanism and what it records are the same: a skipped or non-fitting place is still stored as 0.
- **Traces to:** *Pilot feedback* (round 1, usability 3.5/5); the grader's round-2 note; D-15, D-17, D-20.

### D-23 Bigger text, larger buttons, a narrow column, and never color alone — *decided 2026-11-13*
- **What:**
  - **Text size:** `baseFontSize = 18` in `.streamlit/config.toml` (Streamlit's default is 16). Widget labels, radio choices and button text are raised to the same size; they rendered at 15.75 px. Buttons are at least 3 rem tall (`ui.STYLE`).
  - **Layout:** `layout="centered"` for participants, so lines stay short. The admin tab stays wide for its tables.
  - **Contrast:** the primary blue changes from `#2a78d6` to `#1f66c1`. White button text on the old blue measured 4.42:1, just under WCAG AA's 4.5:1. The new blue gives 5.63:1, and 5.09:1 as text on the light-blue background.
  - **Never color alone:**
    - the current step has a ▶ as well as blue;
    - places that fit say "✓ Free …";
    - GroupMe is named next to its orange badge;
    - every error is a sentence right under the field it is about.
  - **Inputs:** the −/+ steppers on amount boxes are hidden; people type the number, with a $ sign in the box. Hover-only help moved into visible text (the note on leaving the lowest rent empty). The Deploy button and developer menu are hidden (`client.toolbarMode = "minimal"`).
  - **Agree scales** show the numbers in one row with the words under them. At the larger font, the labelled options had wrapped onto a second line out of order.
- **Why:** FINAL_PLAN.md §6 C3, and round-1 feedback on readability. Each of these was checked in the browser on a demo batch.
- **To test in round 2:** whether hiding the steppers confuses anyone (the plan asks for this test), and whether one place per screen feels slow with 8 listings.
- **Traces to:** *Pilot feedback* (round 1); D-20 color theme.

### D-24 Round-2 questionnaire on the Results page, stored next to each person's gain — *decided 2026-11-13*
- **What:** The two round-1 rating buttons are replaced by the FINAL_PLAN.md §5 B3 questionnaire (`app/questionnaire.py`, wording in `app/ui.py`).
  - **Comprehension, scored right or wrong** ("Not sure" counts as wrong):
    1. "Why did your place cost what it did?" The right answer matches that person's own explanation kind (`explain.reason_kind`: contested, rose, flat, unrented, or "none" for a renter who got no place). It is shuffled among two wrong answers and "Not sure"; the order is seeded by the respondent id, so it stays the same across reruns. For a price that never rose, "the person leaving picked this price" is close to true (the price equals their lowest rent), so that kind gets a different wrong answer ("many people wanted it").
    2. Renters who got a place: "If you had typed a higher number for your place, would you have paid more?" (right: No).
    3. Everyone: "Some places cost more than their listed rent. Why?" (right: more than one person wanted them).
    4. People who listed a place: "Can ClearSublet rent your place for less than your lowest rent?" (right: No).
  - **Fairness, 1–5:**
    - the outcome ("The price I got was fair", worded for each side and outcome);
    - the procedure ("The way ClearSublet sets prices is fair");
    - the grader's question: "ClearSublet's prices sometimes go above the listed rent. That is fair.";
    - "I would use ClearSublet instead of posting in GroupMe."
  - **Usability:** UMUX-Lite (Lewis, Utesch & Maher 2013), two items on a 1–7 scale in plain words: "ClearSublet does what I need it to do." and "ClearSublet is easy to use." The plain wording departs slightly from the published items, so say so when reporting the score.
  - **Open text, optional:** "What was hard or confusing?" (it merges the plan's "What was hardest?" and "What was confusing?") and "What would you change?"
  - Every scored and scale question is required. A missing answer shows an error under that question.
- **Storage:**
  - The answers go in new columns of `responses` (`storage.QUESTION_COLUMNS`). Older databases get the columns on first use and keep `likert_fairness` and `likert_ease`.
  - A person who listed a place gets their own row with `role = 'sublessor'`, the id of their place, and no values. `get_buyers` skips those rows, so they never enter the market.
  - Answers are saved once and never overwritten.
  - Open-text answers are read only by the admin page (`get_open_answers`). They are left out of `get_response_meta`, so they never reach `results/`.
- **Analysis:** `run_all` now left-joins the answers to the gains and drops `listing_id`. People who listed a place keep their ratings in `e2_pilot_responses.csv` but get no gain column: their gain is price minus floor, which next to the listing prices could give the floor away (D-16).
- **Why:** The grader's note asks round 2 to test whether real subletters understand the prices and find them fair, given that most of the simulated gain goes to sublessors (D-19). Storing the answers in the same row as each person's valuation lets FINAL_PLAN.md §5 B4 compare fairness ratings with each person's own gain. The author chose UMUX-Lite to keep sessions short (§10, decision 3).
- **Traces to:** the grader's round-2 note; D-15, D-16, D-19; round 1's 3.5/5 usability as the baseline.

### D-25 A readability test keeps participant text near grade 7 — *decided 2026-11-13*
- **What:** `tests/test_readability.py` scores every participant-facing string in `app/ui.py` (with sample values in the placeholders) and every kind of price explanation. It uses the Flesch–Kincaid grade formula with a simple vowel-group syllable count, so no new dependency. It checks that:
  - the text as a whole is at grade 7 or below;
  - no string of 8 or more words is above grade 10;
  - no sentence is longer than 20 words;
  - none of the old study words appear (batch, posted rent, floor, FCFS, submit, unit, sublessor, …).
  
  Today the text as a whole scores about grade 1.
- **Why:** FINAL_PLAN.md §6 C2 asks for grade 7 or below and a test that keeps it from drifting. The formula is rough on single short strings, so the grade-7 target applies to the whole set, with a looser per-string cap to catch outliers.
- **Traces to:** FINAL_PLAN.md §6 C2; D-22.

### D-26 Analysis ready before the data: a round-2 summary step and a rent-survey calibration script — *decided 2026-11-13*
- **What:**
  - `python -m analysis.run_all --only r2` (`analysis/round2.py`) reads the round-2 answers from the app's database and writes:
    - `results/r2_comprehension.csv`: right answers per question, for everyone and for each side;
    - `r2_ratings.csv`: every 1–5 and 1–7 item per side, with n, mean, median and the count at each point;
    - `r2_umux.csv`: UMUX-Lite per side, as 0–100 and as the SUS-equivalent `0.65 × UMUX-Lite + 22.9` (Lewis, Utesch & Maher 2013), next to round 1's 3.5/5;
    - `r2_fairness_vs_gain.csv` and `.png`: for people who needed a place, their fairness ratings and right/wrong answers against their own gain under ClearSublet minus GroupMe.
  - The step is skipped until someone has answered. It never writes respondent ids, floors or open text. The fairness-vs-gain rows are sorted by gain, so they can't be matched back to submission order.
  - `python -m data.calibrate_rents <csv>` reads the rent survey's Google Form export. It finds columns by the question wording in `surveys/rent_survey.md`, keeps UIUC students only, and drops rents outside $100–$5,000. It writes aggregates to `results/rent_survey_summary.csv` and prints suggested `RENT_MEDIAN` (median, rounded to $25) and `RENT_SPREAD` (standard deviation of log rent) for `data/synthetic.py`.
  - It never edits `synthetic.py`: changing the rent model changes every synthetic number in the report, so that stays a deliberate step, recorded under D-13.
- **Why:** The author wants the trials out as soon as possible, and FINAL_PLAN.md §5 B4 and §4 A2 say what to compute once data comes back. Having the code and tests ready means real answers turn into report tables in one command. Both are tested on made-up rows that exist only inside `tests/`; no participant, rating or rent was invented.
- **Traces to:** the grader's round-2 note; FINAL_PLAN.md §4 A2 and §5 B4; D-13, D-16, D-24.

### D-27 Round 2 on the demo batch: synthetic demand for listed places, and GroupMe over random reply orders — *decided 2026-11-14*
- **Problems found by rehearsing a round-2 session:**
  1. A place listed during a session was valued by nobody in the demo batch: the 12 synthetic subletters had answered before it existed. Someone leaving their place would almost always see "did not get rented", so the sublessor side of round 2 could never show the case the grader asked about: a place wanted by several people and priced above its listed rent.
  2. Each person's GroupMe comparison used the submission order. In the demo batch a real participant always comes after the 12 synthetic subletters, so the comparison nearly always said "you would not have gotten a place". That makes GroupMe look worse than it is and could inflate fairness ratings. The report's own threats to validity already say that in lab sessions "submission order follows the schedule, not a race to reply, so the random-order FCFS distribution is the main baseline".
- **What:**
  - **Synthetic demand.** When someone lists a place in a batch that holds the synthetic subletters, each of them also says what they'd pay for it (`storage.add_synthetic_demand`, `data.synthetic.value_for_new_listing`). The model is the demo batch's own (D-13): listed rent × the subletter's overall willingness × a fresh taste factor, and 0 if the dates overlap by less than 30 days. Willingness isn't stored, so it is estimated from the subletter's existing values. The draw is seeded by the two ids, so it is reproducible.
    - Only synthetic rows (ids S1, S2, …) are changed, and only by adding a value for the new place; an existing value is never replaced. Real participants' answers are never touched, and a batch without synthetic subletters is left alone.
    - With the demo batch, 8 of the 12 synthetic subletters' dates fit a May 15 to August 15 place.
  - **GroupMe over random reply orders.** The Results page now says, for example: "With GroupMe, the first person to reply gets the place. We tried 1,000 different reply orders. You got a place about 4 times out of 10. Most often it was Place 3 for $725 a month." For someone leaving a place: "Your place got rented about 9 times out of 10, always for its listed rent of $700 a month." The orders are the seeded 1,000 already used for the group numbers (D-06).
    - The GroupMe card in "How did the whole group do?" now shows averages over those orders.
    - The admin view keeps the submission order and the order switch.
  - **Guards so demo and real data never mix.**
    - `--only e2` refuses a database that holds the synthetic subletters, so they are never reported as the real pilot.
    - The admin page won't import `data/listings.csv` into the demo batch.
    - The session script now says to run round 2 on the demo batch, summarize it with `--only r2`, then archive it before the real valuation survey.
- **Why:** Round 2 has to test whether people understand and accept the prices, and that only works if both sides see a fair picture. Sublessors need to see demand for their place. Subletters need a GroupMe comparison that isn't stacked against GroupMe by their place in the queue.
- **Unchanged:** the mechanism, the 1,000-order distribution and the admin's per-person tables. Real batches get no synthetic demand.
- **Traces to:** the grader's round-2 note (sublessors gain most); D-06 (FCFS baseline), D-13 (synthetic model), D-19 (demo batch); the report's threats to validity.

### D-28 Store what each person was shown, and time each step — *decided 2026-11-14*
- **What:**
  - **The shown outcome.** With the round-2 answers, the app stores what the Results page showed that person: their place and its rent, their gain (renters), the share of random reply orders in which GroupMe gave them a place (or rented their place), their mean GroupMe gain (renters), and how many people were in the batch then (`shown_*` columns).
    - `analysis/round2.py` compares fairness ratings with these gains, ClearSublet minus the GroupMe mean. A row saved without them falls back to the final batch.
    - `shown_rent` can equal a private floor, so it is in `storage.NOT_FOR_RESULTS` with the ids. `run_all` drops those columns before writing any `results/` file.
  - **Times.**
    - Seconds on each wizard step (dates, each place, the check screen) as `step_seconds_json`.
    - Seconds on the listing form for people leaving a place, stored as their `seconds_to_complete`, which was empty before.
    - Seconds from first seeing the results to saving the answers (`results_seconds`).
    - `--only r2` adds `results/r2_times.csv`: median minutes per side for the whole valuation or listing, the results page, and each kind of step.
- **Why:**
  - In a session, later people change the batch, so an earlier person's outcome can change after they rated it. Ratings must be compared with what the person saw.
  - The session protocol asks where people hesitate (FINAL_PLAN.md §5 B2), and the evaluation table has a completion-time target. Per-step times locate the slow screens, and sublessors' time was not recorded at all.
- **Traces to:** FINAL_PLAN.md §5 B2 and B4; D-16 (no floors or ids in results/); D-24.

### D-29 A public listing scan for rent calibration, kept apart from the study listings — *decided 2026-11-30*
- **What:** `data/market_scan/listings_2026-11-30.csv` holds 59 rows read on 2026-11-30 from public pages: the Illinois Abroad Housing Board, Green St Realty's sublease page, illini2illini.app, uiucsublease.xyz, JSM, and a RentCafe Campustown search. Of these, 41 are sublets (29 still open and covering summer 2027) and 24 are landlord asking rents (6 of them only from search snippets, marked `verified = N`). Each row keeps its source URL. Locations are at the block or building level, and there are no names or contact details. `python -m analysis.market_scan` writes `results/market_scan_summary.csv`.
- **Findings, on asking prices, not accepted ones:**
  - Room sublets: median $800, the same as `RENT_MEDIAN`.
  - Open summer-2027 sublets: log-spread 0.25, the same as `RENT_SPREAD`.
  - In the 7 posts that give both, the sublet ask is about 75% of the lease rent (IQR 0.73–0.76).
  - Landlord asks around Green St run about $1,175 (median); sublets in the same area run about $890.
- **Not used for:** `data/listings.csv` or the valuation batch. Most of these are spring+summer or full-year takeovers, and their sublessors have not agreed to take part. The placeholders in `synthetic.py` and `config.py` are unchanged. The scan supports them, but the rent survey (D-26) is still the planned calibration source.
- **Traces to:** FINAL_PLAN.md §4 A1–A2; D-05 (75% floor placeholder); D-13 (synthetic rent model).

### D-30 Made-up example renters in the real batch, left out of E2 — *decided 2026-11-30*
- **What:**
  - The author asked for 30 synthetic sample responses, mixed in with the real valuations, so participants can see how the outcome looks with many renters.
  - Admin → *Example renters* adds n made-up renters (default 30, ids `X1`…`Xn`) to the current batch, and can remove them again. `storage.add_example_renters` builds them from the D-13 value model (`data.synthetic.example_buyers`). Each window starts within 30 days of the earliest listing, so most renters fit most places.
  - Participant screens do not mark them. The author checked with the course professor, who said using synthetic data with the real data is fine (2026-11-30). They are marked only in the admin tab and the database.
  - E2 leaves the example renters out: it rebuilds the market from real respondents only and prints how many it dropped. Round-2 answers are still compared with what each person was shown, which includes the examples (D-28).
  - Refused on an empty batch, in the demo batch, and when examples are already there.
- **Trade-off (author's choice, made knowing it):** the examples bid against real participants and change their prices and places. With 30 examples on the 8 draft places, every price ends 22–49% above the listed rent, and a real renter needs to bid more than that to get a place. The report must say the examples were present, and use E2's real-only numbers.
- **Traces to:** the author's request and the professor's OK (2026-11-30); D-13 (value model); D-16 (E2 on real responses); D-27 (synthetic subletters in the demo batch); D-28.

### D-31 Synthetic generator code removed — *decided 2026-12-01*
- **What:**
  - The author asked for the synthetic response generator code to be removed. Deleted: `data/synthetic.py`, `tests/test_synthetic.py`, `report/screenshots.py`; the demo batch, synthetic demand and *Add example renters* in the app (`storage.load_demo_batch`, `add_synthetic_demand`, `add_example_renters`); and the experiments that drew markets from the generator (E1, simulated E2 `e2s`, E3, E4, and the synthetic constricted-set figure) in `analysis/`.
  - Kept as data: the 30 example renters `X1`…`X30` already in the batch database (unchanged), every `results/*_synthetic*` file, and the screenshots in `report/figures/`. E2 now counts the example renters like every other respondent, at the author's request, which replaces D-30's rule of leaving them out. The app can no longer delete them: `storage.remove_example_renters` and its Admin button were removed too, so they stay in the batch on purpose (approved by the professor).
  - Tests that used the generator now use hand-written batches or `tests/conftest.random_market`.
- **Consequence:** the synthetic results can no longer be regenerated from this repo. Earlier entries (D-13, D-19, D-27, D-30) describe code that is gone.

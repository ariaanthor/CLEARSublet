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
- **Why:** `results/` is committed to a public repository. Aggregates are fine there; pseudonymous IDs and private floors are not.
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

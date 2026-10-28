# ClearSublet — Mid-Semester Check-in Plan

Sources: `proposal_CS470.docx`, the mid-term report rubric (PDF), and `HANDOFF_ClearSublet.md`.
Deliverable: a 4–5 page CHI-style short paper (references don't count toward the limit), plus a working prototype and analysis behind it.

**Due date:** _fill in_. The schedule below runs about 17 days. If you have less time, cut it as described in §8.

---

## 1. What the grade depends on

| Component | Weight | What earns a 4 | Where it comes from in this plan |
|---|---|---|---|
| Design & implementation | 25% | Core flow can be demoed end to end. Each decision traces back to the problem or to related work. | M1 engine, M3 app, `DECISIONS.md` |
| Users & feedback | 20% | A justified population, at least one feedback round, and a clear record of what that feedback changed | Pilot round (§5), `FEEDBACK.md` |
| Course concepts & analysis | 15% | DGS justified against FCFS, run on real or realistic data, with results interpreted **as network findings** | E1–E4 (§4), constricted-set figure |
| Evaluation | 15% | Several metrics, each justified, each with a named baseline and a success threshold | Metrics table (§6) |
| Objective | 10% | Why it matters, why it's hard, and a progress summary at the top | Intro (§7) |
| Related work | 10% | For each source: its contribution, strengths and weaknesses, and an explicit contrast with ClearSublet | Related-work table (§7) |
| Writing | 5% | Every figure is referenced and explained in the text, and the conclusions follow from the evidence | Final pass |

User feedback plus design together are worth **45%**. That makes the pilot round the critical path, not the algorithm.

---

## 2. Decisions needed from you (before or during week 1)

1. **Minimum date overlap** for an edge. The default is ≥ 30 days.
2. **Hosting for the pilot.** Choose one:
   - **Streamlit Community Cloud.** Participants can join remotely. The catch: its filesystem resets on restart, so SQLite/JSON responses can be lost. It needs a persistent backend (Google Sheet or Supabase) or a manual export after every session.
   - **Local, in-person sessions on your laptop.** Simpler and gives zero data-loss risk. It also suits think-aloud pilot sessions better.
   - My recommendation: **local for the 5–8 pilot sessions, then Cloud with a Google-Sheet backend for the wider 10–15 person survey**. If that's too much, use a Google Form for the survey and import its CSV.
3. **Gaps between the handoff and the proposal.** Pick a resolution for each so the report stays consistent:
   - **Headline claim.** The proposal claims "DGS surplus is strictly higher than FCFS." The handoff adds "FCFS loses ≥ 10% on average." Suggestion: keep the proposal's claim as the hypothesis and report 10% as a success threshold.
   - **FCFS baseline.** The proposal uses *actual submission order*; the handoff uses *1,000 random orders*. Suggestion: **report both**. The submission order gives one realized outcome, and the random orders give the distribution.
   - **0.85 × posted-rent floor.** *Resolved 2026-10-28: replaced by an arbitrary 0.75 default, to be reconsidered (D-05).* The handoff calls it "the deepest price cut observed at Rice," and that needs a citation in the report. Without one, call it an assumption and lean on the E4 sensitivity sweep.
   - **"Fig. 1."** The handoff refers to a Fig. 1 (wireframes and an illustrative instance), but the proposal .docx has no figures. If a newer version of the proposal has one, add it to this folder. Otherwise I'll build the hand-checkable fixture from the E&K Ch. 10 example only.
4. **Listings.** You supply 5–10 real UIUC listings. Paraphrase them and strip names and contact details. A date to have them ready: **day 4**.

---

## 3. Workstreams and schedule

Data collection is the long pole, so start recruiting on day 1, in parallel with the code.

| Days | Code (me) | Data / users (you) | Writing (you) |
|---|---|---|---|
| 1–3 | **M1 engine:** data model, overlap graph, DGS with minimal over-demanded set, VCG check, FCFS, metrics, pytest suite (500+ random instances). Set up `DECISIONS.md`, `FEEDBACK.md`, README, git. | Collect the 5–10 listings into `data/listings.csv`. Post the recruiting message for 5–8 pilot participants. | Draft the related-work table (sources in §7) |
| 3–6 | **M3 app MVP:** List / Value / Results pages, SQLite storage, admin "run market," plain-language price explanations. **M2:** synthetic generator. | Schedule pilot sessions. Decide hosting. | Draft intro and problem framing |
| 6–8 | **M4 synthetic experiments:** E1, E3, E4, constricted-set network figure | **Pilot round 1** (5–8 people, about 15 min each, think-aloud). Log each session in `FEEDBACK.md`. | Draft the system-design section with app screenshots |
| 8–10 | Apply the pilot changes, each recorded in `DECISIONS.md` with a link to its feedback entry. Deploy for the survey. | Triage feedback with me | Draft the evaluation-plan section |
| 10–14 | Survey ingestion and the **E2** pipeline on real responses | **Wide survey release** (target 10–15 respondents) through UIUC sublet channels and course peers, plus the Likert question | Users & feedback section |
| 14–17 | `run_all.py` regenerates every figure and CSV. Final numbers. | — | Results and interpretation, conclusion, figure captions, editing pass |

---

## 4. Code and analysis milestones

Follows the handoff's §5. Acceptance criteria are summarized here.

**M1 – Engine** (`clearsublet/`)
- [ ] `market.py`: `Listing`, `Buyer`, overlap edges, net values `w = v − f`, dummy padding
- [ ] `dgs.py`: preferred-seller graph → Hopcroft–Karp → **minimal over-demanded set** → raise prices by 1. Logs each round.
- [ ] `vcg.py`: externality prices via `linear_sum_assignment`, computed with and without each buyer
- [ ] `fcfs.py`: random arrival order, plus the actual submission order
- [ ] `metrics.py`: surplus net of floors, gap %, envy count, match rate, price lift
- [ ] Tests:
  - On 500+ random instances, DGS surplus equals the optimum, **DGS prices equal VCG prices**, DGS envy is 0, and FCFS surplus never exceeds the optimum.
  - Fixture from the E&K Ch. 10 example.
  - ⚠️ **If DGS prices don't match VCG prices, I stop and tell you.** The truthfulness argument depends on that equality.

**M2 – Data**
- [ ] `data/listings.csv` template and loader (applies the 0.85 floor rule when the floor is blank)
- [ ] `data/synthetic.py`: lognormal values around posted rent, summer date windows, configurable ratio and density. Every output is labeled **synthetic**.

**M3 – App** (Streamlit)
- [ ] The three pages. Incompatible listings are greyed out. Includes a "not interested" option, a consent line, pseudonymous IDs, and no names or emails.
- [ ] Results page shows DGS and FCFS side by side: per-person surplus, totals, envy, and why each price rose.
- [ ] Acceptance: valuation page through results page in **under 5 minutes** on a 5–10 listing batch

**M4 – Analysis** (`analysis/run_all.py` → `results/`, one CSV for each figure)
- **E1 correctness:** match rates for surplus, VCG prices, and envy
- **E2 pilot:** DGS vs. the FCFS histogram, gap %, envy, price lift per listing, rounds, whether a constricted set appeared
- **E3 network structure** (the main course-concept result): FCFS gap % against the buyer-to-listing ratio and against overlap density
- **E4 sensitivity:** gap % with floors at 0.80, 0.85, 0.90, and 1.00 × posted rent
- **Figure:** the preferred-seller graph at a round with its constricted set highlighted

**What E3 should say about the network** (hypotheses to test, not conclusions):
- **Competition.** When buyers ≤ listings, there's little competition, so FCFS should lose little. The gap should grow as the ratio rises, because FCFS hands contested units to whoever arrives first rather than whoever values them most.
- **Overlap density.** Sparse overlap graphs leave each buyer few alternatives, so allocation matters less. Denser graphs create more constricted sets and more room for FCFS to misallocate.
- **The point to make in the report:** the gap is a property of graph structure (degree, constricted sets), not just of the valuation numbers.

---

## 5. Users and feedback plan (20%)

- **Population:** UIUC students who have sublet, or expect to, for internships, co-ops, or study abroad. It matches the problem because these students are the ones posting to GroupMe and Discord today.
- **Two tiers:**
  1. **Pilot:** 5–8 people, think-aloud, run in person. Its job is usability feedback that changes the design.
  2. **Survey:** 10–15 people. Its job is valuation data for E2, plus Likert ratings.
- **Per-session protocol:**
  1. Give the consent line.
  2. They value the batch while thinking aloud, and you time them.
  3. Show the results page.
  4. Ask three questions: Was anything confusing? Did the price explanation make sense? Would you trust this over a GroupMe post?
  5. Collect the Likert ratings for fairness and ease.
- **Record:** each `FEEDBACK.md` entry links to the `DECISIONS.md` entry it caused. The report then gets a "feedback → change" table.
- **Likely feedback worth planning for:**
  - Valuing a listing in dollars is hard without anchors. Possible fix: show posted rent as the slider's default.
  - Users may not understand why price went above posted rent. Possible fix: a plain-language explanation.
  - Too many listings is tiring. Possible fix: cap the batch at about 8.
- **Ethics:** this is a class-project pilot with no PII and pseudonymous IDs. Check the course policy on whether any IRB or exempt step is needed.

---

## 6. Evaluation metrics (15%)

| Metric | Why | Baseline | Success looks like |
|---|---|---|---|
| Total surplus net of floors | The social-welfare claim at the heart of the proposal | FCFS: actual submission order, plus 1,000 random orders (mean, median, 5th and 95th percentiles) | DGS > FCFS mean, ideally a gap of at least 10% |
| Envy count | Fairness: nobody would rather have someone else's unit at its price | FCFS mean over orders | DGS = 0, FCFS > 0 |
| Match rate (people housed) | Whether efficiency comes at the cost of fewer matches | FCFS | DGS ≥ FCFS |
| Price lift over posted rent | Sublessor side. The proposal argues sublessors under-price. | Posted rent (what FCFS charges) | Positive lift on contested units only |
| Time to complete valuation | Usability cost of the mechanism | The 5-minute target; GroupMe takes about 1 minute to reply | Median under 5 minutes |
| Likert fairness and ease | Whether users actually notice the gain | Respondents' own past GroupMe/Discord experience | Median ≥ 4 out of 5 |

**Threats to validity** to state in the report:
1. Valuations are hypothetical.
2. The sample is small.
3. FCFS charges posted rent while DGS uses the floor as reserve, which can favor DGS. The E4 run at 1.00 × posted rent removes that asymmetry, so cite it.
4. Unit demand is assumed.

---

## 7. Report outline (4–5 pages)

1. **Introduction**, about 0.6 page (Objective):
   - The problem: FCFS through GroupMe and Discord.
   - Why it matters: recurring and high-stakes, and surplus is lost on both sides.
   - Why it's hard:
     - Valuations are private.
     - The market is two-sided, with date constraints that make it a sparse bipartite graph.
     - The market is thin.
     - Any mechanism must stay simple enough for students to use.
   - A **progress summary**: what's built, what's tested, the pilot results.
2. **Related work**, about 0.8 page. Use a table with columns for contribution, strengths, weaknesses, and contrast.
   - **Apps:** Homey, Subleasier, SublettingU, SubleaseIV. All of them solve discovery, none solve allocation.
   - **Theory:**
     - Shapley & Shubik (1971), the assignment game
     - Demange, Gale & Sotomayor (1986)
     - Leonard (1983), which shows minimum Walrasian prices equal VCG prices and grounds the truthfulness argument
     - E&K Ch. 10
   - **Allocation baselines:** Abdulkadiroğlu & Sönmez (1998), random serial dictatorship. FCFS with random arrival *is* RSD at fixed prices, which frames the baseline in the literature.
   - **Practical market design:** Roth (2002) on market design and the thin-market and congestion problems. Optionally, Bertsekas' auction algorithm as the computational counterpart.
3. **System design**, about 1.2 pages (Design & implementation):
   - Flow diagram and screenshots of the three pages.
   - An algorithm box for DGS.
   - A table of design decisions, each traced to the problem, related work, or feedback.
4. **Network analysis**, about 1 page (Course concepts):
   - The bipartite overlap graph, the preferred-seller graph, and the constricted-set figure.
   - Results from E1, E3, and E4, plus E2 if the survey data is in.
   - What those results say about the network.
5. **Users and feedback**, about 0.6 page: the population and why, the pilot protocol, and the feedback-to-change table.
6. **Evaluation plan**, about 0.5 page: the metrics table from §6, the remaining data collection, and threats to validity.
7. **Conclusion and next steps**, then **References**.

---

## 8. If time is short (cut in this order)

1. Drop Cloud hosting. Run everything locally and use a Google Form for the survey.
2. Shrink E3 to a single sweep (buyer-to-listing ratio).
3. Report E2 on whatever responses exist, even 5, and label it preliminary.
4. **Never cut:** the pilot round and its feedback-to-change record (worth 20%), or the DGS = VCG test.

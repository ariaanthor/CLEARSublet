# ClearSublet — Final-Phase Plan (after the midterm)

Written 2026-11-13 for whoever picks this up next, human or agent. Read this file, then `README.md`, `DECISIONS.md`, `FEEDBACK.md`, and `report/README.md`.

**Final deadline:** _fill in_. The schedule in §7 assumes about four weeks; §8 says what to cut if there is less.

---

## 1. Where things stand

- **Midterm:** 100/100. Grader's note, which sets the agenda for round 2:
  > Round 1 feedback was mostly about looks, so in round 2 test whether actual subletters understand the prices and find them fair, especially since most of the gain goes to sublessors.
- **Code (commit `a83a38c` on `master`):** DGS engine verified against VCG on 500 instances; Streamlit app with three pages (List / Value / Results) plus an Admin tab; E1–E4 and a simulated E2; 43 passing tests.
- **Data:** none real yet. `data/listings.csv` is header-only and there is no live `data/responses/clearsublet.db` (only an archived practice run). Round-1 participants gave their own apartments and rents informally and are passing the study on to friends. Those rents are not in the repo.
- **Feedback:** round 1 = 3 students, 10 scenarios of 3×3; process 4/5, usability 3.5/5; complaints were about readability (monotone color, janky boxes, prototype look). It led to the D-20 redesign.
- **Report:** `report/main.tex`, a 5-page body. The final report extends it (§6).

## 2. Goals for the final phase

1. **Real data.** One real batch of 5–10 UIUC listings valued by 10–15 students, run through the existing E2 pipeline. Use the collected rents to calibrate the synthetic model.
2. **Round 2: understanding and fairness.** With actual subletters, test whether people **understand why each price is what it is** and **find the prices fair**, from both sides: subletters, who gain little in simulation, and sublessors, who gain most.
3. **A UI anyone can use.** Readable by a middle schooler and usable by someone with little computer experience, without changing what the mechanism measures.
4. **Final report** with real results, round 2, and what it changed.

## 3. Ground rules (do not break these)

- **Never invent data, quotes, ratings, or participants.** Anything the author has not supplied stays a placeholder (`\todo{}` in the report, `_fill in_` in markdown).
- **Privacy (D-09, D-16):** no names, emails, phone numbers, or exact addresses anywhere. `data/responses/` stays git-ignored, and `results/` gets aggregates only, with no respondent IDs and no floors.
- **Don't bias the valuations.** The amount field starts blank (D-07). Do not pre-fill it with posted rent, and do not show other people's numbers. Any helper, such as quick-pick buttons, must be identical for every participant and recorded in `DECISIONS.md`.
- **Keep the honesty explanation true.** "You never pay more than you enter, and your rent depends on what others want, not on your own number" holds for DGS minimum prices. Don't reword it into something stronger.
- **Floors stay private** (an uncontested price equals the floor; see D-15).
- Every design change gets a `DECISIONS.md` entry, and every feedback round gets a `FEEDBACK.md` entry linking to the decisions it caused.
- Run `pytest` after every change, and rerun `python report/screenshots.py` when the UI changes.
- Commit only when the user asks. End commit messages with the attribution line in use (`Co-Authored-By: ...`). The author pushes `master` to the private GitHub repository (`origin`) themselves; agents don't push.

---

## 4. Workstream A: data collection

### A1. Listings (needed for the real batch)
- **Source:** current UIUC sublet posts (GroupMe, Discord, Facebook) and the round-1 referral network.
- **Collect per listing:** a short paraphrased description ("2BR near Green St, private bath"), start/end dates, posted rent, and, if the sublessor will give it, the lowest rent they'd accept. Leave it blank if not; the loader then uses 75% (D-05).
- **Store** in `data/listings.csv` (format in `data/README.md`) and load it from the Admin tab.
- **Target:** 8 listings, matching the simulated batch size, so the real batch can be compared with E2 directly.

### A2. Rent and housing survey (remote, for calibration and recruiting)
For people who won't come to an in-person session. Use a **Google Form** (simplest for snowball sharing) and export a CSV. No names or emails in the form; if people want to be contacted for a session, use a separate sign-up form so contact details never sit next to answers.

Draft questions (keep the wording this simple):
1. Are you a UIUC student? (Yes / No; end the form if No)
2. Where do you live now? (Apartment / House / Dorm / Other)
3. About how much is your rent per month? ($ amount)
4. Have you ever sublet your place to someone? (Yes / No)
5. Have you ever rented someone else's place for a summer or semester? (Yes / No)
6. Do you think you will need one, or need to sublet yours, next summer? (I need a place / I'm leaving my place / Both / Neither / Not sure)
7. How did you find a subletter or a place last time? (GroupMe / Discord / Facebook / Friends / Other / Never did)
8. How long did it take? (Under a week / 1–4 weeks / Over a month / Never found one)
9. Did the person who got the place pay what it was worth, more, or less? (Optional free text)

Use the answers to:
- **Calibrate the synthetic model** in `data/synthetic.py`: replace the `RENT_MEDIAN = 800` / `RENT_SPREAD = 0.25` placeholders with the median and log-spread of the reported rents (D-13 explains the model). Then rerun `python -m analysis.run_all` and update every number quoted in the report. Check with a recompute script like the one described in §6.
- **Describe the population** in the report: share with subletting experience, and how people found subletters (this backs up the FCFS baseline).
- **Recruit:** people who answer 4–6 with "Yes" are the round-2 and survey participants.

### A3. Valuation survey (the real batch, 10–15 respondents)
- Runs **in the app**, because valuations must go through the mechanism, either in person on the laptop (D-08) or in a few short group sessions.
- If remote valuations become necessary, D-08 already names the option: a Google Form with one amount field per listing, imported into the database. Write a small importer, `data/import_form.py`, that maps form rows to `Buyer` objects and calls `storage.save_response`. Keep the form's question order identical to the app.

---

## 5. Workstream B: round 2 (understanding and fairness)

### B1. Who
5–8 **actual subletters or sublessors**, screened with A2 questions 4–6. Aim for both roles, at least 2 sublessors, because the fairness question is about who gains. Record each participant's role and experience in `FEEDBACK.md` (no identifying details).

### B2. Session script (~20 minutes, in person, think-aloud)
1. Consent line; explain they can stop anytime.
2. **Subletters:** value the batch (the real one if ready, else the demo batch). **Sublessors:** list a unit, then watch one subletter round.
3. Results page. Then ask, before explaining anything, the comprehension questions in B3.
4. Fairness and usability questions (B3).
5. Debrief: explain anything they got wrong, and note what confused them.

Log for each person: completion time (the app records it), where they hesitated or asked for help, comprehension answers, ratings, their own gain under each mechanism (already logged, D-16), and quotes.

### B3. Questionnaire

Build this **into the app's Results page** in place of the current two radio buttons, so answers join to each respondent's gain (extend `storage.save_ratings` / the `responses` table; add columns, and keep old ones). Every item must be readable at grade 6–8.

**Comprehension (objective, scored right/wrong):**
1. "Why did your place cost what it did?" Multiple choice built from that person's own price reason: the correct reason from `explain.py` plus two plausible wrong ones (e.g. "the sublessor chose it", "it was random").
2. "If you had typed a higher number for your place, would you have paid more?" (Yes / No / Not sure). Correct answer: No, as long as you'd still get the same place. This tests whether they understood why honesty is safe.
3. "Some places cost more than their listed rent. Why?" (More than one person wanted it / The app made a mistake / The sublessor raised it / Not sure)
4. Sublessors only: "Can ClearSublet rent your place for less than your lowest price?" (Yes / No / Not sure; correct: No)

**Fairness and trust (1–5, labelled ends):**
5. "The price I got was fair." (outcome fairness)
6. "The way ClearSublet decides prices is fair." (procedural fairness)
7. "ClearSublet's prices sometimes go above the listed rent. That is fair." This is the grader's question about sublessor gains.
8. "I would use ClearSublet instead of posting in GroupMe." (trust and intent)

**Usability:** use either the full **System Usability Scale** (10 items; Brooke 1996) or **UMUX-Lite** (2 items; Lewis, Utesch & Maher, CHI 2013) to keep sessions short. A standard scale gives the final report a stronger usability number than one 1–5 rating, and round 1's 3.5 stays the baseline. Recommendation: UMUX-Lite in the app, plus "What was hardest?" as open text.

**Open:** "What was confusing?" and "Anything you'd change?"

### B4. What to analyze
- Comprehension score per question. Success: most participants answer 1–3 correctly. Questions people miss show which explanations need rewriting.
- **Outcome vs. procedural fairness,** split by role. Do subletters rate the *procedure* fair even when their *outcome* is no better? Do sublessors rate it fairer?
- **Ratings vs. own gain:** for each respondent, compare their fairness rating with `dgs_gain − fcfs_gain_submission_order`. With so few people, describe the pattern (a scatter or a small table); don't run significance tests. *(Changed by D-27/D-28: the comparison uses the gains each person was shown, with GroupMe as the mean over random reply orders. In the demo batch a participant always comes after the synthetic subletters, so the submission order is stacked against GroupMe. `python -m analysis.run_all --only r2` computes it.)*
- **Usability** against round 1's 3.5, or as a UMUX-Lite/SUS score.
- Each finding leads to a design change (D-21, D-22, …) or a stated reason for no change.

---

## 6. Workstream C: a UI for anyone

**Target reader:** a 12–14-year-old, or an adult who rarely uses computers. Concretely: grade 6–8 reading level, one thing to do per screen, no unexplained words, nothing important hidden behind hover or expanders.

### C1. Structure (highest impact first)
1. **Start screen with a role choice.** Two large buttons: "I want to rent a place for the summer" and "I'm leaving my place and want someone to take it." Each leads to its own short flow, and a subletter never sees the listing form. Keep a small "Study admin" entry point only in the admin tab (`/?admin=1`).
2. **Valuation as a short wizard instead of one long page:**
   - Step 1, "When do you need a place?" (dates only, with a big Next button).
   - Step 2, the places that fit, **one card per screen or a short list**, each with one question: "What's the most you'd pay each month for this place?" plus a clear "I don't want this place" button. Show places that don't fit in a collapsed "These don't match your dates (3)" list, or omit them.
   - Step 3, review: a plain list ("Place 2: $650 · Place 3: don't want") with "Change" next to each, and a big "Send my answers" button.
   - The progress indicator ("2 of 5 done") goes at the top of every step.
   - Back buttons on every step, and no data loss when going back. Keep the existing `st.session_state` keys (`v_*`, `ni_*`, `need_*`) so `participant.start_new()` and the tests keep working, or update both together.
3. **Results that answer "What did I get, and why?"**, in this order:
   - A big, plain sentence: "You got **Place 3** for **$787 a month**."
   - Why, in one sentence for **their** place (from `explain.py`): "Two people wanted this place, so the price went up until only one still did."
   - Comparison: "If people had just replied to a GroupMe post, you would not have gotten a place."
   - Then the round-2 questions.
   - Everything about the whole group (totals, envy counts, every listing's table, the 1,000-orders expander) moves into one expander, "How did the whole group do?", or to the admin view only.
4. **No dead ends.** Every screen says what to do next. "Results are not open yet" becomes "You're done for now! Please hand the laptop back."
5. **Hide study controls from participants.** "Start next participant" and the participant ID go to the admin tab or sit behind the admin flag. Today a participant can press the button and reset their own session.

### C2. Words
Replace jargon everywhere, including table headers, help text, and errors. Keep a glossary in `app/ui.py` so the wording is consistent.

| Now | Plain version |
|---|---|
| Value the batch | Tell us what you'd pay |
| batch | this group of places |
| posted rent | listed rent |
| floor / lowest rent you'd accept | the lowest rent you'll take (only you see this) |
| Total value created | (admin only, or) "How well the places matched people" |
| People who'd rather have another place | People who wished they got a different place |
| First come, first served / FCFS | "If people just replied to a GroupMe post" |
| L1 · Synthetic unit 1 | Place 1: 2-bedroom near Green St |
| Not interested | I don't want this place |
| Submit | Send my answers |

Rules: sentences under ~15 words; one idea per sentence; numbers as "$650 a month", not "$650/mo"; dates as "May 15 to Aug 15"; no abbreviations. Check every user-facing string with a readability formula (Flesch–Kincaid grade ≤ 7). A small test that pulls the strings from `app/ui.py` and asserts the grade would keep it from drifting; the formula is simple enough to implement without a new dependency.

### C3. Look and feel
- **Bigger text and targets:** `baseFontSize` in `.streamlit/config.toml` (supported by the installed Streamlit 1.66; try 18–20px), large primary buttons, and generous spacing.
- **Contrast and color:** keep blue = ClearSublet and orange = GroupMe/FCFS (matching the report figures), but never use color alone: every badge also has a word or icon ("✓ Dates fit"). Check text contrast against WCAG AA (4.5:1).
- **Inputs:** a `$` in front of the amount, no `−`/`+` steppers if they confuse people (test it), and an error message next to the field it's about, not at the bottom.
- **Layout:** `layout="centered"` instead of `wide` for the participant pages, so lines stay short.

### C4. How to know it worked
- Round 2 (B3): comprehension scores, usability score vs. 3.5, and the number of times a participant needed help, logged per step.
- **Success criteria to add to the report's evaluation table:** a median participant finishes valuation without help; most answer comprehension questions 1–3 correctly; usability improves on round 1.
- Retake the screenshots (`python report/screenshots.py`). The script uses field labels and page headings, so update its selectors when wording changes.

---

## 7. Schedule (about four weeks)

| Week | Data (author) | App and analysis (agent) | Report |
|---|---|---|---|
| 1 | Send the A2 rent form through round-1 participants and sublet channels. Start collecting 8 listings. Check whether the course needs any IRB or exempt step. | C1 items 1, 4, 5 (role start screen, no dead ends, hide admin controls). C2 word replacements. C3 font size and layout. Tests and screenshots. | — |
| 2 | Recruit round-2 participants from A2. Finish listings. | C1 items 2–3 (wizard, results order). B3 questionnaire in the app, with storage columns and tests. Readability test. | Draft the round-2 protocol for §5. |
| 3 | **Round 2 sessions** (5–8 people), logged in `FEEDBACK.md`. | Apply round-2 fixes (D-21+). Calibrate the synthetic model from A2 rents; rerun `analysis.run_all`. | Users & feedback: round 2 and what it changed. |
| 4 | **Valuation survey** on the real batch (10–15). | `python -m analysis.run_all --only e2` on the real database. Fairness vs. own-gain analysis. | Real E2 results, the real batch on the E3 curves, final numbers, figures, conclusion. |

## 8. If time is short (cut in this order)
1. Keep the valuation page as one scrolling page instead of a wizard; keep the review step.
2. Use UMUX-Lite and drop SUS.
3. Run the valuation survey on whatever responses exist (even 6–8) and label it preliminary.
4. **Never cut:** round 2 with comprehension and fairness questions (the grader asked for it), the real batch through E2, and the feedback-to-change record.

## 9. Final report changes
- **Users & feedback:** round 2's participants, the comprehension and fairness results split by role, and a feedback → change table (`FEEDBACK.md` summary).
- **Evaluation:** real-batch results against each metric in Table 3: gap to the FCFS mean, envy, match rate, price lift, completion time, ratings. Add the comprehension and usability criteria.
- **Course concepts:** the real batch's gap placed on the E3 curves at its observed ratio and density, plus whether the calibrated synthetic model changes any E3/E4 conclusion.
- **Fairness discussion:** does the 84%-to-sublessors split show up in real data, and do subletters still find the outcome fair?
- Keep every number traceable to `results/*.csv`. Before submitting, recompute every quoted number from the CSVs with a script, as was done for the midterm.
- Follow `report/README.md` for layout. Each full-width float is defined a page before it is discussed, and the body length must be checked after every edit. Confirm the final report's page limit with the author.

## 10. Decisions needed from the author
1. Final deadline and page limit.
2. Google Form for the remote rent survey (recommended) or in-app.
3. SUS (10 items) or UMUX-Lite (2 items) for usability.
4. Wizard valuation (recommended) or one improved page.
5. Whether the course requires an IRB or exempt determination for the survey.
6. Whether to show "quick-pick" amount buttons. The default is no, because of anchoring (D-07).

**Answers (author, 2026-11-13):**
1. 3 to 4 weeks. Get the surveys and trials out as soon as possible; the author does the rest of the report. Page limit: _fill in_.
2. Google Form (D-21).
3. UMUX-Lite (D-24).
4. Wizard (D-22).
5. No IRB step: nobody is required to respond. Add a disclosure of what the data is used for instead (D-21).
6. No quick-picks (D-22).

# ClearSublet

Market-clearing prices for college sublease allocation (CS 470, Social & Information Networks, UIUC).

Today, students subletting over the summer post in GroupMe or Discord and take whoever replies first. ClearSublet instead models listings and prospective subletters as a bipartite matching market (Easley & Kleinberg, Ch. 10). It runs the Demange–Gale–Sotomayor ascending auction to compute market-clearing prices and an assignment. It then shows that outcome side by side with a simulated first-come-first-served (FCFS) outcome on the same responses.

## Layout

```
clearsublet/   market.py (data model, overlap graph)  dgs.py  vcg.py  fcfs.py  metrics.py  explain.py  config.py
app/           streamlit_app.py  ui.py (all participant wording)  storage.py  participant.py  questionnaire.py
               views/ (start, list_unit, value_batch, results, admin)
surveys/       Google Form drafts (rent survey, contact sign-up) and the round-2 session script
data/          listings.csv (real listings, hand-entered)  synthetic.py  calibrate_rents.py  responses/ (git-ignored)
analysis/      run_all.py  experiments.py  round2.py  plots.py
results/       figures (PNG) + one CSV per figure
tests/         pytest suite + fixtures/
DECISIONS.md   design decisions and what each traces to
FEEDBACK.md    pilot session log
MIDTERM_PLAN.md
report/        main.tex (ACM CHI style), references.bib, screenshots.py (Figure 1), figures/, README
```

## Setup (Windows, PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run

All commands run from the repo root.

Tests:

```powershell
pytest
```

App:

```powershell
streamlit run app/streamlit_app.py
```

Participants use the tab that opens (http://localhost:8501). It starts on a screen that asks which side they are on and has no menu (D-22). Open a second tab at http://localhost:8501/?admin=1 for the Admin page: import `data/listings.csv`, open or close Results, see responses and round-2 answers, add or remove made-up example renters (D-30), and archive practice runs. To start the next participant, tap **Start the next person** on the participant's last screen, or reload the participant tab.

Analysis (writes figures and CSVs to `results/`; the full run takes several minutes):

```powershell
python -m analysis.run_all
```

Add `--quick` for a fast pipeline check, or `--only e1 e2s e3 e4 figures` to run selected steps. `e2s` is the simulated pilot (E2 on synthetic pilot-sized batches, D-19); `e2` runs on the real pilot database once it exists. `r2` summarizes the round-2 questions (comprehension, fairness, UMUX-Lite, fairness against the gains each person was shown, and time per step) into `results/r2_*`, once anyone has answered them (D-26, D-28). `e2` refuses a database that holds the synthetic demo batch (D-27), and leaves out example renters (ids `X1`, `X2`, …, D-30).

Rent survey (after downloading the Google Form's CSV into `data/responses/`):

```powershell
python -m data.calibrate_rents data/responses/rent_survey.csv
```

It writes aggregates to `results/rent_survey_summary.csv` and prints suggested `RENT_MEDIAN` / `RENT_SPREAD` values for `data/synthetic.py`; it never edits that file (D-26).

## Status

| Milestone | State |
|---|---|
| M1 engine (DGS, VCG check, FCFS, metrics) | Done. DGS prices equal VCG prices on 500 random instances. |
| M2 data | The synthetic generator is done (D-13). `listings.csv` has a header only, waiting for real listings. |
| M3 app | Done. Redesigned for first-time users after feedback round 1 (D-20), then for a middle-school reading level and little computer experience (D-22, D-23): a start screen that asks the side, a step-by-step valuation with a check screen, results that lead with "You got Place 3 for $787 a month" and why, and the round-2 questionnaire stored next to each person's gain (D-24). `tests/test_readability.py` keeps the wording near grade 7 (D-25). Amount boxes start blank with no quick-picks (D-07). |
| M4 analysis | E1, E3, E4, the constricted-set figures and a simulated pilot (E2 on synthetic pilot-sized batches, D-19) are done. Real E2 runs once the pilot database exists (D-16). |
| Pilot | Local, in person (D-08). Round 1 done (3 participants, FEEDBACK.md); it led to the interface redesign in D-20. Round 2 (understanding and fairness) is ready to run on the demo batch, where the synthetic subletters also value places listed during a session and the GroupMe comparison uses random reply orders (D-27): script in `surveys/round2_session_script.md`. The remote rent survey and contact form are drafted in `surveys/` (D-21). |
| Report | Midterm version in `report/` (5-page body), with app screenshots on a synthetic demo batch (`report/screenshots.py`). Section 5 reports feedback round 1 and the redesign it led to. |

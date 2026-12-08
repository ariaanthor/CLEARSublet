# ClearSublet

Market-clearing prices for college sublease allocation (CS 470, Social & Information Networks, UIUC).

Today, students subletting over the summer post in GroupMe or Discord and take whoever replies first. ClearSublet instead models listings and prospective subletters as a bipartite matching market (Easley & Kleinberg, Ch. 10). It runs the Demange–Gale–Sotomayor ascending auction to compute market-clearing prices and an assignment. It then shows that outcome side by side with a simulated first-come-first-served (FCFS) outcome on the same responses.

## Layout

```
clearsublet/   market.py (data model, overlap graph)  dgs.py  vcg.py  fcfs.py  metrics.py  explain.py  config.py
app/           streamlit_app.py  ui.py (all participant wording)  storage.py  participant.py  questionnaire.py
               views/ (start, list_unit, value_batch, results, admin)
surveys/       Google Form drafts (rent survey, contact sign-up), the round-2 session script, and
               round2_async.md (the worked-example questionnaire used for round 2)
data/          listings.csv (real listings, hand-entered)  calibrate_rents.py  responses/ (git-ignored)
               market_scan/ (public UIUC listing scan, 2026-11-30, and the draft summer-2027 batch)
analysis/      run_all.py  experiments.py  round2.py  round2_chat.py  market_scan.py  plots.py
results/       figures (PNG) + one CSV per figure
tests/         pytest suite + fixtures/
DECISIONS.md   design decisions and what each traces to
FEEDBACK.md    pilot session log
MIDTERM_PLAN.md, FINAL_PLAN.md
report/        final.tex (final report), main.tex (midterm), references.bib, figures/,
               presentation_script.md, README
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

Participants use the tab that opens (http://localhost:8501). It starts on a screen that asks which side they are on and has no menu (D-22). Open a second tab at http://localhost:8501/?admin=1 for the Admin page: import `data/listings.csv`, open or close Results, see responses and round-2 answers (including how many example renters the batch holds, D-30), and archive practice runs. To start the next participant, tap **Start the next person** on the participant's last screen, or reload the participant tab.

Analysis (writes figures and CSVs to `results/`; the full run takes several minutes):

```powershell
python -m analysis.run_all
```

Add `--quick` for a fast pipeline check, or `--only e2 r2 figures` to run selected steps. `e2` runs on the real pilot database once it exists. `r2` summarizes the round-2 questions (comprehension, fairness, UMUX-Lite, fairness against the gains each person was shown, and time per step) into `results/r2_*`, once anyone has answered them (D-26, D-28). `e2` counts the example renters (ids `X1`, `X2`, …, D-30) like every other respondent (D-31). The synthetic generator and the experiments that used it (E1, simulated E2, E3, E4) were removed from the code; their earlier outputs stay in `results/*_synthetic*`.

Rent survey (after downloading the Google Form's CSV into `data/responses/`):

```powershell
python -m data.calibrate_rents data/responses/rent_survey.csv
```

It writes aggregates to `results/rent_survey_summary.csv` and prints the fitted rent median and spread (D-26).

Public listing scan (writes `results/market_scan_summary.csv`):

```powershell
python -m analysis.market_scan
```

Round 2 as run (in person, worked example; reads `data/responses/round2_chat.csv`, anonymized as P01–P10, and writes `results/r2_chat_*`):

```powershell
python -m analysis.round2_chat
```

Report (run in `report/`; tectonic reruns LaTeX and BibTeX itself):

```powershell
tectonic final.tex
```

To demo or practise without writing to the real batch, point the app at a copy of the database:

```powershell
Copy-Item data\responses\clearsublet.db data\responses\demo.db -Force
$env:CLEARSUBLET_DB = "data\responses\demo.db"; streamlit run app/streamlit_app.py
```

## Status

| Milestone | State |
|---|---|
| M1 engine (DGS, VCG check, FCFS, metrics) | Done. DGS prices equal VCG prices on 500 random instances. |
| M2 data | A public scan of 41 UIUC sublet posts and 18 landlord rents (`data/market_scan/`, D-29) gave the 8 summer-2027 places of the evaluation batch. No real renter valuations came in, so the batch's renters are 30 example renters (D-30). `listings.csv` itself has a header only. |
| M3 app | Done. Redesigned for first-time users after feedback round 1 (D-20), then for a middle-school reading level and little computer experience (D-22, D-23): a start screen that asks the side, a step-by-step valuation with a check screen, results that lead with "You got Place 3 for $787 a month" and why, and the round-2 questionnaire stored next to each person's gain (D-24). `tests/test_readability.py` keeps the wording near grade 7 (D-25). Amount boxes start blank with no quick-picks (D-07). |
| M4 analysis | E1, E3, E4 and the simulated pilot were run on synthetic markets; their outputs stay in `results/*_synthetic*`, but the generator code was removed (D-31), so they can't be re-run from this repo. E2 on the evaluation batch (8 places, 30 example renters) is in the final report. |
| Pilot | Local, in person (D-08). Round 1 done (3 participants, FEEDBACK.md); it led to the interface redesign in D-20. Round 2 done (10 participants, in person): a worked example with the comprehension and fairness questions (`surveys/round2_async.md`, scored by `analysis/round2_chat.py`); each person also tried the app freely, unrecorded. |
| Report | Final report in `report/final.tex` (ACM single-column, 11 pages); the midterm is `report/main.tex`. |

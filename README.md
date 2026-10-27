# ClearSublet

Market-clearing prices for college sublease allocation (CS 470, Social & Information Networks, UIUC).

Today, students subletting over the summer post in GroupMe or Discord and take whoever replies first. ClearSublet instead models listings and prospective subletters as a bipartite matching market (Easley & Kleinberg, Ch. 10). It runs the Demange–Gale–Sotomayor ascending auction to compute market-clearing prices and an assignment. It then shows that outcome side by side with a simulated first-come-first-served (FCFS) outcome on the same responses.

## Layout

```
clearsublet/   market.py (data model, overlap graph)  dgs.py  vcg.py  fcfs.py  metrics.py  config.py
app/           streamlit_app.py  storage.py  views/ (list_unit, value_batch, results)
data/          listings.csv (real listings, hand-entered)  synthetic.py  responses/ (git-ignored)
analysis/      run_all.py  experiments.py  plots.py
results/       figures (PNG) + one CSV per figure
tests/         pytest suite + fixtures/
DECISIONS.md   design decisions and what each traces to
FEEDBACK.md    pilot session log
MIDTERM_PLAN.md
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

Analysis (writes figures and CSVs to `results/`; the full run takes several minutes):

```powershell
python -m analysis.run_all
```

Add `--quick` for a fast pipeline check, or `--only e1 e3 e4 figures` to run selected steps.

## Status

| Milestone | State |
|---|---|
| M1 engine (DGS, VCG check, FCFS, metrics) | Done. DGS prices equal VCG prices on 500 random instances. |
| M2 data | The synthetic generator is done (D-13). `listings.csv` has a header only, waiting for real listings. |
| M3 app | All three pages and SQLite storage are wired up. "Run market" works. Results still needs per-person surplus, envy, and price explanations. |
| M4 analysis | E1, E3, E4 and the constricted-set figures are done on synthetic data. E2 waits for pilot responses. |
| Pilot | Local, in person (D-08) |

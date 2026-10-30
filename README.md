# ClearSublet

Market-clearing prices for college sublease allocation (CS 470, Social & Information Networks, UIUC).

Today, students subletting over the summer post in GroupMe or Discord and take whoever replies first. ClearSublet instead models listings and prospective subletters as a bipartite matching market (Easley & Kleinberg, Ch. 10). It runs the Demange–Gale–Sotomayor ascending auction to compute market-clearing prices and an assignment. It then shows that outcome side by side with a simulated first-come-first-served (FCFS) outcome on the same responses.

## Layout

```
clearsublet/   market.py (data model, overlap graph)  dgs.py  vcg.py  fcfs.py  metrics.py  explain.py  config.py
app/           streamlit_app.py  storage.py  participant.py  views/ (list_unit, value_batch, results, admin)
data/          listings.csv (real listings, hand-entered)  synthetic.py  responses/ (git-ignored)
analysis/      run_all.py  experiments.py  plots.py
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

Participants use the tab that opens (http://localhost:8501). Open a second tab at http://localhost:8501/?admin=1 for the Admin page: import `data/listings.csv`, open or close Results, see responses, and archive practice runs. Between participants, click **Start next participant** in the sidebar (D-17).

Analysis (writes figures and CSVs to `results/`; the full run takes several minutes):

```powershell
python -m analysis.run_all
```

Add `--quick` for a fast pipeline check, or `--only e1 e2s e3 e4 figures` to run selected steps. `e2s` is the simulated pilot (E2 on synthetic pilot-sized batches, D-19); `e2` runs on the real pilot database once it exists.

## Status

| Milestone | State |
|---|---|
| M1 engine (DGS, VCG check, FCFS, metrics) | Done. DGS prices equal VCG prices on 500 random instances. |
| M2 data | The synthetic generator is done (D-13). `listings.csv` has a header only, waiting for real listings. |
| M3 app | Done. The Results page shows both outcomes, the viewer's own gain, envy, a reason for each price, and fairness/ease ratings (D-15). Shared-laptop participant flow and Admin tab (D-17). Redesigned for first-time users after feedback round 1, with a color theme in `.streamlit/config.toml` (D-20). D-07 (valuation input) is still open for the pilot. |
| M4 analysis | E1, E3, E4, the constricted-set figures and a simulated pilot (E2 on synthetic pilot-sized batches, D-19) are done. Real E2 runs once the pilot database exists (D-16). |
| Pilot | Local, in person (D-08). Round 1 done (3 participants, FEEDBACK.md); it led to the interface redesign in D-20. Round 2 next. |
| Report | Midterm version in `report/` (5-page body), with app screenshots on a synthetic demo batch (`report/screenshots.py`). Section 5 reports feedback round 1 and the redesign it led to. |

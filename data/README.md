# Data

## `listings.csv` (real listings, supplied by hand)

One row per real UIUC sublease listing taken from sublet channel history. Paraphrase the unit name, and strip names, phone numbers, and exact addresses.

| Column | Format | Notes |
|---|---|---|
| `id` | `L1`, `L2`, … | Unique, stable |
| `name` | text | Short description, e.g. "2BR near Green St, private bath" |
| `start`, `end` | `YYYY-MM-DD` | Sublease dates |
| `posted_rent` | integer $/month | The rent as posted |
| `floor` | integer $/month or blank | If blank, the loader uses `round(0.75 * posted_rent)`, an arbitrary placeholder (see `clearsublet/config.py`, D-05) |

## `synthetic.py`

Generates synthetic markets for the experiments. Every output from it is labeled `synthetic` in file names and plot titles.

## `calibrate_rents.py`

`python -m data.calibrate_rents data/responses/rent_survey.csv` reads the rent survey's Google Form export (`surveys/rent_survey.md`) and writes aggregates only to `results/rent_survey_summary.csv`: rent median and quartiles, the log-rent spread, and the share of each answer to the housing and subletting questions. It prints suggested `RENT_MEDIAN` and `RENT_SPREAD` values but never edits `synthetic.py` (D-26). Keep the CSV itself in `responses/`.

## `responses/`

The SQLite database the app writes to: listings plus pseudonymous valuation responses. It is **git-ignored**, so pilot data never ends up on GitHub.

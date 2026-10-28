# Mid-semester report

`main.tex` is the report in ACM CHI style (`acmart`, `sigconf`, two columns). The bibliography is `references.bib`.

## Compile locally

Tectonic 0.17.0 is installed at `%LOCALAPPDATA%\Programs\tectonic\tectonic.exe` (it is not on PATH). From this folder:

```powershell
& "$env:LOCALAPPDATA\Programs\tectonic\tectonic.exe" main.tex
```

This writes `main.pdf` next to `main.tex`; the PDF is git-ignored. Tectonic runs BibTeX and repeats passes automatically, and it caches the TeX packages it downloaded, so later builds work offline.

## Compile on Overleaf

1. Create a new blank project and upload `main.tex` and `references.bib`.
2. Create a `figures/` folder in the project and upload the three `screen_*.png` files from `report/figures/`, plus these files from `../results/`:
   - `fig_constricted_set_synthetic.png`
   - `e3_buyer_ratio_synthetic.png`
   - `e3_overlap_density_synthetic.png`
   - later, `e2_pilot_surplus.png`
3. Compile with pdfLaTeX. BibTeX runs automatically, and Overleaf already includes `acmart` and `ACM-Reference-Format.bst`.

`\graphicspath` looks in `../results/` first and then `figures/`, so the same file also compiles from a local checkout of the repo.

## Screenshots (Figure 1)

`python report/screenshots.py` (from the repo root) rebuilds `figures/screen_list.png`, `screen_value.png` and `screen_results.png`. It starts the app on a synthetic demo batch in a temporary database, so your real batch is never touched, and drives the installed Microsoft Edge through Playwright (`pip install playwright`; no browser download needed). The caption says the screens show a synthetic batch; retake them, or keep that wording, once real listings are in.

## Before submitting

- Search for `\todo{`. Each one marks content that waits on the pilot, on screenshots, or on a source you need to supply. The macro prints in red.
- Check every entry in `references.bib` against its source.
- Check the page count. The draft is roughly 3,600 words with four tables and three figures, so it will likely run past 5 pages. Easy cuts:
  - shrink Table 1 (related work) to three rows;
  - move Table 2 (design decisions) into prose;
  - report E4 in one sentence.
- After rerunning `python -m analysis.run_all`, re-upload the changed PNGs and update any numbers quoted in the text.

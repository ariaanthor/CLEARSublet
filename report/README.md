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
   - `e2_synthetic_surplus.png`
   - later, `e2_pilot_surplus.png`
3. Compile with pdfLaTeX. BibTeX runs automatically, and Overleaf already includes `acmart` and `ACM-Reference-Format.bst`.

`\graphicspath` looks in `../results/` first and then `figures/`, so the same file also compiles from a local checkout of the repo.

## Screenshots (Figure 1)

`python report/screenshots.py` (from the repo root) rebuilds `figures/screen_list.png`, `screen_value.png` and `screen_results.png`. It starts the app on a synthetic demo batch in a temporary database, so your real batch is never touched, and drives the installed Microsoft Edge through Playwright (`pip install playwright`; no browser download needed). The caption says the screens show a synthetic batch; retake them, or keep that wording, once real listings are in.

## Layout

The body ends on page 5 and the references start at the bottom of page 5; there is no spare room. Each full-width float is defined in the source one page before the text that discusses it, because a `figure*`/`table*` can only appear at the top of a later page:

| Float | Defined in | Lands on |
|---|---|---|
| Table 1, Figure 1 | Section 2, after its first paragraph | page 2 |
| Table 2 | end of Section 3.2 | page 3 |
| Figure 3 | end of Section 4.1 | page 4 |
| Table 3 | Section 4.3, before "Who gains" | page 5 |

Don't define a float straight after a `\section` heading: that pushes the heading to the next column and leaves a hole. After any edit, check that each float still lands next to its discussion and that the conclusion still ends on page 5.

`\nodot` (defined in `main.tex`) is used in `references.bib`: the ACM style prints ". " after every proceedings title, which gives "All?. In" for a title ending in a question mark.

## Before submitting

- Search for `\todo{`; none remain in the midterm version.
- After the feedback sessions, replace the "Changes so far" paragraph in Section 5 with what participants said and what changed, and add a row to Table 2 for each change.
- Check every entry in `references.bib` against its source. The 2025 years for Subleasier and SubleaseIV come from the proposal; neither page shows a date. Subleasier's competition page now redirects to the AI Studio home page, so that entry has no URL.
- If feedback pushes the body past page 5, the next cuts are:
  - shrink Table 1 to three rows;
  - shorten the E2 and "Who gains" paragraphs to their headline numbers;
  - drop the E1 ablation sentence (the coarse rule's 415/500).
- After rerunning `python -m analysis.run_all`, re-upload the changed PNGs and update any numbers quoted in the text.

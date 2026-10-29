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

- Search for `\todo{`; none remain in the midterm version. After the feedback sessions, replace the "Status" paragraph in Section 5 with what was learned and add the resulting rows to Table 2.
- Check every entry in `references.bib` against its source.
- Check the page count. The body ends on page 5 and the references fill page 6; page 5 has a little room left for the feedback paragraph. If feedback pushes the body past page 5, the next cuts are:
  - shrink Table 1 (related work) to three rows;
  - move Table 2 (design decisions) into prose;
  - report E4 in one sentence.
- Figure 4 uses `[!tb]` placement on purpose: LaTeX keeps figures in order, so it cannot float above Figure 3, and with `[t]` alone it lands after the references.
- After rerunning `python -m analysis.run_all`, re-upload the changed PNGs and update any numbers quoted in the text.

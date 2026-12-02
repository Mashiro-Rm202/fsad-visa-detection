# Report (CVPR template)

Draft of the term-project report. `main.pdf` is the compiled draft: 9 pages, of which the
main text ends on page 8 (the brief asks for 6–8 pages excluding references).

## Build

```bash
python report/make_assets.py
```

```bash
cd report && latexmk -pdf main.tex
```

Needs a TeX distribution with `latexmk` (TeX Live: `texlive-latex-extra`,
`texlive-fonts-recommended`, `texlive-science`, `texlive-bibtex-extra`) and the Python
packages of `requirements.txt`. No GPU, data or model weights are needed.

## Where the numbers come from

`make_assets.py` writes every table (`tab/*.tex`) and every data figure (`fig/*.pdf`,
`fig/difficult.png`) from the committed result archives:

| Source | Used for |
|---|---|
| `experiments/visa6_userplan_2026-11-04/` | main per-category table (`tab/main.tex`), all-metrics table (`tab/overall.tex`), controls, few-shot curves, difficult examples |
| `experiments/visa6_round2_2026-11-06/` | ablations, session-2 timing, calibration analysis |
| `experiments/visa6_round3_2026-11-13/` | coreset control and budget curve, held-out six categories, robustness |
| `experiments/visa6_template_sensitivity_2026-11-13/` | Part 1 design choices (`tab/sensitivity.tex`); run on a separate Windows CPU machine, see that archive's README |
| `report/data/bootstrap_672_vs_448.csv` | one extra paired bootstrap (672 px vs. 448 px), same script and seed |

Do not type numbers into the tables by hand: change the script and rebuild. Numbers quoted
in the running text were copied from these tables and from the archived bootstrap files;
re-check them if an archive changes.

## Files

- `main.tex`, `sec/*.tex`: text. `references.bib`: bibliography (see `docs/literature.md`).
- `cvpr.sty`, `ieeenat_fullname.bst`: unchanged from the official
  [CVPR author kit](https://github.com/cvpr-org/author-kit).
- `fig/pipeline.pdf` is drawn by `make_assets.py` (`fig_pipeline`); edit it there.

## Open items before submission

1. **Authors**: filled in on 2026-12-02 (Zhixuan XU, Zichun ZHOU, HKUST (Guangzhou)). The main
   text now ends exactly at the bottom of page 8; any addition needs an equal cut.
2. **References**: checked on 2026-12-02 against Crossref, PMLR, OpenReview and Semantic
   Scholar (three corrections; `docs/literature.md`, section 3).
3. **Repository link**: the abstract ends with the GitHub URL; the repository must be
   public when the report is submitted.
4. **Style option**: the draft uses `\usepackage[pagenumbers]{cvpr}` (author names shown).
   For an optional arXiv upload the brief asks for the camera-ready style, `\usepackage{cvpr}`.
5. **Proofreading** by both authors; the text is a first draft written from the result
   archives and has not been reviewed by the team.
6. Optional: a figure with Demo screenshots once the Demo video is recorded.

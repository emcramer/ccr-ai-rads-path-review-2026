# Applications of artificial intelligence in radiology and pathology for cancer: from task-specific models to digital twins

Code and data for the figures of the review by Pizurica M, Li Y, Cramer EM, Gevaert O, and Chang YH, submitted to *Clinical Cancer Research*.

## Contents

| Figure | Where | What it is |
|---|---|---|
| Figure 1 | `figures/figure1-combo/` | The full figure (`figure1-combo.svg`) and `build_pdf.py`, which renders it to PDF |
| | `figures/figure1-radiology/` | Code that builds the radiology row of Figure 1 |
| Figure 2 | `figures/multimodal_integration_figure_inkstyle_grid.svg` | The figure, drawn by hand as SVG (a horizontal layout is alongside) |
| Figure 3 | `figures/figure3/` | Per-paper data, the PubMed search, the grading criteria, and `figure3.py`, which draws all six panels |

Shared by the figures: `figures/icons/` (icons), `figures/ink_style_guide.md` (colors, fonts and layout rules), and `figures/trends-figure/` (the plotting style and fonts that the Figure 1 radiology row imports).

`figures/trends-figure/`, `figures/clinical-operations/` and `figures/trends-clinops-combo/` hold the pipelines that built Figure 3 in the original submission.

## Reproducing the figures

**Figure 3** (Python 3.13):

```bash
cd figures/figure3
python3.13 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python figure3.py
```

This writes `output/figure3.{pdf,png,svg}`, plus the table behind each panel in `output/tables/`.

**Figure 1, radiology row:**

```bash
cd figures/figure1-radiology
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt -e ../trends-figure
.venv/bin/python build.py --output figures/
```

**Figure 1, full figure as PDF:** `python3 figures/figure1-combo/build_pdf.py` (needs the Cairo library).

**Figure 2** is the SVG file itself; open it in any browser or vector editor.

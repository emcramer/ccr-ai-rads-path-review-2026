# Figure 3

Reproduces manuscript Figure 3 from the per-paper data in `data/`. Requires Python 3.13.

```bash
python3.13 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python figure3.py
```

The figure is written to `output/figure3.{pdf,png,svg}`, and the table behind each panel to `output/tables/`. Each row of `data/` is one paper (PMID) or one FDA device. `criteria/` holds the PubMed search and the criteria the papers were graded against.

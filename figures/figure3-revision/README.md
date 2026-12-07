# Figure 3 (revision)

Manuscript Figure 3: published research and FDA authorization of AI in cancer radiology
and pathology. This folder holds the PubMed search behind the literature panels, the
per-paper labels behind panels A and B, the tables every panel is drawn from, and the code
that draws the figure.

| Panel | Shows                                                         | Drawn from                                       |
| ----- | ------------------------------------------------------------- | ------------------------------------------------ |
| A     | Data modalities used together in primary research, by theme   | `data/processed/figure/combination_counts.csv` |
| B     | Digital twin papers against the National Academies definition | `data/processed/figure/dt_elements.csv`        |
| C     | Papers per year by theme, all article types                   | `data/processed/figure/theme_year_counts.csv`  |
| D     | Article types by theme                                        | `data/processed/figure/article_types.csv`      |
| E     | Cumulative FDA authorizations                                 | `../clinical-operations/data/processed/`       |
| F     | Authorization pathway by device function                      | `config/device_function_rows.csv`              |

## Setup

The drawing code reuses the three sibling projects, so all four are installed into one
environment. Python 3.12 or later.

```bash
cd figures/figure3-revision
python3 -m venv ~/.venvs/ccr-figure3
~/.venvs/ccr-figure3/bin/pip install -r requirements.txt -e . \
    -e ../trends-figure -e ../clinical-operations -e ../trends-clinops-combo
```

The installs must be editable (`-e`): the style module loads the IBM Plex fonts vendored
in `../trends-figure/assets/fonts` and stops with an error if it cannot find them.

## 1. Redraw the figure

```bash
~/.venvs/ccr-figure3/bin/python -m fig3v2.build
```

This reads only tracked files and writes `figures/figure3_v2.{pdf,png,svg}`.

## 2. Rebuild the panel A and B tables from the per-paper labels

```bash
~/.venvs/ccr-figure3/bin/python -m fig3v2.build --prepare
git diff --stat data/processed/figure      # expect no change
```

| File                                         | Rows         | What it holds                                                                                                                                                                                                                                 |
| -------------------------------------------- | ------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `data/grading/graded.csv`                  | 2,214 papers | Labels for the foundation-model, multimodal-integration and clinical-evidence samples: `G1_primary_research`, `G2_cancer`, `modalities_used`, one true/false column per theme, the criteria each paper failed, and a one-line rationale |
| `data/grading/dt_candidates_full_list.csv` | 452 papers   | Every digital-twin candidate: whether it calls itself a twin, whether it uses radiology or pathology data, each of the four elements (`B1` to `B4`), and the final decision                                                               |

Both are keyed by PMID. The rules the labels apply are in [docs/criteria.md](docs/criteria.md) (v1.4), with a machine-readable copy in `config/criteria.yaml`. For the three large themes, 600 candidate papers per theme were sampled at random (seed 20261203) from 2,734, 1,829 and 1,429 candidates; digital twins are a census. Labels were assigned from titles and abstracts, and from full-text methods and results for digital twins where available. Abstracts and full text are not redistributed here but may be fetched from PubMed by PMID.

## 3. Rerun the PubMed search

The search is the union of four queries ("arms"), de-duplicated by PMID. [config/search.yaml](config/search.yaml) defines them from shared blocks, and `data/raw/2026-11-24/configs/` holds each arm's full query string exactly as it was sent, ready to paste into PubMed. [docs/search-strategy.md](docs/search-strategy.md) explains why each arm exists.

| Arm                 | Records on 2026-11-24 |
| ------------------- | --------------------- |
| `core`            | 45,463                |
| `theme_no_cancer` | 4,730                 |
| `twin`            | 400                   |
| `patient_model`   | 360                   |
| Union               | 50,815                |

Publication dates 2015-01-01 to 2026-09-01. PubMed adds and re-indexes records
continuously. It may be possible that a rerun returns slightly different counts.

```bash
# NCBI asks automated clients for a contact address: put your own in config/search.yaml
# (retrieval.email), and set NCBI_API_KEY for the higher rate limit.
PY=~/.venvs/ccr-figure3/bin/python
D=data/raw/$(date +%F)
$PY -m fig3v2.search configs --out $D/configs          # one config per arm
for arm in core theme_no_cancer twin patient_model; do
  $PY -m trends.fetch --config $D/configs/$arm.yaml --out $D/$arm --no-parse
  $PY -m trends.parse --raw-dir $D/$arm --out data/interim/$arm
done
$PY -m fig3v2.search merge                             # union; checks the 17 recall anchors
```

Panels C and D count papers by term matching (`config/themes.yaml`,
`config/modalities.yaml`) on the records from the `core` and `twin` arms
(`panel_d_eligible = 1` in the merged table), using `trends.classify` from
`../trends-figure`:

```bash
$PY -m trends.classify --records data/interim/records_panel_d.parquet \
    --config-dir config --output data/processed/panel_d
$PY -m fig3v2.build --prepare
```

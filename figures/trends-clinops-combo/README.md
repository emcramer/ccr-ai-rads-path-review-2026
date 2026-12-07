# combined-figure

One four-panel figure built from the two sibling projects, so they cost **one** manuscript
float instead of two. The manuscript is capped at five figures and tables combined
(`CCR_reviews/Editor_instructions.md` §4); this returns a slot.

| Panel | Source project | Called there |
|---|---|---|
| **A** | `../clinical-operations` | Panel A — cumulative oncology AI authorizations |
| **B** | `../clinical-operations` | Panel B — authorization pathway |
| **C** | `../trends-figure` | Panel A — modality combinations by theme |
| **D** | `../trends-figure` | Panel B — theme volume over time |

**Two panels changed letter — the trends pair, not the clinops pair.** Clinical operations
reads first now and keeps its own native letters (A, B); trends reads second and does not
(its own Panel A, Panel B become this figure's C, D). Both source projects still build their
own two-panel figures and their docs still say "Panel A" and "Panel B". The map above is
printed at the top of every summary sheet for that reason. See `docs/DECISIONS.md`, "The
columns swap, clinops reads first", for why the columns are ordered this way.

## What this project contains

No drawing code and no data. Every mark comes from a panel function in `trends.plotting` or
`clinops.plotting`, and every number comes from those projects' own `data/processed/`
directories, read through their own validators. This project contributes exactly two things:
the geometry that says where the four panels go, and the letters that renumber them.

That is deliberate — see `docs/DECISIONS.md`. A merged figure that reimplemented either
panel would be a third thing to keep in step with two pipelines, and the first divergence
would be silent. As built, a change to either sibling reaches this figure on the next build,
because there is nothing in between. Neither sibling was modified.

## Setup and build

Both siblings must be installed **editable**, or at least with `assets/fonts` still above
the installed `style.py`: importing `trends.plotting.style` registers the vendored IBM Plex
faces at import time and raises `FontsUnavailable` rather than letting matplotlib silently
substitute DejaVu Sans.

The virtual environment belongs **outside** the repository: the whole tree is OneDrive-synced
and a venv inside it pushes tens of thousands of files into cloud sync. Reproducibility rests
on the pinned `requirements.txt`, not on the environment's location.

```bash
cd figures/combined-figure
python3 -m venv ~/.venvs/ccr-combined
~/.venvs/ccr-combined/bin/pip install -r requirements.txt -e . -e ../trends-figure -e ../clinical-operations
~/.venvs/ccr-combined/bin/python -m combined.plot --output figures/
~/.venvs/ccr-combined/bin/python -m pytest -q
```

By default it reads `../trends-figure/data/processed` and
`../clinical-operations/data/processed`, resolved **relative to this package rather than to
the working directory**, so the build gives the same figure from any cwd. Override with
`--trends-input` and `--clinops-input`. `--tag` suffixes the stem, so a build from stand-in
fixtures cannot be mistaken for one from the real tables.

### Outputs

- `figures/combined_figure.pdf` — vector, the version that goes to the journal
- `figures/combined_figure.png` — 300 dpi, for drafts and slides
- `figures/combined_figure.svg` — text as text, for the journal's illustrator
- `figures/combined_figure_summary.txt` — the number sheet the legend is refilled from

The summary is the two projects' own summary sheets concatenated verbatim under a header,
so every number still traces to the pipeline that computed it. **Refill the legend from that
file, never by reading the picture.**

## Why the canvas is 15.23 × 10.72 in

Stacked at native geometry the four panels need over 16 in of panel height against about
9.5 in on a printed page, and none of the three tall panels can move sideways: each needs
6.8–7.0 in of width, and those widths are tested floors in their own projects. Fitting a
page would mean reversing two decisions argued at length in the sibling DECISIONS logs.

AACR redraws every figure from the author's sketch and the five-float limit counts **items,
not area**, so the canvas is wide and nothing is cut. Full reasoning, and the two rejected
alternatives, in `docs/DECISIONS.md`.

The canvas's **height** is not this project's own choice: it is pinned to equal
`trends.plot.FIGURE_SIZE`'s height exactly, because Panel C and Panel D are trends's own
rects at native size with no vertical rescaling. See `docs/DECISIONS.md`, "Canvas height is
pinned to trends."

**One consequence for the proof:** at over 15 in this wants a full landscape page.
`\includegraphics[width=\textwidth]` on a portrait page sets the type below legibility. The
LaTeX float in `docs/figure-legend.md` uses `figure*` and `[p]` for that reason.

## Two guards on every build

Both raise rather than warn, because a figure that is wrong in a way nobody notices is the
failure mode all three of these projects keep designing against.

- **`LabelOverflow` on a label off the canvas** — reuses `clinops.plot.measure_margin`.
  Currently 0.054 in of clearance, which is the panel letters at the top edge, pinned to a
  shared line that now reuses trends's own native top-letter position (`docs/DECISIONS.md`,
  "Canvas height is pinned to trends"). That clearance moves whenever the shared type size
  or trends's own canvas height does.
- **`LabelOverflow` on a label across the column gutter** — `combined.plot.measure_gutter`,
  new here. Clinops Panel A labels its nine devices in data coordinates, in a gutter that
  grows sideways into Panel C as device names get longer; that collision is near no paper
  edge, so the first guard cannot see it and neither source suite can either. Currently
  0.352 in.

## Before calling a revision done

Run the `../AGENTS.md` checklist against the PNG — greyscale, CVD simulation, no new hues,
no overlaps or clipping, serif panel letters actually serif. The test suite covers the
composition (four panels, four letters, no overlaps, no gutter crossings, the 4.85 in
invariant, the panel-letter map); it does not cover what the panels draw, because their own
suites do that exhaustively.

## Resolved: a known issue in a source project

`../clinical-operations/docs/figure-legend.md` and its README used to be **stale against
their own data** — 145/9 devices, a 16-fold gap, a 3/3/3 split, a 30 March 2026 snapshot,
against tables that already said 193/8, 24-fold, 2/3/3, and 27 March 2026. Fixed on the
source project's own account as of 2026-09-29; both now read 193/8, 24-fold, 13-fold, and
2/3/3. See `docs/DECISIONS.md`, "Resolved (was Open)". `docs/figure-legend.md` here still
refills every number from the current summary rather than either source legend, which was
always the rule regardless of this specific staleness.

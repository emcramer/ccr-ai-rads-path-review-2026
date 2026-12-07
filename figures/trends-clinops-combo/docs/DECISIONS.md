# Decisions — combined figure

What has been settled and why. Per `../../AGENTS.md`, a deliberate deviation from the style
guide is allowed but must be commented in place, dated, attributed, and logged here. Never
"correct" a documented deviation back to spec without reading the comment first.

---

## 2026-09-09 — This project composes, it does not redraw

The manuscript is capped at five figures and tables combined
(`CCR_reviews/Editor_instructions.md` §4), and the trends figure and the clinical-operations
figure were spending two of them. Merging them into one float returns a slot.

The merge is done by **calling the two projects' existing panel functions into one figure**,
not by reimplementing them. Both projects already expose the right seam: every
`panel_*.draw()` takes an externally-supplied `Figure` plus a rect in figure fractions,
creates its own axes inside it, and never touches `plt`, `figsize`, or `savefig`. So this
project holds no drawing code and no data. It contributes the geometry and the panel
letters, and nothing else.

**Rejected: copy the panel code into a third project and tune it there.** It would have made
a third thing to keep in step with two pipelines, and the first divergence would have been
silent — a published number that no longer matched the table it came from. As built, a
change to either sibling reaches this figure on the next build, because there is nothing in
between.

Neither sibling was modified. Both still build their own two-panel figures under their own
filenames and their own test suites still pass.

## 2026-09-09 — A wide canvas rather than a printed page

Stacked at native geometry the four panels need 4.92 + 4.18 + 4.05 + 1.45 = 14.6 in of panel
height, against about 9.5 in on a printed page. None of the three tall panels can move
sideways to recover it, because each needs 6.8–7.0 in of width and those widths are floors:

- Trends Panel A's thirteen columns per block sit at 0.102 in against
  `trends.plotting.panel_a.MIN_COLUMN_WIDTH_IN` of 0.085, and its fifteen-row pitch of
  13.2 pt is pinned by `test_the_matrix_row_pitch_stays_legible`. Its own DECISIONS log
  records that a *fifth* theme block was refused for breaching that same floor.
- Clinops Panel A places its nine device labels in **data** coordinates while their text has
  a fixed physical width, so its 4.85 in plot width is an invariant its own suite tests in
  two places.

So a page-fit merge would mean reversing two decisions argued at length in the sibling
DECISIONS logs: trends Panel B's direct end-of-line labels, and the clinops device gutter
whose entire point is that with n = 8 the devices are namable and naming them is the
argument.

**Adopted: 14.6 × 10.0 in, nothing cut.** AACR redraws every figure from the author's
sketch (`Editor_instructions.md` §4) and the five-float limit counts **items, not area**, so
canvas size costs nothing here. Author's decision.

The consequence to watch: at 14.6 in the figure wants a full landscape page in the proof.
`\includegraphics[width=\textwidth]` on a portrait page sets the type below legibility. That
is a proof concern rather than a print one, but a referee reads the proof. Noted in
`figure-legend.md`.

**Rejected: move trends Panel A to Supplementary and page-fit the rest.** It would also have
freed the float, and more cheaply, but it takes the modality-combination panel out of the
main text, which is the most novel of the four.

## 2026-09-09 — The right column grows into its slack; letters B and D stagger

First geometry placed both source figures at their exact native rects — clinops translated
by (7.80, 2.05) — which put letter C on letter A's line at 9.95 in and, for free, letter D
on letter B's line at 4.81 against 4.79 in. `clinops.plot.LANDSCAPE` argues for exactly that
alignment: a reader scans for the letters first.

Rendered, it was wrong. Clinops is an 8 in figure in a 10 in column, and at native heights
the surplus lands as a 2.4 in block of white below Panel D — the whole bottom-right corner
of the figure empty, which reads as an unfinished figure rather than as a margin.

**Adopted: grow the right column into its own slack.** Panel C 4.05 → 5.20 in tall, Panel D
1.45 → 1.90 in and moved down. **Only heights change.** Panel C's *width* is the invariant,
for the data-coordinate reason above; its height is free, and more of it spreads those eight
device labels further apart than the source figure manages. Panel D's two bars simply get
thicker. Canvas narrowed 15.0 → 14.6 in, set from the furthest label (Panel C's "Detection
and assessment (radiology)" at 14.38 in) plus about 0.2 in.

**The cost, accepted deliberately:** letter D no longer sits on letter B's line. The
alignment argument is kept where it counts — A and C are both at 9.95 in, the line a reader
enters the figure on. Below that the two columns hold different numbers of panels at
different heights, so B at 4.79 in and D at 3.66 in are staggered. Both were rendered and
compared: the staggered pair reads as two columns, the aligned pair read as an unfinished
corner. Author's decision. `tests/test_plot.py::test_the_top_two_letters_share_a_line` pins
the half that is load-bearing.

## 2026-09-09 — Panel D keeps the horizontal-bar form

`clinops.plot.LANDSCAPE` turns that panel upright, because it puts it in a 3.30 × 3.55 in
slot where horizontal bars would waste the height and crush radiology's two thin segments.
Here the slot is wide and short, as in the portrait, so the portrait's own orientation is
right. `vertical=False`, which is the default.

## 2026-09-09 — A gutter guard, because the paper-edge guard cannot see this failure

`clinops.plot.measure_margin` measures every label against the paper edge. On a two-column
canvas the likelier failure is a left-column label running into the right column, which is
not near any paper edge: trends Panel B labels its lines directly, in a gutter whose width
depends on how long the series names happen to be, and a longer name grows that gutter
sideways into Panel C, where it renders on top of it and nothing complains.

So `combined.plot.measure_gutter` measures every label that *starts* left of the column
boundary against that boundary, and the build raises `LabelOverflow` on a crossing exactly
as it does on an overflow. Currently 0.355 in of clearance. Neither source suite can see
this failure, which is why it is tested here.

## 2026-09-09 — The staleness guard is re-implemented, not reused

`trends.plot` refuses to draw from labels the current configuration would not produce, but
through a private helper that resolves its configuration as `Path("config")` — relative to
the working directory, which is the trends project only when the build runs from inside it.
From here it would silently find nothing.

`combined.plot._refuse_if_stale` calls the public
`trends.classify.check_freshness(directory, config_dir)` with an absolute path instead. That
keeps the guard and drops the assumption, without reaching into the sibling's private
function and without quietly going without. The clinical-operations project has no
equivalent ledger, so nothing is checked on that side.

## 2026-09-09 — The summary sheet is the two sheets, concatenated

`figures/combined_figure_summary.txt` calls `trends.plot.summary_text` and
`clinops.plot.summary_text` unchanged and prints both under a header. **Nothing is
recomputed here**, because a number recomputed in a third place is a number that can
disagree with the table it came from.

The header adds two things the siblings cannot write on their own:

1. **The panel-letter map.** Two panels changed letter, and the source projects' docs still
   use the old ones.
2. **The three-populations warning.** A is primary research, B is all article types, C and D
   are devices. Each source figure already warned about the two denominators inside it;
   putting papers and devices under one figure number makes that warning load-bearing,
   because a single figure number is an invitation to cross-quote.

## 2026-09-15 — The columns swap, clinops reads first

Author's request: the clinical-operations panels should read first (A, B) and the trends
panels second (C, D) — the reverse of the original assignment, where trends was the left
column (A, B) and clinops the right (C, D).

**Adopted: swap which column each project occupies; touch nothing else.** Every rect kept
its own width, height, and offset within its own block — the only thing that moved is which
project carries the horizontal translation. Before, clinops carried it
(`_CLINOPS_DX = 7.80`, clinops translated right, trends untranslated). Now trends carries it
(`_TRENDS_DX = 6.88`, trends translated right, clinops untranslated). The new offset is the
old one's mirror image: clinops's own furthest label reaches about 6.58 in from its own left
edge, so the trends block starts 0.30 in past that, at 6.88 — the same 0.30 in gutter the
original geometry held on the same edge, in the same direction. The canvas did not need to
widen: trends's own furthest reach (about 7.50 in past its own left reference) lands at
6.88 + 7.50 = 14.38 in, the same distance from the canvas edge (0.2 in) that clinops's reach
used to leave. Rebuilt against the real tables: 0.050 in of margin to the paper edge (was
0.050 in) and 0.301 in of gutter (was 0.355 in) — both comfortably inside the guards in
`combined.plot.build`.

**A side effect, not chosen deliberately: two panels changed which letter they carry
relative to the source projects, and it is no longer the two that changed before.** Clinops's
own Panel A and Panel B now match this figure's A and B exactly — no translation needed in
the legend or the summary sheet for that pair anymore. Trends's own Panel A and Panel B are
now this figure's C and D, where before they were this figure's A and B. `PANEL_SOURCES`,
the summary sheet, `docs/figure-legend.md`, and the project `README.md` were all updated to
match; nothing downstream referenced the old letters yet (no `.tex` file cites
`fig:landscape` as of this date), so there was no manuscript cross-reference to chase down
this time. The next person to wire this figure into `main.tex` should still read
`docs/figure-legend.md`'s cross-reference note before assuming which panels go with which
manuscript section.

**Left untouched:** the vertical arrangement (which panel sits on top within its own
column, and the B/D staggered-letter decision from 2026-09-09) is orthogonal to which column
is on which side, so it was not revisited. `panel_c_title_x`/`panel_d_title_x` are fractions
of each block's own width and needed no change either.

## 2026-09-29 — Rebuilt against the trends refresh from `dev`

Merged `origin/dev` (`9216dd3`, "update trends"): a new PubMed pull (29 September 2026,
43,434 papers retained), Panel A's undetermined-modality papers dropped and its Other row
removed, and Panel B's band-to-plot bracket arrow with the green band. All of these were
decided in `../trends-figure/docs/DECISIONS.md` and nothing about them was decided here.
The combined figure picks them up through its imports without any code change. Panels C and D
redrew, and the guards did not move: 0.050 in to the paper edge, 0.301 in of gutter. The
legend and its number table were refilled from the new summary sheet.

**Inherited, not re-decided:** the green band breaks the "colour is semantic" rule, since
green means Clinical text / EHR. The trends log records why the author accepted that. Panel
C's modality-colour key stays off (`modality_key=False` by default), so the combined figure
does not yet show the names for those hues on the same page. Turning it on is a separate
decision, because it costs Panel C a 0.20 in strip.

## 2026-09-29 — Type bumped 5%, decided and logged in `../trends-figure`

Author's request: "increase the font size a little bit across the board" for this figure.
Every `FS_*` constant this figure draws with — the panel letters included — comes from
`trends.plotting.style`, imported by every one of the four panel-drawing functions this
project calls; nothing here defines its own size. So the edit, and the reasoning for why 5%
and not more, live in `../trends-figure/docs/DECISIONS.md`, "A uniform 5% type bump". Not
duplicated here. `../clinical-operations/docs/DECISIONS.md` carries the same
one-line pointer, for the same reason.

**What moved here that did not move in either sibling: the margin to the paper edge.**
0.050 in before, 0.028 in after — comfortably positive and every test still passes
(`test_no_label_runs_off_the_canvas` requires only `margin_in > 0`), but a real drop, and
this figure's own guard reacts to it while neither sibling's does. The reason is specific to
this canvas: the top pair of panel letters is pinned to a shared line at 9.95 in, 0.05 in
below the 10.0 in top edge (`WIDE.letters`, and the "right column grows into its slack"
decision above, which chose that pin so A and C -- now A and C by letter, not by which
project draws them -- share the line a reader enters the figure on). A taller letter glyph
eats directly into that fixed 0.05 in, where in each sibling's own build the letters sit with
more headroom to spare. The gutter guard did not move (0.301 in, unchanged) because it
measures horizontal reach, not the vertical space the letters spend.

**Not treated as a reason to re-open the pin.** 0.028 in is about 0.7 mm at 300 dpi, still a
real margin and still checked on every build; moving the pin is exactly the kind of geometry
change "a little bit" of type was not asking for, and the DECISIONS entry above already
argued at length for why A and C share that line. If a later type increase pushes this to
zero, that argument is the one to revisit, not this one. Rebuilt against the real tables:
0.028 in to the paper edge, 0.301 in of gutter.

## 2026-09-29 — The 9 pt floor supersedes the 5% bump; the pin is reopened

The entry above predicted this: "if a later type increase pushes this to zero, that argument
is the one to revisit." Same day, the author pushed further: "I still think the text needs to
be bigger... the smallest the text should be 9 pts." Decided and logged in
`../trends-figure/docs/DECISIONS.md`, "A uniform 5% type bump" (superseded) and "The 9 pt
floor" -- this entry covers only what changed in *this* project's own geometry as a
consequence, which is more than the font-size entries alone.

**What the 5% bump could get away with, the 9 pt floor could not: geometry that moves.**
`FS_TICK` and `FS_AXIS_LABEL` going from 7.9 to 9 pt broke trends's own row-pitch and
row-label-gutter floors outright, not narrowly, so trends's own canvas grew -- 7.5 x 10.0 to
7.83 x 10.72 in -- to carry it. Because Panel C and Panel D are trends's own rects embedded at
native size, this canvas's own height is not independent of that choice: it must equal
trends's exactly, or the same fraction values resolve to the wrong number of inches here and
Panel C's row pitch silently stops being the value trends's own suite measured. See
`combined.plot`'s "Canvas height is pinned to trends" comment, and
`tests/test_plot.py::test_the_canvas_height_matches_trends_exactly`, added for exactly this,
since nothing caught it before.

**The pin from the previous entry is gone, not adjusted.** "A and C share a line at 9.95 in"
was this project's own independently-chosen number, picked when the two source canvases
happened to both be 10.0 in tall. Now that this canvas's height is *derived* from trends's
rather than chosen, inventing a fresh pinned value would only recreate the coincidence that
just broke. Instead both top letters reuse trends's own native top-letter fraction (0.995,
landing at 10.666 in on the new 10.72 in canvas) directly -- one fewer number for this project
to own, and one that trends's own 442-test suite already keeps honest.

**A second, unrelated collision, found only by drawing the real tables.** Widening trends's
canvas for Panel A did not by itself fix everything: trends Panel B's lower plot draws a
"-10" y-axis tick (axis padding below zero) that, at 9 pt, landed 0.018 in from this combined
canvas's bottom edge -- comfortably inside trends's own fixture-based test suite, which never
exercises a y-range reaching that tick, but present in the real current tables this figure
actually draws from. Fixed in `../trends-figure` by moving Panel B's bottom up 0.10 in (and
growing trends's own canvas to match, preserving Panel A's top margin and the A/B gap
unchanged); see that project's DECISIONS log, "Panel B's bottom margin." Recorded here because
it is exactly the class of failure this project's own module docstring warns about: "what no
other suite can see" on a canvas nobody else draws.

**Column width re-measured, not re-derived by formula.** `_TRENDS_DX` moved from 6.88 to
7.40 in. This is not the previous number scaled by the same factor as the type: clinops's own
reach at the new, bigger `FS_SERIES_LABEL` was measured directly against the real device
labels (about 7.05 in, up from 6.58), and the combined canvas width is that plus trends's own
now-larger canvas width, not a formula applied to the old numbers. Guessing a scale factor
here first cost a wasted iteration -- an initial guess of `_TRENDS_DX = 8.20` passed every
test but left 1.15 in of unused gutter, more than three times the project's usual ~0.3-0.35 in
target; measuring the real reach and recomputing from it landed on 7.40.

Rebuilt against the real tables: 0.054 in to the paper edge (was 0.028 in -- healthier than
before the 5% bump, not just recovered), 0.352 in of gutter (was 0.301 in).

## Resolved (was Open) — the clinical-operations legend was stale against its own data

Not this project's to fix, but it would have bitten whoever wrote the merged legend from it.
`../clinical-operations/docs/figure-legend.md` used to say 145 radiology and 9 pathology
devices, a 16-fold gap, a 3/3/3 pathology split, and a 30 March 2026 snapshot. The current
tables said **193 and 8**, **24-fold**, **2/3/3**, and 27 March 2026, and the two radiology
categories had been renamed to "Detection and assessment" and "Treatment planning". Its own
README quoted the old numbers too.

`docs/figure-legend.md` here was refilled from the current summary and flagged the
discrepancy at the top.

**2026-09-29 — checked again, no longer true.** `../clinical-operations/docs/figure-legend.md`
and its README now both read 193/8, 24-fold, 13-fold, and 2/3/3, matching the current tables
exactly -- the source project's own fix, done on its own account as this entry asked for,
sometime between when it was written and this date. The "read this before quoting anything"
warning in `docs/figure-legend.md` here and the parallel note in `README.md` are stale in the
other direction now (they still warn about a discrepancy that is gone) and were corrected in
the same pass that found this.

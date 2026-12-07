"""Draw the two sibling figures onto one four-panel canvas.

The module reads the processed tables of ``../trends-figure`` and
``../clinical-operations`` through those projects' own loaders, calls their four
panel functions into four rectangles of one figure, and writes a PDF, a PNG, an
SVG and a summary sheet. It classifies nothing, filters nothing, aggregates
nothing, and re-implements no panel. The only thing it decides is where the four
panels go and what letters they carry.

Command line::

    PYTHONPATH=src python -m combined.plot --output figures/

Alongside the figure it writes a summary text file holding the numbers the figure
legend needs, so nobody has to read them off the picture. That file is the two
siblings' own summary sheets, concatenated under a panel-letter map, because a
number quoted in the merged legend must still trace to the pipeline that
computed it.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402  (backend must be set first)
from matplotlib.figure import Figure  # noqa: E402

from clinops import plot as clinops_plot  # noqa: E402
from clinops.plotting import io as clinops_io  # noqa: E402
from clinops.plotting import panel_a as clinops_a  # noqa: E402
from clinops.plotting import panel_b as clinops_b  # noqa: E402
from trends import classify as trends_classify  # noqa: E402
from trends import plot as trends_plot  # noqa: E402
from trends.plotting import io as trends_io  # noqa: E402
from trends.plotting import panel_a as trends_a  # noqa: E402
from trends.plotting import panel_b as trends_b  # noqa: E402
from trends.plotting import style  # noqa: E402

#: Base name of the output files, before the optional tag.
OUTPUT_STEM = "combined_figure"

#: This file is ``<project>/src/combined/plot.py``; the sibling projects sit
#: beside ``<project>``. Resolved from the module rather than from the working
#: directory, so the build gives the same figure from any cwd -- the trap the
#: trends staleness guard falls into with its ``Path("config")``.
PROJECT_ROOT: Path = Path(__file__).resolve().parents[2]
FIGURES_ROOT: Path = PROJECT_ROOT.parent

TRENDS_ROOT: Path = FIGURES_ROOT / "trends-figure"
CLINOPS_ROOT: Path = FIGURES_ROOT / "clinical-operations"

DEFAULT_TRENDS_INPUT: Path = TRENDS_ROOT / "data" / "processed"
DEFAULT_CLINOPS_INPUT: Path = CLINOPS_ROOT / "data" / "processed"
DEFAULT_TRENDS_CONFIG: Path = TRENDS_ROOT / "config"

#: Which project each panel letter came from, and what it was called there. The
#: summary sheet prints this, because the two source projects still build their
#: own two-panel figures and their docs still say "Panel A" and "Panel B" -- so
#: without a map, four of the eight panel references in this repository point at
#: the wrong picture.
PANEL_SOURCES: tuple[tuple[str, str, str], ...] = (
    ("A", "clinical-operations", "Panel A — cumulative oncology AI authorizations"),
    ("B", "clinical-operations", "Panel B — authorization pathway"),
    ("C", "trends-figure", "Panel A — modality combinations by theme"),
    ("D", "trends-figure", "Panel B — theme volume over time"),
)


@dataclass(frozen=True)
class Layout:
    """One arrangement of the four panels on a canvas.

    Every geometry field is a figure fraction, because that is what matplotlib
    takes, but each is written below as the inches it stands for. Read the
    inches; the fractions are arithmetic.

    ``name`` and ``figure_size`` are not decoration: :func:`clinops.plot.summary_text`
    reads exactly those two attributes off its ``layout`` argument, so this class
    stands in for ``clinops.plot.Layout`` there and the clinops number sheet needs
    no fork to report the canvas it was actually drawn on.

    Attributes:
        name: Human name, used in the summary sheet.
        suffix: Appended to :data:`OUTPUT_STEM`.
        figure_size: Canvas, in inches.
        panel_a_rect: Trends Panel A (the UpSet matrix), figure fractions.
            Named for its source panel, not for the letter it prints under --
            see :data:`PANEL_SOURCES` for that. Currently drawn under letter C.
        panel_b_rect: Trends Panel B (the two stacked line plots). Currently
            drawn under letter D.
        panel_c_rect: Clinical-operations Panel A (the cumulative log plot).
            Currently drawn under letter A.
        panel_d_rect: Clinical-operations Panel B (the pathway bars).
            Currently drawn under letter B.
        panel_c_title_x: Clinical-operations Panel A's title offset, in axes
            fractions -- named to match ``panel_c_rect``, not the letter.
        panel_d_title_x: Clinical-operations Panel B's title offset, in axes
            fractions -- named to match ``panel_d_rect``, not the letter.
        letters: ``(letter, x, y)`` in figure fractions, one per panel. This
            is the one place the printed letter is actually decided.
        panel_d_vertical: Draw the clinical-operations pathway panel as
            columns rather than rows.
        note: Why this canvas is the size it is.
    """

    name: str
    suffix: str
    figure_size: tuple[float, float]
    panel_a_rect: tuple[float, float, float, float]
    panel_b_rect: tuple[float, float, float, float]
    panel_c_rect: tuple[float, float, float, float]
    panel_d_rect: tuple[float, float, float, float]
    panel_c_title_x: float
    panel_d_title_x: float
    letters: tuple[tuple[str, float, float], ...]
    note: str
    panel_d_vertical: bool = False


def _rect(
    left_in: float,
    bottom_in: float,
    width_in: float,
    height_in: float,
    canvas: tuple[float, float],
) -> tuple[float, float, float, float]:
    """Convert a rect in inches to figure fractions.

    Lifted from ``clinops.plot``. The geometry is reasoned about in inches --
    gutters hold labels of a known physical width -- and matplotlib wants
    fractions. Doing the division here rather than by hand keeps the two from
    drifting apart when a canvas changes.
    """
    width, height = canvas
    return (left_in / width, bottom_in / height, width_in / width, height_in / height)


# -- Wide: the two source figures side by side, at their native widths ---------
#
#   canvas    15.23 x 10.72 in
#   Panel A   left 0.62 in, bottom 4.200 in, 4.850 x 5.200 in   (clinops, native width)
#   Panel B   left 0.95 in, bottom 1.400 in, 5.200 x 1.900 in   (clinops, native width)
#   Panel C   left 9.08 in, bottom 5.068 in, 5.895 x 5.540 in   (trends, native)
#   Panel D   left 8.12 in, bottom 0.514 in, 5.295 x 4.184 in   (trends, native)
#
# EVERY WIDTH AND EVERY LEFT EDGE IS ITS SOURCE FIGURE'S OWN, in inches,
# translated. The left column is ``clinops.plot.PORTRAIT``'s geometry at offset
# (0, 0), with only the two heights changed -- see "The left column's heights"
# below. The right column is ``trends.plot``'s own canvas translated by
# ``_TRENDS_DX`` horizontally, rect for rect, at whatever height and width
# ``trends.plot.FIGURE_SIZE`` currently is -- this canvas's own height is
# pinned to match it exactly, because no panel here is rescaled vertically. So
# no panel draws narrower or shorter than the figure it came from, and neither
# sibling had to be touched to make this figure work.
#
# The columns swapped sides on 2026-09-15: clinical operations now reads first
# (A, B) and trends reads second (C, D); see ``docs/DECISIONS.md``, "The
# columns swap, clinops reads first". Nothing about either panel's own rect
# shape changed in that swap -- same width, same height, same offset within
# its own block, only which project carries the horizontal translation.
#
# Why the canvas is wide rather than a page. Stacked at native geometry the four
# panels need roughly 5.5 + 4.2 + 5.2 + 1.9 = 16.8 in of panel height against
# about 9.5 in on a printed page, and none of the three tall panels can move
# sideways to recover it: each needs 6.8-7.0 in of width, and those widths are
# floors rather than preferences. Trends Panel A's columns sit against
# ``trends.plotting.panel_a.MIN_COLUMN_WIDTH_IN``, and its row pitch is pinned
# by its own test suite. Clinops Panel A places its nine device labels in DATA
# coordinates while their text has a fixed physical width, so its 4.85 in plot
# width is an invariant that project tests in two places.
#
# Fitting a page would therefore mean reversing two decisions argued at length in
# the sibling DECISIONS logs -- trends Panel B's direct end-of-line labels, and
# the clinops device gutter whose whole point is that nine devices are namable.
# Author's decision, 2026-09-09: do not. AACR redraws every figure from the
# author's sketch (``CCR_reviews/Editor_instructions.md`` section 4) and the
# five-float limit counts items, not area, so a wide canvas costs nothing here
# and no content is cut. See ``docs/DECISIONS.md``.
#
# The 7.40 in column offset, 2026-09-29. Clinops Panel A's own furthest label
# reaches about 7.05 in from the left column's own offset of zero -- measured
# on the real tables, not estimated -- so the trends block starts at 7.40 for a
# 0.35 in inter-column gutter, which :func:`measure_gutter` measures on every
# build. The canvas width is then set from the right: trends's own canvas
# (7.83 in wide, see ``trends.plot.FIGURE_SIZE``) already carries its own right
# margin, so the combined canvas is simply ``_TRENDS_DX + 7.83`` = 15.23. A
# longer device or series label needs the canvas widened, not the type shrunk.
#
# The left column's heights. Clinops is an 8 in figure in a taller column, and
# at its native heights that surplus lands as empty white below Panel B -- the
# whole bottom-left corner of the figure empty. So the two left panels grow
# into it instead: Panel A from 4.05 to 5.20 in and Panel B from 1.45 to
# 1.90 in, with Panel B moved down to close the gap. Only heights change.
# Panel A's WIDTH is the invariant its own project tests, because its device
# labels are placed in data coordinates against fixed-width text; its height is
# free, and giving it more of it spreads those nine labels further apart than the
# source figure manages. Panel B's two bars simply get thicker.
#
# The cost, and it is a real one: letter B does not sit on letter D's line.
# ``clinops.plot.LANDSCAPE`` aligns its two letters and says why -- a reader
# scans for the letters first. That argument is kept where it counts, at the
# top: A and C share a line, both reusing trends's own validated top-letter
# position (``trends.plot``'s letter "A" at fraction 0.995 of its own canvas
# height) rather than a value invented here, because this canvas's height is
# now pinned to match trends's exactly -- see "Canvas height is pinned to
# trends" below. Below that the two columns hold different numbers of panels
# at different heights, so D reuses trends's own letter "B" position and B
# (clinops) sits at its own established offset below Panel D; the two are
# staggered exactly as before, carried over unchanged because none of this
# round's changes gave a reason to revisit the vertical arrangement.
#
# Panel B keeps the horizontal-bar form. ``clinops.plot.LANDSCAPE`` turns that
# panel upright because it puts it in a 3.30 x 3.55 in slot where rows would
# waste the height and crush radiology's thin segments. Here the slot is wide and
# short, as in the portrait, so the portrait's own orientation is right.
#
# Canvas height is pinned to trends, 2026-09-29. Before this date the two
# projects' canvases happened to both be 10.0 in tall, which let the top
# letters share an independently-chosen line (9.95 in) without either side's
# geometry actually depending on the other's. That coincidence ended when
# trends grew to 10.72 in tall for its own 9 pt floor (see
# ``trends.plot.FIGURE_SIZE``): this canvas must now equal that height exactly,
# because Panel C and Panel D are trends's own rects at native size with no
# vertical rescaling, and a mismatched canvas height would silently stretch or
# clip them. So this project no longer picks its own height; it reads trends's.
# A future trends height change reaches this figure the same way a data
# refresh does -- through the import, on the next build -- and
# ``tests/test_plot.py`` checks the two stay equal.
#
# Change history:
#   2026-09-09  first geometry, at 15.0 x 10.0 in, right column at native heights.
#   2026-09-09  right column grown into its slack; canvas 15.0 -> 14.6 in.
#               Panel C 4.05 -> 5.20 in tall, Panel D 1.45 -> 1.90 in and moved
#               down. Letters B and D no longer share a line.
#   2026-09-15  columns swapped: clinical operations moved to the left column
#               and became A, B; trends moved to the right column and became
#               C, D. Every rect kept its own width, height, and internal
#               offset -- only the horizontal translation moved, from clinops
#               (7.80 in) to trends (6.88 in). Canvas size, all four panel
#               dimensions, and the letters' y-coordinates are unchanged.
#   2026-09-29  every FS_* constant raised to a 9 pt floor (author's request),
#               decided in ../trends-figure/docs/DECISIONS.md. Trends's own
#               canvas grew to 7.83 x 10.72 in for it (Panel A taller for the
#               row-pitch floor, Panel B's bottom moved for tick clearance);
#               this canvas's height now equals trends's exactly, its width
#               grew to 15.23 in (_TRENDS_DX 6.88 -> 7.40 in, clinops's own
#               reach at the bigger type measured at 7.05 in), and the shared
#               top letter line moved from an independently-chosen 9.95 in to
#               trends's own native letter position, 10.666 in, for the reason
#               given in "Canvas height is pinned to trends" above. Rebuilt
#               against the real tables: 0.054 in to the paper edge, 0.352 in
#               of gutter.
_WIDE_CANVAS = (15.23, 10.72)
_TRENDS_DX = 7.40
_PANEL_C_BOTTOM, _PANEL_C_HEIGHT = 4.20, 5.20
_PANEL_D_BOTTOM, _PANEL_D_HEIGHT = 1.40, 1.90
WIDE = Layout(
    name="wide",
    suffix="",
    figure_size=_WIDE_CANVAS,
    panel_a_rect=_rect(1.780 + _TRENDS_DX, 5.068, 5.795, 5.540, _WIDE_CANVAS),
    panel_b_rect=_rect(0.720 + _TRENDS_DX, 0.514, 5.295, 4.184, _WIDE_CANVAS),
    panel_c_rect=_rect(0.62, _PANEL_C_BOTTOM, 4.85, _PANEL_C_HEIGHT, _WIDE_CANVAS),
    panel_d_rect=_rect(0.95, _PANEL_D_BOTTOM, 5.20, _PANEL_D_HEIGHT, _WIDE_CANVAS),
    # The portrait's own title offsets, unchanged. They put each title 0.36 in
    # right of its own block's left edge, and because these depend only on each
    # block's own width, which did not change, "0.36 in past the block edge"
    # still resolves to 0.36 in past the panel letter here regardless of which
    # column the block sits in.
    panel_c_title_x=-(0.62 - 0.36) / 4.85,
    panel_d_title_x=-(0.95 - 0.36) / 5.20,
    # Letters sit 0.36 in above their own panel's top edge, which is where the
    # source figures put them, except the top pair: those reuse trends's own
    # native top-letter position (10.666 in, fraction 0.995 of its own canvas
    # height) so they share the line a reader enters the figure on -- see
    # "Canvas height is pinned to trends" above for why that fraction now
    # carries over exactly rather than needing its own pinned value.
    letters=(
        ("A", 0.084 / 15.23, 10.6664 / 10.72),
        ("B", 0.084 / 15.23, (_PANEL_D_BOTTOM + _PANEL_D_HEIGHT + 0.36) / 10.72),
        ("C", (0.090 + _TRENDS_DX) / 15.23, 10.6664 / 10.72),
        ("D", (0.090 + _TRENDS_DX) / 15.23, 5.13488 / 10.72),
    ),
    note=(
        "The two source figures side by side, every panel at its native width. "
        "Wide rather than page-fit so that nothing is cut; AACR redraws from the "
        "sketch and the float limit counts items, not area."
    ),
)

#: Every layout built on a run.
LAYOUTS: tuple[Layout, ...] = (WIDE,)

#: Layouts by name, for the command line.
LAYOUTS_BY_NAME: dict[str, Layout] = {layout.name: layout for layout in LAYOUTS}


class StaleInputs(RuntimeError):
    """Raised when the trends tables were built from configs that have since changed."""


class LabelOverflow(RuntimeError):
    """A label was drawn outside the canvas.

    Raised rather than warned, for the reason ``clinops.plot.LabelOverflow``
    gives: a label that runs off the paper still renders, printing half of
    itself, which is a figure that is wrong in a way nobody notices.
    """


@dataclass(frozen=True)
class BuildResult:
    """What one figure build produced.

    Attributes:
        pdf: Path of the vector output.
        png: Path of the raster output.
        svg: Path of the editable vector output.
        summary: Path of the text summary of legend numbers.
        trends_data: The validated trends tables, as its own loader returned them.
        clinops_data: The validated clinical-operations tables, likewise.
        tails: The modality-combinations panel's (letter C) per-theme account
            of what its cap hid.
        series: What the theme-volume panel (letter D) drew.
        cumulative: What the cumulative-authorizations panel (letter A) drew.
        pathway: What the authorization-pathway panel (letter B) drew.
        margin_in: Least clearance between any label and the paper edge, in
            inches, measured on the rendered canvas.
        gutter_in: Least clearance between any left-column label and the right
            column's left edge, in inches.
        top_n: The cap that was applied to the modality-combinations panel
            (letter C).
        scale: The bar scale drawn in the modality-combinations panel
            (letter C).
        layout: The geometry that was used.
    """

    pdf: Path
    png: Path
    svg: Path
    summary: Path
    trends_data: trends_io.FigureData
    clinops_data: clinops_io.FigureData
    tails: list[trends_a.TailSummary]
    series: trends_b.PanelB
    cumulative: clinops_a.PanelA
    pathway: clinops_b.PanelB
    margin_in: float
    gutter_in: float
    top_n: int
    scale: str
    layout: Layout = WIDE


def _refuse_if_stale(input_dir: str | Path, config_dir: str | Path, stale_ok: bool) -> None:
    """Refuse to draw from labels the current trends configuration would not produce.

    ``trends.plot`` runs this check too, but through a private helper that
    resolves its configuration as ``Path("config")`` -- relative to the working
    directory, which is the trends project only when the build is run from
    inside it. Calling :func:`trends.classify.check_freshness` here with an
    absolute path keeps the guard and drops the assumption, rather than reaching
    into the sibling's private function or quietly going without.

    A directory with no run manifest is skipped, exactly as the sibling skips it:
    the synthetic tables have none, and a missing manifest is the classifier's
    own ``--check`` to report.

    The clinical-operations project has no equivalent ledger, so nothing is
    checked on that side.
    """
    directory = Path(input_dir)
    if not (directory / "run_manifest.json").exists():
        return
    freshness = trends_classify.check_freshness(directory, Path(config_dir))
    if not freshness.problems or stale_ok:
        return
    problems = "\n  - ".join(freshness.problems)
    raise StaleInputs(
        f"{directory} was built from a configuration that has since changed:\n"
        f"  - {problems}\n"
        "Re-run trends.classify before drawing, or pass stale_ok=True "
        "(--stale-ok) if you know the drawing is a deliberate look at old labels."
    )


def measure_gutter(figure: Figure, boundary_in: float) -> tuple[float, list[tuple[str, float]]]:
    """Measure the left column's labels against the right column's left edge.

    ``clinops.plot.measure_margin`` measures every label against the paper edge,
    which catches a label that runs off the page but says nothing about one that
    runs into the panel beside it. On a two-column canvas that is the more likely
    failure: clinops Panel A places its nine device labels in data coordinates,
    and how far they reach depends on how long the device names happen to be, so
    a longer name grows that reach toward Panel C rather than toward the paper
    edge.

    Args:
        figure: A figure that has already been drawn once, so the renderer knows
            where its text landed.
        boundary_in: The right column's left edge, in inches from the left of the
            canvas.

    Returns:
        The least clearance between any left-of-boundary label and the boundary,
        in inches -- negative if something crossed it -- and the labels that
        crossed, worst first.
    """
    from matplotlib.text import Text

    renderer = figure.canvas.get_renderer()
    dpi = figure.dpi
    clearance = boundary_in
    crossings: list[tuple[str, float]] = []
    for text in figure.findobj(Text):
        if not text.get_visible() or not text.get_text().strip():
            continue
        box = text.get_window_extent(renderer)
        # A label belongs to the left column if it STARTS left of the boundary.
        # Right-column labels legitimately live past it, and the panel letters C
        # and D sit exactly on it.
        if box.x0 / dpi >= boundary_in:
            continue
        gap = boundary_in - box.x1 / dpi
        clearance = min(clearance, gap)
        if gap < 0:
            crossings.append((text.get_text().replace("\n", " / "), gap))
    crossings.sort(key=lambda item: item[1])
    return clearance, crossings


def build_figure(
    trends_data: trends_io.FigureData,
    clinops_data: clinops_io.FigureData,
    layout: Layout = WIDE,
    top_n: int = trends_a.DEFAULT_TOP_N,
    scale: str = trends_a.DEFAULT_BAR_SCALE,
) -> tuple[
    Figure,
    list[trends_a.TailSummary],
    trends_b.PanelB,
    clinops_a.PanelA,
    clinops_b.PanelB,
]:
    """Draw all four panels onto a new figure.

    Args:
        trends_data: Validated trends tables.
        clinops_data: Validated clinical-operations tables.
        layout: Where the panels go.
        top_n: Combinations drawn per theme in the modality-combinations panel
            (letter C).
        scale: Bar scale for the modality-combinations panel (letter C),
            ``"count"`` or ``"share"``.

    Returns:
        The figure and the four panel records, in the order they are drawn:
        trends's two panels (this figure's C, D) then clinops's two (this
        figure's A, B).
    """
    figure = plt.figure(figsize=layout.figure_size)
    tails = trends_a.draw(
        figure, trends_data.combinations, layout.panel_a_rect, top_n=top_n, scale=scale
    )
    series = trends_b.draw(figure, trends_data.theme_years, layout.panel_b_rect)
    cumulative = clinops_a.draw(
        figure,
        clinops_data.cumulative,
        clinops_data.authorizations,
        layout.panel_c_rect,
        partial_year=clinops_plot.partial_year(clinops_data),
        title_x=layout.panel_c_title_x,
    )
    pathway = clinops_b.draw(
        figure,
        clinops_data.pathways,
        layout.panel_d_rect,
        title_x=layout.panel_d_title_x,
        vertical=layout.panel_d_vertical,
        authorizations=clinops_data.authorizations,
    )

    # Panel letters: bold serif in ink, and the largest type on the page, per
    # section 2 of ``../ink_style_guide.md``. They are the only element of the
    # figure that has to be findable before anything is read -- which is more
    # true here than on either source figure, because there are now four of them
    # and two of them changed letter.
    for letter, x, y in layout.letters:
        figure.text(
            x,
            y,
            letter,
            fontsize=style.FS_PANEL_LETTER,
            fontfamily="serif",
            fontweight="bold",
            color=style.INK,
            va="top",
            ha="left",
        )
    return figure, tails, series, cumulative, pathway


def summary_text(
    result_parts: tuple[
        trends_io.FigureData,
        clinops_io.FigureData,
        list[trends_a.TailSummary],
        trends_b.PanelB,
        clinops_a.PanelA,
        clinops_b.PanelB,
    ],
    tag: str | None,
    margin_in: float,
    gutter_in: float,
    top_n: int,
    scale: str,
    layout: Layout = WIDE,
) -> str:
    """Compose the numbers the merged figure legend needs, as plain text.

    The body is the two source projects' own summary sheets, called unchanged and
    concatenated. Nothing is recomputed here, because a number recomputed in a
    third place is a number that can disagree with the table it came from.
    """
    trends_data, clinops_data, tails, series, cumulative, pathway = result_parts

    lines = [
        "Combined figure — numbers for the legend",
        f"tag              : {tag or '(none)'}",
        f"layout           : {layout.name}, "
        f"{layout.figure_size[0]:g} x {layout.figure_size[1]:g} in",
        "",
        "PANEL LETTERS. Two of these panels changed letter when the figures were",
        "merged; the other two kept their source letter. The source projects still",
        "build their own two-panel figures and their docs still say Panel A and",
        "Panel B, so read this map before quoting anything out of them:",
        "",
        f"  {'here':<6}{'source project':<24}{'called there'}",
    ]
    for letter, project, source_name in PANEL_SOURCES:
        lines.append(f"  {letter:<6}{project:<24}{source_name}")
    lines += [
        "",
        f"  A, B drawn from : {clinops_data.source}",
        f"  C, D drawn from : {trends_data.source}",
        "",
        "THE FOUR PANELS CARRY THREE DIFFERENT POPULATIONS, and no number from one",
        "may be quoted against another:",
        "",
        "  A, B  FDA authorizations — devices, not papers, and a floor, not an estimate",
        "  C     primary research only, papers",
        "  D     all article types including reviews and perspectives, papers",
        "",
        "Each source project already warned about the two denominators inside it.",
        "Merging makes that warning load-bearing: C and D differ in population, and",
        "A and B are not papers at all.",
        "",
        f"Least clearance between any label and the paper edge : {margin_in:.3f} in",
        f"Least clearance between a left-column label and the",
        f"right column's left edge                             : {gutter_in:.3f} in",
        "",
        "=" * 74,
        "PANELS A AND B — from ../clinical-operations, verbatim from",
        "clinops.plot.summary_text. Its own panel letters are unchanged here:",
        "its 'Panel A' is this figure's A; its 'Panel B' is this figure's B.",
        "=" * 74,
        "",
        clinops_plot.summary_text(clinops_data, cumulative, pathway, tag, margin_in, layout),
        "=" * 74,
        "PANELS C AND D — from ../trends-figure, verbatim from trends.plot.summary_text.",
        "Its 'Panel A' is this figure's C; its 'Panel B' is this figure's D.",
        "=" * 74,
        "",
        trends_plot.summary_text(trends_data, tails, top_n, tag, scale, series),
    ]
    return "\n".join(lines)


def build(
    output_dir: str | Path,
    trends_input: str | Path = DEFAULT_TRENDS_INPUT,
    clinops_input: str | Path = DEFAULT_CLINOPS_INPUT,
    trends_config: str | Path = DEFAULT_TRENDS_CONFIG,
    tag: str | None = None,
    layout: Layout = WIDE,
    top_n: int = trends_a.DEFAULT_TOP_N,
    scale: str = trends_a.DEFAULT_BAR_SCALE,
    stale_ok: bool = False,
) -> BuildResult:
    """Read both projects' tables, draw the figure, and write PDF, PNG, SVG, and summary.

    Args:
        output_dir: Directory the outputs are written to; created if absent.
        trends_input: Directory holding the trends project's processed CSVs.
        clinops_input: Directory holding the clinical-operations CSVs.
        trends_config: The trends configuration directory, for the freshness check.
        tag: Optional suffix, so a draft built from stand-in fixtures cannot be
            mistaken for one built from the real tables.
        layout: Where the panels go.
        top_n: Combinations drawn per theme in the modality-combinations panel
            (letter C).
        scale: Bar scale for the modality-combinations panel (letter C),
            ``"count"`` or ``"share"``.
        stale_ok: Draw even if the trends tables predate a configuration change.

    Returns:
        A :class:`BuildResult` naming what was written.

    Raises:
        trends_io.SchemaError: If a trends input table is missing or malformed.
        clinops_io.SchemaError: If a clinical-operations table is missing,
            malformed, or disagrees with another.
        StaleInputs: If the trends tables predate a configuration change.
        LabelOverflow: If any label was drawn off the canvas or across the
            column gutter.
        ValueError: If ``top_n`` is not positive.
    """
    if top_n < 1:
        raise ValueError(f"top_n must be at least 1, got {top_n}")
    _refuse_if_stale(trends_input, trends_config, stale_ok)
    trends_data = trends_io.load_figure_data(trends_input)
    clinops_data = clinops_io.load_figure_data(clinops_input)

    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    stem = f"{OUTPUT_STEM}{layout.suffix}"
    if tag:
        stem = f"{stem}_{tag}"

    # The right column is now trends (panel_a_rect/panel_b_rect, this figure's
    # C/D). Trends's own Panel B sits further left within its own block
    # (0.72 in) than trends's own Panel A (1.44 in), so it is that 0.72 in
    # offset which must be subtracted back out to recover the column boundary
    # -- the same relationship the pre-swap geometry expressed with clinops's
    # panel_c_rect and its 0.62 in offset.
    boundary_in = layout.panel_b_rect[0] * layout.figure_size[0] - 0.72

    with plt.rc_context(style.rc_params()):
        figure, tails, series, cumulative, pathway = build_figure(
            trends_data, clinops_data, layout, top_n=top_n, scale=scale
        )
        figure.canvas.draw()
        margin_in, overflows = clinops_plot.measure_margin(figure)
        gutter_in, crossings = measure_gutter(figure, boundary_in)
        if overflows or crossings:
            plt.close(figure)
            problems = []
            if overflows:
                worst = "; ".join(f"{text!r} by {-amount:.3f} in" for text, amount in overflows[:5])
                problems.append(f"{len(overflows)} label(s) drawn off the canvas: {worst}")
            if crossings:
                worst = "; ".join(f"{text!r} by {-amount:.3f} in" for text, amount in crossings[:5])
                problems.append(
                    f"{len(crossings)} left-column label(s) crossed the column gutter "
                    f"at {boundary_in:.2f} in: {worst}"
                )
            raise LabelOverflow(
                f"{layout.name}: "
                + "; and ".join(problems)
                + ". Widen the canvas or the column gutter; do not shrink the type "
                "below the ladder in trends.plotting.style."
            )
        pdf = destination / f"{stem}.pdf"
        png = destination / f"{stem}.png"
        svg = destination / f"{stem}.svg"
        figure.savefig(pdf)
        figure.savefig(png, dpi=300)
        # SVG for the journal's illustrators: text stays text, so every label
        # can be restyled without redrawing the figure.
        figure.savefig(svg)
        plt.close(figure)

    summary = destination / f"{stem}_summary.txt"
    text = summary_text(
        (trends_data, clinops_data, tails, series, cumulative, pathway),
        tag,
        margin_in,
        gutter_in,
        top_n,
        scale,
        layout,
    )
    summary.write_text(text, encoding="utf-8")
    return BuildResult(
        pdf=pdf,
        png=png,
        svg=svg,
        summary=summary,
        trends_data=trends_data,
        clinops_data=clinops_data,
        tails=tails,
        series=series,
        cumulative=cumulative,
        pathway=pathway,
        margin_in=margin_in,
        gutter_in=gutter_in,
        top_n=top_n,
        scale=scale,
        layout=layout,
    )


def main(argv: list[str] | None = None) -> int:
    """Command line entry point."""
    parser = argparse.ArgumentParser(
        prog="python -m combined.plot",
        description=(
            "Draw the trends figure and the clinical-operations figure onto one "
            "four-panel canvas, so they cost one manuscript float instead of two."
        ),
    )
    parser.add_argument(
        "--output", default="figures/", help="directory for the PDF, PNG and SVG"
    )
    parser.add_argument(
        "--trends-input",
        default=str(DEFAULT_TRENDS_INPUT),
        help="directory holding the trends project's processed CSVs",
    )
    parser.add_argument(
        "--clinops-input",
        default=str(DEFAULT_CLINOPS_INPUT),
        help="directory holding the clinical-operations processed CSVs",
    )
    parser.add_argument(
        "--trends-config",
        default=str(DEFAULT_TRENDS_CONFIG),
        help="the trends configuration directory, for the staleness check",
    )
    parser.add_argument(
        "--tag", default=None, help="suffix for the output file names, e.g. 'fixture'"
    )
    parser.add_argument(
        "--layout",
        default=WIDE.name,
        choices=tuple(LAYOUTS_BY_NAME),
        help="which arrangement to build",
    )
    parser.add_argument(
        "--stale-ok",
        action="store_true",
        help="draw even if the trends tables were built from configs that have since changed",
    )
    parser.add_argument(
        "--top-n",
        type=int,
        default=trends_a.DEFAULT_TOP_N,
        help=(
            "modality combinations drawn per theme in the modality-combinations "
            f"panel, this figure's letter C (default {trends_a.DEFAULT_TOP_N})"
        ),
    )
    parser.add_argument(
        "--panel-a-scale",
        choices=trends_a.BAR_SCALES,
        default=trends_a.DEFAULT_BAR_SCALE,
        help=(
            "bar scale for the modality-combinations panel, this figure's "
            f"letter C, passed straight through to the trends panel "
            f"(default {trends_a.DEFAULT_BAR_SCALE})"
        ),
    )
    args = parser.parse_args(argv)

    result = build(
        args.output,
        trends_input=args.trends_input,
        clinops_input=args.clinops_input,
        trends_config=args.trends_config,
        tag=args.tag,
        layout=LAYOUTS_BY_NAME[args.layout],
        top_n=args.top_n,
        scale=args.panel_a_scale,
        stale_ok=args.stale_ok,
    )
    print(f"[{result.layout.name}] {result.layout.note}")
    for path in (result.pdf, result.png, result.svg, result.summary):
        print(f"  wrote {path}")
    print(f"  least clearance to the paper edge   : {result.margin_in:.3f} in")
    print(f"  least clearance across the gutter   : {result.gutter_in:.3f} in")
    print()
    print(
        summary_text(
            (
                result.trends_data,
                result.clinops_data,
                result.tails,
                result.series,
                result.cumulative,
                result.pathway,
            ),
            args.tag,
            result.margin_in,
            result.gutter_in,
            result.top_n,
            result.scale,
            result.layout,
        )
    )
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())

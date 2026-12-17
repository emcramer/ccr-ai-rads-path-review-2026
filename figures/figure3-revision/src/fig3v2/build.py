"""Assemble Figure 3 (revision): the four panels of the combined figure plus two new ones.

Panels follow the order in which the manuscript cites them, laid out as in the
manuscript (A across the top, then B | C | D, then E | F):

A  modality combinations in primary research   (graded labels, criteria v1.4)
B  digital twins against the National Academies definition
C  papers per year by theme                     (term matching on the revised corpus)
D  article-type mix per theme                   (PubMed publication types)
E  cumulative FDA authorizations                (clinical-operations, unchanged)
F  authorization pathway by device function     (config/device_function_rows.csv)

Every panel is drawn from a table in data/processed/figure/ (E from the
clinical-operations project), so the figure rebuilds from a clone:

    python -m fig3v2.build

``--prepare`` first rebuilds those tables. The A and B tables come from the per-paper
labels tracked in data/grading/. The C and D tables come from per-record intermediates
that are too large to track (see README); they are rebuilt only when those files exist,
and otherwise the tracked tables are left as they are.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.text import Text
from matplotlib.ticker import MaxNLocator

import combined.plot as cp
import clinops.plot as clinops_plot
import clinops.plotting as clinops_style
from clinops.plotting import io as clinops_io
from clinops.plotting import panel_a as clinops_a
from trends.plotting import panel_a as trends_a
from trends.plotting import panel_b as trends_b
from trends.plotting import io as trends_io
from trends.plotting import style

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/processed/figure"
FIG = ROOT / "figures"
PANEL_C = {"foundation_models": "foundation_models", "multimodal_integration": "multimodal_integration",
           "clinical_fda": "clinical_evidence"}
ELEMENTS = [("B1", "Patient-specific"), ("B2", "Updated with later data"),
            ("B3", "Predictive"), ("B4", "Informs a decision")]
TYPES = ["Primary research", "Review", "Editorial, comment, letter", "Other"]
TYPE_COLORS = ["#3D4147", "#9A9A9A", "#E3E3E3", "#FFFFFF"]   # ink and grey only: article type is not a modality


def _modset(s: str) -> str:
    keys = {("other" if k not in style.MODALITY_ORDER else k) for k in str(s).split("+") if k and k != "nan"}
    return "+".join(sorted(keys))


def _dt_table() -> pd.DataFrame:
    return pd.read_csv(ROOT / "data/grading/dt_candidates_full_list.csv", dtype={"pmid": str})


def combination_counts() -> pd.DataFrame:
    g = pd.read_csv(ROOT / "data/grading/graded.csv", dtype={"pmid": str})
    ok = (g.G1_primary_research.astype(str) == "True") & (g.G2_cancer.astype(str) == "True")
    blocks = {}
    for theme, col in PANEL_C.items():
        sel = g[ok & (g[col].astype(str) == "True") & g.sampled_for.str.split("+").apply(lambda a: theme in a)]
        blocks[theme] = sel.modalities_used.map(_modset)
    dt = _dt_table()
    # Only papers that call their own model a digital twin are counted (criteria D-12).
    blocks["digital_twins"] = dt[dt.final_include & (dt.calls_itself_twin == "yes")].modalities.map(_modset)
    rows = []
    for theme in style.PANEL_A_THEMES:
        vc = blocks[theme][blocks[theme] != ""].value_counts()
        b = pd.DataFrame({"theme": theme, "modality_set": vc.index, "n_papers": vc.values})
        b["n_modalities"] = b.modality_set.str.count(r"\+") + 1
        b = b.sort_values(["n_papers", "n_modalities", "modality_set"], ascending=[False, True, True])
        b["rank_in_theme"] = range(1, len(b) + 1)
        rows.append(b)
    return pd.concat(rows)[["theme", "modality_set", "n_modalities", "n_papers", "rank_in_theme"]]


def article_types() -> pd.DataFrame:
    lab = pd.read_csv(ROOT / "data/processed/panel_d/paper_labels.csv", comment="#", dtype={"pmid": str})
    rec = pd.read_parquet(ROOT / "data/interim/records_panel_d.parquet", columns=["pmid", "publication_types"])
    rec["pmid"] = rec.pmid.astype(str)
    m = lab.merge(rec, on="pmid")
    pt = m.publication_types.map(lambda v: " | ".join(map(str, v)) if not isinstance(v, str) else v)

    def kind(primary: int, types: str) -> str:
        if primary == 1:
            return TYPES[0]
        if re.search(r"Review|Meta-Analysis", types):
            return TYPES[1]
        if re.search(r"Editorial|Comment|Letter|News", types):
            return TYPES[2]
        return TYPES[3]

    m["kind"] = [kind(p, t) for p, t in zip(m.is_primary_research, pt)]
    rows = []
    for theme in style.THEME_ORDER:
        sub = m[m[f"theme_{theme}"] == 1]
        for k in TYPES:
            rows.append({"theme": theme, "article_type": k, "n_papers": int((sub.kind == k).sum())})
    return pd.DataFrame(rows)


def dt_funnel() -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    d = _dt_table()
    d = d[d.final_verdict != "duplicate"]
    pc = d[(d.cancer.astype(str) == "True") & (d.primary_research.astype(str) == "True")]
    named = pc[pc.calls_itself_twin == "yes"]
    img = named[named.rad_path_data.astype(str) == "True"]
    funnel = pd.DataFrame({
        "step": ["Candidate papers retrieved", "Primary research on cancer",
                 "Call their own work a digital twin", "…and use radiology or pathology data",
                 "Meet all four elements"],
        "n_papers": [len(d), len(pc), len(named), len(img), int(img.final_include.sum())]})

    def met(row) -> set:
        if row.final_verdict != "not included":
            return set(re.findall(r"B[1-4]", str(row.final_elements).split(";")[0]))
        return {k for k, c in zip(["B1", "B2", "B3", "B4"], ["B1_patient_specific", "B2_updated",
                                                             "B3_predictive", "B4_informs_decision"])
                if getattr(row, c) == "yes"}

    sets = [met(r) for r in img.itertuples()]
    elements = pd.DataFrame({"element": [k for k, _ in ELEMENTS], "label": [v for _, v in ELEMENTS],
                             "n_papers": [sum(k in s for s in sets) for k, _ in ELEMENTS], "of": len(img)})
    extra = {"meet_all_any_name": int(d.final_include.sum()),
             "meet_all_not_named": int((d.final_include & (d.calls_itself_twin != "yes")).sum()),
             "simulated_only": int((d.final_include & (d.data_basis == "simulated")).sum())}
    return funnel, elements, extra


def prepare() -> None:
    """Rebuild the tables in data/processed/figure/ from whatever inputs are present."""
    OUT.mkdir(parents=True, exist_ok=True)
    combination_counts().to_csv(OUT / "combination_counts.csv", index=False)          # A
    funnel, elements, extra = dt_funnel()                                              # B
    funnel.to_csv(OUT / "dt_funnel.csv", index=False)
    elements.to_csv(OUT / "dt_elements.csv", index=False)
    (OUT / "dt_extra.json").write_text(json.dumps(extra, indent=1))
    panel_d = ROOT / "data/processed/panel_d"
    interim = ROOT / "data/interim/records_panel_d.parquet"
    if (panel_d / "paper_labels.csv").exists() and interim.exists():                   # C, D
        shutil.copy(panel_d / "theme_year_counts.csv", OUT / "theme_year_counts.csv")
        article_types().to_csv(OUT / "article_types.csv", index=False)
    else:
        print("prepare: per-record intermediates not found; keeping the tracked "
              "theme_year_counts.csv and article_types.csv")


# ---------------------------------------------------------------- drawing
# The manuscript's print layout:  A across the top / B | C | D / E | F.
#
# Geometry is in points (1/72 in) from the bottom-left corner of a 612 x 502 pt canvas
# (8.5 in wide), measured from the Figure 3 in the revised manuscript, which was laid out
# by a co-author and is kept at reference/figure3_print.pdf. Each panel keeps its box
# whatever the data; what follows the data is drawn inside it, and _check_layout fails
# the build if a label ends up off the canvas or on top of another one.

CANVAS_PT = (612.0, 502.054)
CANVAS = (CANVAS_PT[0] / 72.0, CANVAS_PT[1] / 72.0)

# Type sizes in points on the 8.5 in canvas. At the manuscript's 6.5 in text width they
# print at 0.76 of this, so 6 pt labels come out near 4.6 pt: below the 5 pt floor in
# figures/AGENTS.md, and kept to match the manuscript figure (see DECISIONS.md).
FS_LETTER, FS_TITLE, FS_LABEL, FS_SMALL = 10.0, 8.0, 7.0, 6.0
#: The sibling panels (A, C, E) read their sizes from ``style``; these stand in for the
#: sibling figure's own while this one is drawn.
PRINT_TYPE = {"FS_PANEL_LETTER": FS_LETTER, "FS_THEME_TITLE": FS_LABEL, "FS_AXIS_LABEL": FS_LABEL,
              "FS_SERIES_LABEL": FS_LABEL, "FS_TICK": FS_SMALL, "FS_BAR_VALUE": FS_SMALL,
              "FS_NOTE": FS_SMALL}

#: Baseline of each panel letter. Its title starts TITLE_DX to the right, with the top of
#: its first line TITLE_RISE above the letter's baseline.
LETTERS = {"A": (7.5, 486.7), "B": (7.5, 319.0), "C": (141.1, 319.0), "D": (408.6, 319.0),
           "E": (7.5, 152.3), "F": (238.3, 152.3)}
TITLE_DX, TITLE_RISE = 18.75, 4.4
PANEL_TITLES = {
    "A": "Data modalities combined in primary AI research, by theme",
    "B": "Breakdown of primary\nresearch papers proposing\nDTs across NASEM criteria",
    "C": "Papers per year by AI research theme, all article types",
    "D": "Article types within each AI research theme",
    "E": "Cumulative FDA authorizations of cancer-directed\nAI devices",
    "F": "Authorization pathway by device function",
}

# Axes boxes: (left, bottom, width, height).
BOX_A = (101.1, 347.7, 487.6, 113.8)          # matrix over bars; row labels sit to its left
A_MATRIX_PT, A_GAP_PT = 81.4, 3.6             # of BOX_A's height; the bars take the rest
BOX_B = (7.5, 243.4, 122.4, 49.0)
BOX_C = ((165.5, 245.5, 98.3, 53.3), (294.1, 245.5, 98.3, 53.3))
C_KEY_X, C_THEME_KEY, C_FIELD_KEY = 143.9, 215.6, 184.9   # baselines of the two key headings
BOX_D = (408.6, 187.0, 162.0, 108.6)
D_KEY_TOP = 310.3
BOX_E = (45.0, 61.9, 103.0, 61.2)
BOX_F_RADIOLOGY = (248.3, 32.7, 184.3, 110.8)
BOX_F_PATHOLOGY = (461.5, 45.0, 143.0, 98.6)
F_KEY_RIGHT, F_KEY_TOP = 604.5, 155.6

INSET = 4.9   # from a bar's end to text written inside it

FUNCTION_ROWS = [  # (key prefix in config/device_function_rows.csv, field, label)
    ("R1", "radiology", "Detection and diagnosis aids"),
    ("R2", "radiology", "Triage and prioritization"),
    ("R3", "radiology", "Lesion quantification and response assessment"),
    ("R4", "radiology", "Procedure guidance and planning"),
    ("R5", "radiology", "Radiotherapy contouring and planning"),
    ("R6", "radiology", "Other"),
    ("P1", "pathology", "Slide image analysis aids"),
    ("P2", "pathology", "Cytology screening systems"),
    ("P3", "pathology", "Sequencing assays"),
]

#: Display names for the pathology devices listed in panel F. FDA's own device strings
#: are too long for the list.
PATHOLOGY_DEVICE_NAMES = {
    "DEN200080": "Paige Prostate",
    "K241232": "Galen Second Read",
    "DEN240068": "ArteraAI Prostate",
    "P950009": "AUTOPAP 300 QC",
    "P940029": "PAPNET Testing System",
    "DEN210035": "Genius Digital Diagnostics",
    "P210011": "Tempus xT CDx",
    "K250003": "GENESEEQPRIME",
}

FIELD_KEY = [("radiology", "Radiology"), ("pathology", "Pathology"), ("both", "Cross-specialty"),
             ("all", "All fields")]


class LayoutError(RuntimeError):
    """The data no longer fits the print layout; the message names what collided."""


def _r(box):
    left, bottom, width, height = box
    return (left / CANVAS_PT[0], bottom / CANVAS_PT[1], width / CANVAS_PT[0], height / CANVAS_PT[1])


def _fig_xy(x: float, y: float) -> tuple[float, float]:
    return x / CANVAS_PT[0], y / CANVAS_PT[1]


def _clean(ax) -> None:
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xticks([])
    ax.set_yticks([])


def _note(ax, text: str, xy, offset=(0.0, 0.0), **kw):
    """Text at a data point, moved by ``offset`` points, set on its baseline."""
    kw.setdefault("va", "baseline")
    kw.setdefault("color", style.INK)
    return ax.annotate(text, xy=xy, xytext=offset, textcoords="offset points", annotation_clip=False, **kw)


def _width_pt(fig, text: str, **font) -> float:
    probe = fig.text(0, 0, text, **font)
    width = probe.get_window_extent(fig.canvas.get_renderer()).width * 72.0 / fig.dpi
    probe.remove()
    return width


def _one_line(label: str) -> str:
    return " ".join(label.split())


def _share_axis(ax, xlabel: str) -> None:
    """The 0-100 axis under a block of normalized bars."""
    ax.set_xlim(0, 100)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.set_yticks([])
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.tick_params(labelsize=FS_SMALL, colors=style.INK, length=2.5, pad=2.0)
    ax.set_xlabel(xlabel, fontsize=FS_LABEL, color=style.SUBTLE, style="italic", labelpad=1.9)


def _name_in_bar(fig, ax, box_width: float, y: float, name: str, solid_share: float, value: str,
                 name_dy: float) -> None:
    """Write a row's name inside its bar and its solid segment's value at that segment's end.

    The name is white on the solid segment that starts the bar, so it has to fit there.
    When the data leaves that segment too short, name and value are written together in
    ink on a white ground instead, which reads on any segment.
    """
    solid = solid_share / 100.0 * box_width
    name_w = _width_pt(fig, name, fontsize=FS_LABEL)
    value_w = _width_pt(fig, value, fontsize=FS_SMALL) if value else 0.0
    if solid >= INSET + name_w + (INSET + value_w if value else 0.0) + INSET:
        _note(ax, name, (0, y), (INSET, name_dy), fontsize=FS_LABEL, color="white", zorder=5)
        if value:
            _note(ax, value, (solid_share, y), (-INSET, -1.7), fontsize=FS_SMALL, color="white",
                  ha="right", zorder=5)
        return
    _note(ax, f"{name}  {value}".rstrip(), (0, y), (INSET, name_dy), fontsize=FS_LABEL, zorder=5,
          bbox=dict(facecolor="white", edgecolor="none", pad=0.6))


def draw_combinations(fig, combinations: pd.DataFrame) -> None:
    """Panel A: the sibling's matrix-over-bars drawing, in a short full-width strip."""
    height = BOX_A[3]
    trends_a.draw(fig, combinations, _r(BOX_A), top_n=trends_a.DEFAULT_TOP_N, scale=trends_a.DEFAULT_BAR_SCALE,
                  layout=trends_a.PanelALayout(
                      title_share=0.0, note_share=0.0, matrix_share=A_MATRIX_PT / height,
                      gap_share=A_GAP_PT / height, title_pad_pt=2.9, caption_drop_pt=7.6,
                      captions_on_one_line=True, horizontal_y_label=True, bar_tick_step=0.2))


def draw_digital_twins(fig) -> None:
    """Panel B: elements of the definition demonstrated by self-named twins using imaging data.

    The flow chart of paper counts was removed on 2026-12-04 at the author's request; those
    counts are reported in the text. Each row's name and "k of n" sit above its bar, so
    long names cost no width.
    """
    el = pd.read_csv(OUT / "dt_elements.csv")
    n = int(el["of"].iloc[0])
    rows, thick = len(el), 0.294
    ax = fig.add_axes(_r(BOX_B))
    for i, row in enumerate(el.itertuples()):
        y = rows - 1 - i
        ax.barh(y, n, height=thick, color="#F2F2F2", zorder=1)
        ax.barh(y, row.n_papers, height=thick, color="#3D4147", zorder=2)
        _note(ax, row.label, (0, y + thick / 2), (0, 2.1), fontsize=FS_LABEL)
        _note(ax, f"{row.n_papers} of {n}", (n, y + thick / 2), (0, 2.9), fontsize=FS_SMALL,
              fontweight="bold", ha="right")
    ax.set_xlim(0, n)
    ax.set_ylim(-thick / 2, rows - thick / 2)
    _clean(ax)


def draw_theme_years(fig, theme_years: pd.DataFrame) -> None:
    """Panel C: the sibling's two line plots side by side, keyed below instead of at the line ends."""
    years = sorted(int(v) for v in theme_years["year"].unique())
    flagged = theme_years.loc[theme_years["partial_year"] == 1, "year"].unique()
    partial = int(flagged[0]) if len(flagged) else None
    plots = zip(trends_b._partition(theme_years), BOX_C, (1.10, 1.12))   # headroom as in the sibling
    for series, box, headroom in plots:
        if not series:
            continue
        peak = trends_b._peak(theme_years, series)
        ax = fig.add_axes(_r(box))
        trends_b._draw_plot(fig, ax, theme_years, series, years=years, partial_year=partial,
                            y_top=peak * headroom, y_bottom=-trends_b._ZERO_LIFT * peak,
                            axes_height=box[3] / CANVAS_PT[1], show_x_labels=True, end_labels=False)
        ticks = [y for y in years if (years[-1] - y) % 2 == 0]
        ax.set_xticks(ticks)
        ax.set_xticklabels([str(y) for y in ticks], fontsize=FS_SMALL)
        ax.yaxis.set_major_locator(MaxNLocator(nbins=6, steps=[1, 2, 5, 10]))
        if partial is not None:
            ax.annotate(f"{partial} partial", xy=(partial, 1.0), xycoords=("data", "axes fraction"),
                        xytext=(0, 2.0), textcoords="offset points", ha="center", va="bottom",
                        fontsize=FS_SMALL, color=style.SUBTLE, annotation_clip=False)

    themes = [Line2D([], [], color=style.INK, linestyle=style.series_dash(t, "all"), linewidth=1.3,
                     label=_one_line(style.theme_label(t))) for t in style.THEME_ORDER]
    fields = [Line2D([], [], linestyle="none", marker=style.DOMAIN_MARKERS[d], markersize=4.0,
                     markerfacecolor=style.domain_color(d), markeredgecolor=style.domain_color(d),
                     markeredgewidth=1.0, label=label) for d, label in FIELD_KEY]
    kw = dict(loc="upper left", frameon=False, fontsize=FS_SMALL, handletextpad=0.4, labelspacing=0.1,
              borderpad=0.0, borderaxespad=0.0, labelcolor=style.INK)
    for heading, y, handles, ncol, length, spacing in (
            ("Theme (line style)", C_THEME_KEY, themes, 2, 1.8, 1.0),
            ("Field (color, marker)", C_FIELD_KEY, fields, len(fields), 1.0, 0.8)):
        fig.text(*_fig_xy(C_KEY_X, y), heading, fontsize=FS_SMALL, color=style.SUBTLE, va="baseline")
        fig.legend(handles=handles, ncol=ncol, handlelength=length, columnspacing=spacing,
                   bbox_to_anchor=_fig_xy(C_KEY_X, y - 3.2), **kw)


def draw_article_types(fig) -> None:
    """Panel D: article-type mix of the papers counted in panel C, theme named inside its bar."""
    t = pd.read_csv(OUT / "article_types.csv")
    ax = fig.add_axes(_r(BOX_D))
    themes = list(style.THEME_ORDER)
    for i, theme in enumerate(themes):
        y = len(themes) - 1 - i
        sub = t[t.theme == theme].set_index("article_type").n_papers
        total = int(sub.sum())
        shares = [100 * sub[k] / total if total else 0.0 for k in TYPES]
        x = 0.0
        for share, c in zip(shares, TYPE_COLORS):
            ax.barh(y, share, left=x, height=0.95, color=c, edgecolor="#5C6068", linewidth=0.5)
            x += share
        _name_in_bar(fig, ax, BOX_D[2], y, _one_line(style.theme_label(theme)), shares[0],
                     f"{shares[0]:.0f}%", name_dy=-1.9)
        _note(ax, f"n = {total:,}", (102, y), (0, -1.7), fontsize=FS_SMALL, color=style.SUBTLE)
    ax.set_ylim(-0.5, len(themes) - 0.5)
    _share_axis(ax, "% of theme's papers")
    handles = [plt.Rectangle((0, 0), 1, 1, facecolor=c, edgecolor="#5C6068", linewidth=0.5)
               for c in TYPE_COLORS]
    fig.legend(handles, TYPES, loc="upper left", bbox_to_anchor=_fig_xy(BOX_D[0], D_KEY_TOP), ncol=2,
               frameon=False, fontsize=FS_SMALL, handlelength=0.9, handleheight=0.7, columnspacing=0.6,
               handletextpad=0.3, labelspacing=0.2, borderpad=0.0, borderaxespad=0.0)


def pathway_by_function() -> pd.DataFrame:
    rows = pd.read_csv(ROOT / "config/device_function_rows.csv", dtype=str)
    rows["key"] = rows.function_row.str[:2]
    t = rows.pivot_table(index="key", columns="pathway", values="submission_number", aggfunc="count",
                         fill_value=0)
    return t.reindex(columns=list(clinops_style.PATHWAY_ORDER), fill_value=0)


def pathology_devices() -> pd.DataFrame:
    """The pathology devices behind panel F, one row each, in drawing order."""
    rows = pd.read_csv(ROOT / "config/device_function_rows.csv", dtype=str)
    d = rows[rows.domain == "pathology"].drop_duplicates("submission_number").copy()
    unnamed = sorted(set(d.submission_number) - set(PATHOLOGY_DEVICE_NAMES))
    if unnamed:
        raise ValueError(f"no panel F display name for pathology devices {unnamed}")
    d["key"] = d.function_row.str[:2]
    d["name"] = d.submission_number.map(PATHOLOGY_DEVICE_NAMES)
    return d.sort_values(["key", "year", "name"]).reset_index(drop=True)


PATH_PITCH = 8.55      # points per line of the pathology device list, when there is room
PATH_PITCH_MIN = 7.4   # below this, lines of 7 pt type touch
CLASS_GAP = 0.25       # extra lines between pathology classes


def draw_pathway(fig) -> None:
    """Panel F: radiology as pathway shares by device function; pathology device by device.

    Radiology has 193 devices, so its rows are normalized stacked bars, each named inside
    its bar. Pathology has eight, so each is listed by name under its device class, beside
    the radiology bars, with a box hatched like its pathway and its decision year
    (Reviewer comment on device classes; replaces a device-level supplementary table).
    """
    t = pathway_by_function()
    t.to_csv(OUT / "pathway_by_function.csv")
    devices = pathology_devices()
    by_class = devices.pivot_table(index="key", columns="pathway", values="submission_number",
                                   aggfunc="count", fill_value=0)
    for key in by_class.index:   # the list and the pathway table must count the same devices
        for pathway in clinops_style.PATHWAY_ORDER:
            listed = int(by_class.loc[key].get(pathway, 0))
            if listed != int(t.loc[key, pathway]):
                raise ValueError(f"{key} {pathway}: {listed} devices listed, {t.loc[key, pathway]} counted")
    deep_path = clinops_style.DOMAIN_COLORS_DEEP["pathology"]
    fill_path = clinops_style.DOMAIN_COLORS["pathology"]

    # ---- radiology: one normalized stacked bar per device function
    rad_rows = [r for r in FUNCTION_ROWS if r[1] == "radiology"]
    n_rad = len(rad_rows)
    fill = clinops_style.DOMAIN_COLORS["radiology"]
    deep = clinops_style.DOMAIN_COLORS_DEEP["radiology"]
    ax = fig.add_axes(_r(BOX_F_RADIOLOGY))
    for i, (key, _, label) in enumerate(rad_rows):
        y = n_rad - 1 - i
        counts = t.loc[key]
        total = int(counts.sum())
        x = 0.0
        solid_share, solid_count = 0.0, ""
        for pathway in clinops_style.PATHWAY_ORDER:
            c = int(counts[pathway])
            if not c:
                continue
            share = 100 * c / total
            hatch = clinops_style.PATHWAY_HATCH.get(pathway) or None
            ax.barh(y, share, left=x, height=0.845, facecolor=style.HATCH_GROUND if hatch else fill,
                    edgecolor=deep if hatch else fill, hatch=hatch, linewidth=0.8)
            if hatch and share >= 6:
                _note(ax, str(c), (x + share / 2, y), (0, -1.7), fontsize=FS_SMALL, ha="center",
                      bbox=dict(facecolor="white", edgecolor="none", pad=0.6))
            elif not hatch and x == 0.0:
                solid_share, solid_count = share, str(c)
            x += share
        _name_in_bar(fig, ax, BOX_F_RADIOLOGY[2], y, label, solid_share, solid_count, name_dy=-2.6)
        _note(ax, f"n = {total}", (102, y), (0, -1.7), fontsize=FS_SMALL, color=style.SUBTLE)
    _note(ax, clinops_style.DOMAIN_LABELS.get("radiology", "Radiology"), (0, (n_rad - 1) / 2), (-6.4, 0),
          rotation=90, fontsize=FS_LABEL, fontweight="bold", color=deep, va="center", ha="center")
    ax.set_ylim(-0.5, n_rad - 0.5)
    _share_axis(ax, "% of each row's authorizations")

    # ---- pathology: one line per device under its class. The axes is in points.
    left, bottom, width, height = BOX_F_PATHOLOGY
    lines: list[tuple[str, object, float]] = []   # (kind, payload, line number from the top)
    line = 0.0
    for key, _, label in (r for r in FUNCTION_ROWS if r[1] == "pathology"):
        members = devices[devices.key == key]
        lines.append(("class", (label, len(members)), line))
        line += 1
        for dev in members.itertuples():
            lines.append(("device", dev, line))
            line += 1
        line += CLASS_GAP
    span = lines[-1][2]
    first_baseline, room = height - 6.3, height - 6.3 - 2.3
    pitch = min(PATH_PITCH, room / span) if span else PATH_PITCH
    if pitch < PATH_PITCH_MIN:
        raise LayoutError(f"panel F: {len(devices)} pathology devices need {span * PATH_PITCH_MIN:.0f} pt "
                          f"of height and the list has {room:.0f} pt; give BOX_F_PATHOLOGY more room")
    ax2 = fig.add_axes(_r(BOX_F_PATHOLOGY))
    ax2.set_xlim(0, width)
    ax2.set_ylim(0, height)
    _clean(ax2)
    x_class, x_device, x_right = 10.0, 14.4, 138.7
    for kind, payload, number in lines:
        base = first_baseline - number * pitch
        if kind == "class":
            label, n = payload
            ax2.text(x_class, base, label, fontsize=FS_LABEL, color=deep_path, fontweight="bold", va="baseline")
            ax2.text(x_right, base + 0.3, f"n = {n}", fontsize=FS_SMALL, color=style.SUBTLE,
                     va="baseline", ha="right")
            continue
        dev = payload
        mid = base + 2.0
        ax2.plot([x_class, x_right], [mid, mid], color="#E8E8E8", linewidth=0.6, zorder=0)
        ax2.text(x_device, base, dev.name, fontsize=FS_LABEL, color=style.INK, va="baseline")
        # A box styled exactly like that pathway's bar segment, so the hatching reads the
        # same in both halves of the panel.
        hatch = clinops_style.PATHWAY_HATCH.get(dev.pathway) or None
        ax2.add_patch(plt.Rectangle((112.7, mid - 2.9), 8.6, 5.8, zorder=3,
                                    facecolor=style.HATCH_GROUND if hatch else fill_path,
                                    edgecolor=deep_path if hatch else fill_path, hatch=hatch, linewidth=0.8))
        ax2.text(x_right, base + 0.3, str(dev.year), fontsize=FS_SMALL, color=style.INK, va="baseline",
                 ha="right")
    ax2.text(3.55, first_baseline - span * pitch / 2 + 2.0, clinops_style.DOMAIN_LABELS.get("pathology", "Pathology"),
             rotation=90, fontsize=FS_LABEL, fontweight="bold", color=deep_path, va="center", ha="center")

    # The pathway key, for the radiology bars and the device boxes alike.
    handles = []
    for pathway in clinops_style.PATHWAY_ORDER:
        hatch = clinops_style.PATHWAY_HATCH.get(pathway) or None
        handles.append(plt.Rectangle((0, 0), 1, 1, hatch=hatch, linewidth=0.8,
                                     facecolor=style.HATCH_GROUND if hatch else style.BAR_FILL,
                                     edgecolor=style.HATCH_LINE if hatch else style.BAR_FILL))
    fig.legend(handles, [clinops_style.PATHWAY_LABELS.get(p, p) for p in clinops_style.PATHWAY_ORDER],
               loc="upper right", bbox_to_anchor=_fig_xy(F_KEY_RIGHT, F_KEY_TOP), ncol=len(handles),
               frameon=False, fontsize=FS_LABEL, handlelength=1.55, handleheight=1.03, handletextpad=0.6,
               columnspacing=2.1, borderpad=0.0, borderaxespad=0.0)


def _panel_e_overrides() -> None:
    """Panel E without per-device labels: panel F lists the pathology devices.

    The pathology line is labelled once at its end in the right-hand gutter, like the
    two radiology lines, as "Pathology (all device classes)". Done here rather than in
    the clinical-operations package so the sibling's own figure is unchanged.
    """
    clinops_style.CATEGORY_LABELS["pathology"] = "Pathology (all device classes)"
    clinops_style.SERIES_END_LABELS["pathology"] = "Pathology\n(all device classes)"
    clinops_a._label_pathology_line = lambda ax, cumulative, first_year: None

    def end_label_only(ax, cumulative, devices, last_year):
        frame = clinops_a._series_frame(cumulative, "pathology")
        if frame.empty:
            return []
        return [clinops_a.GutterLabel(
            y_anchor=clinops_a._log(float(frame["cumulative_count"].iloc[-1])),
            x_anchor=float(frame["year"].iloc[-1]),
            text=clinops_style.SERIES_END_LABELS["pathology"],
            colour=clinops_a.category_color("pathology"),
            size=style.FS_SERIES_LABEL)]

    clinops_a._device_entries = end_label_only


def draw_authorizations(fig, clinops_data) -> None:
    """Panel E: the sibling's cumulative plot, with its year labels on end to fit the box."""
    _panel_e_overrides()
    panel = clinops_a.draw(fig, clinops_data.cumulative, clinops_data.authorizations, _r(BOX_E),
                           partial_year=clinops_plot.partial_year(clinops_data))
    panel.ax.set_title("", loc="left")   # replaced by the figure-level title
    panel.ax.tick_params(axis="x", which="major", labelrotation=90)
    panel.ax.set_ylabel("Cumulative authorizations\n(log scale)", fontsize=FS_LABEL, style="italic",
                        color=style.SUBTLE)


def _check_layout(fig) -> float:
    """Fail the build if any label left the canvas or landed on another label.

    Returns the least clearance between a label and the canvas edge, in inches. Boxes are
    shrunk by 1.2 pt a side before they are compared: the layout sets some lines of type
    closer than their line boxes (the modality rows in panel A), and those touch without
    the glyphs colliding.
    """
    fig.canvas.draw()
    margin, overflows = clinops_plot.measure_margin(fig)
    if overflows:
        raise LayoutError("off the canvas: " + "; ".join(f"{text!r} by {-by:.2f} in" for text, by in overflows[:8]))
    renderer = fig.canvas.get_renderer()
    shrink = 1.2 * fig.dpi / 72.0
    boxes = []
    for text in fig.findobj(Text):
        if not text.get_visible() or not text.get_text().strip():
            continue
        b = text.get_window_extent(renderer)
        if b.width > 2 * shrink and b.height > 2 * shrink:
            boxes.append((b.x0 + shrink, b.y0 + shrink, b.x1 - shrink, b.y1 - shrink, text.get_text()))
    hits = []
    for i, a in enumerate(boxes):
        for b in boxes[i + 1:]:
            if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                hits.append(f"{_one_line(a[4])!r} on {_one_line(b[4])!r}")
    if hits:
        raise LayoutError("labels overlap: " + "; ".join(hits[:8]))
    return margin


def build(*, prepare_tables: bool = False) -> Path:
    if prepare_tables:
        prepare()
    saved_type = {k: getattr(style, k) for k in PRINT_TYPE}
    saved_labels = dict(style.THEME_LABELS)
    saved_note = trends_a.block_note_text
    try:
        for k, v in PRINT_TYPE.items():
            setattr(style, k, v)
        style.THEME_LABELS.update({"clinical_fda": "Clinical evidence /\nauthorization",
                                   "digital_twins": "Digital\ntwins",
                                   "multimodal_integration": "Multi-modal\nintegration"})
        # A theme with very few combinations (digital twins: two) gets a block only as wide
        # as its own columns. The sibling sizes a block to its caption, so the caption is
        # shortened for such a block; otherwise it is mostly empty space.
        trends_a.block_note_text = lambda sm: (f"n = {sm.total_papers:,}" if 0 < sm.total_sets <= 3
                                               else saved_note(sm))
        trends_data = trends_io.load_figure_data(OUT)
        clinops_data = clinops_io.load_figure_data(cp.DEFAULT_CLINOPS_INPUT)
        FIG.mkdir(exist_ok=True)
        with plt.rc_context(style.rc_params()):
            fig = plt.figure(figsize=CANVAS)
            draw_combinations(fig, trends_data.combinations)      # A
            draw_digital_twins(fig)                               # B
            draw_theme_years(fig, trends_data.theme_years)        # C
            draw_article_types(fig)                               # D
            draw_authorizations(fig, clinops_data)                # E
            draw_pathway(fig)                                     # F
            for letter, (x, y) in LETTERS.items():
                fig.text(*_fig_xy(x, y), letter, fontsize=FS_LETTER, fontfamily="serif", fontweight="bold",
                         color=style.INK, va="baseline", ha="left")
                fig.text(*_fig_xy(x + TITLE_DX, y + TITLE_RISE), PANEL_TITLES[letter], fontsize=FS_TITLE,
                         fontfamily="serif", fontweight="bold", color=style.INK, va="top", ha="left",
                         linespacing=1.07)
            margin = _check_layout(fig)
            for ext in ("pdf", "png", "svg"):
                fig.savefig(FIG / f"figure3_v2.{ext}")
            plt.close(fig)
    finally:
        for k, v in saved_type.items():
            setattr(style, k, v)
        style.THEME_LABELS.clear()
        style.THEME_LABELS.update(saved_labels)
        trends_a.block_note_text = saved_note
    print(f"canvas {CANVAS[0]:.2f} x {CANVAS[1]:.2f} in; least label clearance {margin:.3f} in")
    return FIG / "figure3_v2.png"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="fig3v2.build", description=__doc__.splitlines()[0])
    ap.add_argument("--prepare", action="store_true",
                    help="rebuild data/processed/figure/ before drawing (see module docstring)")
    print(build(prepare_tables=ap.parse_args(argv).prepare))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

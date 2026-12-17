"""Reproduce Figure 3 from the per-paper data in data/.

    python figure3.py

Writes the panel tables to output/tables/ and the figure to output/figure3.{pdf,png,svg}.

  A  data modalities used together in primary research, by theme   data/grades.csv,
                                                                    data/digital_twins.csv
  B  digital-twin papers against the National Academies definition data/digital_twins.csv
  C  papers per year by theme, all article types                   data/panel_cd_papers.csv
  D  article types within each theme                               data/panel_cd_papers.csv
  E  cumulative FDA authorizations of cancer-directed AI devices    data/fda_devices.csv
  F  authorization pathway by device function                      data/fda_devices.csv
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.text import Text  # noqa: E402
from matplotlib.ticker import MaxNLocator  # noqa: E402

from plotting import fda_io, fda_panel, literature_io, style  # noqa: E402
from plotting import fda_style  # noqa: E402
from plotting import modality_panel, trend_panel  # noqa: E402

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
OUT = HERE / "output"
TABLES = OUT / "tables"

# PubMed search window (criteria/search_query.md): 2015-01-01 to 2026-09-01, so 2026 is partial.
YEARS = list(range(2015, 2027))
PARTIAL_YEAR = 2026
THEMES_CD = ["foundation_models", "multimodal_integration", "digital_twins", "clinical_fda",
             "virtual_staining", "agentic_ai"]
DOMAIN_SERIES = ["all", "radiology", "pathology", "both", "none"]
ELEMENTS = [("patient_specific", "Patient-specific"), ("updated_with_later_data", "Updated with later data"),
            ("predictive", "Predictive"), ("informs_decision", "Informs a decision")]
TYPES = ["Primary research", "Review", "Editorial, comment, letter", "Other"]
TYPE_COLORS = ["#3D4147", "#9A9A9A", "#E3E3E3", "#FFFFFF"]   # ink and grey only: article type is not a modality


# ---------------------------------------------------------------- panel tables
def _modset(s: str) -> str:
    keys = {("other" if k not in style.MODALITY_ORDER else k) for k in str(s).split("+") if k and k != "nan"}
    return "+".join(sorted(keys))


RADIOLOGY_PATHOLOGY = {"mri", "ct", "pet", "ultrasound", "mammography", "xray", "radiology_report", "he_histology",
                       "ihc", "spatial_proteomics", "spatial_transcriptomics", "spatial_metabolomics", "pathology_report"}
CLINICAL = {"clinical_data", "radiology_report", "pathology_report"}


def _roles(s: str) -> dict[str, str]:
    """'ct:input; clinical_data:input' -> {'ct': 'input', 'clinical_data': 'input'}."""
    return {k.strip(): v.strip() for k, v in (p.split(":", 1) for p in str(s).split(";") if ":" in p)}


def included(g: pd.DataFrame) -> dict[str, pd.Series]:
    """Apply the panel A inclusion rule (criteria/grading_criteria.md) to every graded paper."""
    roles = g.modalities.map(_roles)
    uses_rp = roles.map(lambda r: any(m in RADIOLOGY_PATHOLOGY and v in ("input", "alignment_partner")
                                      for m, v in r.items()))

    def two_modalities(r: dict) -> bool:   # inputs or paired signals; generated clinical text never counts
        rows = {m for m, v in r.items() if m != "other" and (v in ("input", "alignment_partner")
                                                              or (v == "generation_target" and m not in CLINICAL))}
        return len(rows) >= 2 and bool(rows & RADIOLOGY_PATHOLOGY)

    base = (g.cancer.astype(str) == "True") & uses_rp
    cand = {t: g.candidate_themes.str.contains(t) for t in ("foundation_models", "multimodal_integration", "clinical_fda")}
    return {"foundation_models": base & cand["foundation_models"] & (g.foundation_model.astype(str) == "True"),
            "multimodal_integration": base & cand["multimodal_integration"] & (g.multimodal.astype(str) == "True")
            & roles.map(two_modalities),
            "clinical_fda": base & cand["clinical_fda"] & g.clinical_tier.isin(["T3", "T4", "T5", "T6"])}


def combination_counts() -> pd.DataFrame:
    """Panel A: papers per modality combination, by theme."""
    g = pd.read_csv(DATA / "grades.csv", dtype=str, keep_default_na=False)
    dt = pd.read_csv(DATA / "digital_twins.csv", dtype={"pmid": str}, keep_default_na=False)
    modsets = g.modalities.map(lambda s: _modset("+".join(_roles(s))))
    blocks = {t: modsets[sel] for t, sel in included(g).items()}
    blocks["digital_twins"] = dt.loc[dt.meets_all_four.astype(str) == "True", "modalities"].map(_modset)
    rows = []
    for theme in style.PANEL_A_THEMES:
        vc = blocks[theme][blocks[theme] != ""].value_counts()
        b = pd.DataFrame({"theme": theme, "modality_set": vc.index, "n_papers": vc.values})
        b["n_modalities"] = b.modality_set.str.count(r"\+") + 1
        b = b.sort_values(["n_papers", "n_modalities", "modality_set"], ascending=[False, True, True])
        b["rank_in_theme"] = range(1, len(b) + 1)
        rows.append(b)
    return pd.concat(rows)[["theme", "modality_set", "n_modalities", "n_papers", "rank_in_theme"]]


def dt_elements() -> pd.DataFrame:
    """Panel B: how many of the self-described digital-twin papers demonstrate each element."""
    dt = pd.read_csv(DATA / "digital_twins.csv", dtype={"pmid": str})
    return pd.DataFrame({"label": [label for _, label in ELEMENTS],
                         "n_papers": [int(dt[col].astype(bool).sum()) for col, _ in ELEMENTS],
                         "of": len(dt)})


def theme_year_counts(cd: pd.DataFrame) -> pd.DataFrame:
    """Panel C: papers per theme, field and year (every field series, dense over the years)."""
    rows = []
    for theme in THEMES_CD:
        in_theme = cd[f"theme_{theme}"] == 1
        for side in DOMAIN_SERIES:
            sel = in_theme if side == "all" else in_theme & (cd.domain == side)
            counts = cd.loc[sel, "year"].value_counts()
            rows += [{"theme": theme, "domain": side, "year": y, "n_papers": int(counts.get(y, 0)),
                      "partial_year": int(y == PARTIAL_YEAR)} for y in YEARS]
    return pd.DataFrame(rows)


def article_types(cd: pd.DataFrame) -> pd.DataFrame:
    """Panel D: article types among each theme's papers."""
    return pd.DataFrame([{"theme": t, "article_type": k,
                          "n_papers": int(((cd[f"theme_{t}"] == 1) & (cd.article_type == k)).sum())}
                         for t in style.THEME_ORDER for k in TYPES])


def fda_tables(devices: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Panel E: cumulative authorizations per category and year; pathway counts per category."""
    years = range(int(devices.year.min()), int(devices.year.max()) + 1)
    cumulative = []
    for category in fda_style.CATEGORY_ORDER:
        block = devices[devices.category == category]
        counts, running = block.year.value_counts(), 0
        for y in years:
            running += int(counts.get(y, 0))
            cumulative.append({"year": y, "category": category, "domain": block.domain.iloc[0],
                               "annual_count": int(counts.get(y, 0)), "cumulative_count": running})
    counts = devices.groupby(["domain", "category", "pathway"]).size()
    pathways = [{"domain": devices.loc[devices.category == c, "domain"].iloc[0], "category": c, "pathway": p,
                 "count": int(counts.get((devices.loc[devices.category == c, "domain"].iloc[0], c, p), 0))}
                for c in fda_style.CATEGORY_ORDER for p in fda_style.PATHWAY_ORDER]
    return pd.DataFrame(cumulative), pd.DataFrame(pathways)


def write_tables() -> None:
    TABLES.mkdir(parents=True, exist_ok=True)
    cd = pd.read_csv(DATA / "panel_cd_papers.csv", dtype={"pmid": str})
    devices = pd.read_csv(DATA / "fda_devices.csv", dtype={"submission_number": str})
    cumulative, pathways = fda_tables(devices)
    combination_counts().to_csv(TABLES / literature_io.COMBINATION_COUNTS, index=False)
    theme_year_counts(cd).to_csv(TABLES / literature_io.THEME_YEAR_COUNTS, index=False)
    dt_elements().to_csv(TABLES / "dt_elements.csv", index=False)
    article_types(cd).to_csv(TABLES / "article_types.csv", index=False)
    cumulative.to_csv(TABLES / fda_io.CUMULATIVE_BY_YEAR, index=False)
    pathways.to_csv(TABLES / fda_io.PATHWAY_BY_DOMAIN, index=False)
    devices.drop(columns=["function_row"]).to_csv(TABLES / fda_io.AUTHORIZATIONS, index=False)


# ---------------------------------------------------------------- layout
# The manuscript's print layout:  A across the top / B | C | D / E | F.
# Geometry is in points from the bottom-left corner of a 612 x 502 pt canvas (8.5 in wide).
CANVAS_PT = (612.0, 502.054)
CANVAS = (CANVAS_PT[0] / 72.0, CANVAS_PT[1] / 72.0)
FS_LETTER, FS_TITLE, FS_LABEL, FS_SMALL = 10.0, 8.0, 7.0, 6.0
PRINT_TYPE = {"FS_PANEL_LETTER": FS_LETTER, "FS_THEME_TITLE": FS_LABEL, "FS_AXIS_LABEL": FS_LABEL,
              "FS_SERIES_LABEL": FS_LABEL, "FS_TICK": FS_SMALL, "FS_BAR_VALUE": FS_SMALL,
              "FS_NOTE": FS_SMALL}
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
BOX_A = (101.1, 347.7, 487.6, 113.8)
A_MATRIX_PT, A_GAP_PT = 81.4, 3.6
BOX_B = (7.5, 243.4, 122.4, 49.0)
BOX_C = ((165.5, 245.5, 98.3, 53.3), (294.1, 245.5, 98.3, 53.3))
C_KEY_X, C_THEME_KEY, C_FIELD_KEY = 143.9, 215.6, 184.9
BOX_D = (408.6, 187.0, 162.0, 108.6)
D_KEY_TOP = 310.3
BOX_E = (45.0, 61.9, 103.0, 61.2)
BOX_F_RADIOLOGY = (248.3, 32.7, 184.3, 110.8)
BOX_F_PATHOLOGY = (461.5, 45.0, 143.0, 98.6)
F_KEY_RIGHT, F_KEY_TOP = 604.5, 155.6
INSET = 4.9

FUNCTION_ROWS = [  # (function_row prefix in data/fda_devices.csv, field, label)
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
PATHOLOGY_DEVICE_NAMES = {   # short display names for the pathology devices listed in panel F
    "DEN200080": "Paige Prostate", "K241232": "Galen Second Read", "DEN240068": "ArteraAI Prostate",
    "P950009": "AUTOPAP 300 QC", "P940029": "PAPNET Testing System", "DEN210035": "Genius Digital Diagnostics",
    "P210011": "Tempus xT CDx", "K250003": "GENESEEQPRIME",
}
FIELD_KEY = [("radiology", "Radiology"), ("pathology", "Pathology"), ("both", "Cross-specialty"),
             ("all", "All fields")]
PATH_PITCH, PATH_PITCH_MIN, CLASS_GAP = 8.55, 7.4, 0.25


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
    ax.set_xlim(0, 100)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.set_yticks([])
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.tick_params(labelsize=FS_SMALL, colors=style.INK, length=2.5, pad=2.0)
    ax.set_xlabel(xlabel, fontsize=FS_LABEL, color=style.SUBTLE, style="italic", labelpad=1.9)


def _name_in_bar(fig, ax, box_width, y, name, solid_share, value, name_dy) -> None:
    """A row's name inside its bar (white on the solid segment, or ink on white if it won't fit)."""
    solid = solid_share / 100.0 * box_width
    name_w = _width_pt(fig, name, fontsize=FS_LABEL)
    value_w = _width_pt(fig, value, fontsize=FS_SMALL) if value else 0.0
    if solid >= INSET + name_w + (INSET + value_w if value else 0.0) + INSET:
        _note(ax, name, (0, y), (INSET, name_dy), fontsize=FS_LABEL, color="white", zorder=5)
        if value:
            _note(ax, value, (solid_share, y), (-INSET, -1.7), fontsize=FS_SMALL, color="white", ha="right", zorder=5)
        return
    _note(ax, f"{name}  {value}".rstrip(), (0, y), (INSET, name_dy), fontsize=FS_LABEL, zorder=5,
          bbox=dict(facecolor="white", edgecolor="none", pad=0.6))


# ---------------------------------------------------------------- panels
def draw_combinations(fig, combinations) -> None:
    height = BOX_A[3]
    modality_panel.draw(fig, combinations, _r(BOX_A), top_n=modality_panel.DEFAULT_TOP_N,
                        scale=modality_panel.DEFAULT_BAR_SCALE,
                        layout=modality_panel.PanelALayout(
                            title_share=0.0, note_share=0.0, matrix_share=A_MATRIX_PT / height,
                            gap_share=A_GAP_PT / height, title_pad_pt=2.9, caption_drop_pt=7.6,
                            captions_on_one_line=True, horizontal_y_label=True, bar_tick_step=0.2))


def draw_digital_twins(fig, el: pd.DataFrame) -> None:
    n = int(el["of"].iloc[0])
    rows, thick = len(el), 0.294
    ax = fig.add_axes(_r(BOX_B))
    for i, row in enumerate(el.itertuples()):
        y = rows - 1 - i
        ax.barh(y, n, height=thick, color="#F2F2F2", zorder=1)
        ax.barh(y, row.n_papers, height=thick, color="#3D4147", zorder=2)
        _note(ax, row.label, (0, y + thick / 2), (0, 2.1), fontsize=FS_LABEL)
        _note(ax, f"{row.n_papers} of {n}", (n, y + thick / 2), (0, 2.9), fontsize=FS_SMALL, fontweight="bold", ha="right")
    ax.set_xlim(0, n)
    ax.set_ylim(-thick / 2, rows - thick / 2)
    _clean(ax)


def draw_theme_years(fig, theme_years) -> None:
    years = sorted(int(v) for v in theme_years["year"].unique())
    flagged = theme_years.loc[theme_years["partial_year"] == 1, "year"].unique()
    partial = int(flagged[0]) if len(flagged) else None
    for series, box, headroom in zip(trend_panel._partition(theme_years), BOX_C, (1.10, 1.12)):
        if not series:
            continue
        peak = trend_panel._peak(theme_years, series)
        ax = fig.add_axes(_r(box))
        trend_panel._draw_plot(fig, ax, theme_years, series, years=years, partial_year=partial,
                               y_top=peak * headroom, y_bottom=-trend_panel._ZERO_LIFT * peak,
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


def draw_article_types(fig, t: pd.DataFrame) -> None:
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
        _name_in_bar(fig, ax, BOX_D[2], y, _one_line(style.theme_label(theme)), shares[0], f"{shares[0]:.0f}%", name_dy=-1.9)
        _note(ax, f"n = {total:,}", (102, y), (0, -1.7), fontsize=FS_SMALL, color=style.SUBTLE)
    ax.set_ylim(-0.5, len(themes) - 0.5)
    _share_axis(ax, "% of theme's papers")
    handles = [plt.Rectangle((0, 0), 1, 1, facecolor=c, edgecolor="#5C6068", linewidth=0.5) for c in TYPE_COLORS]
    fig.legend(handles, TYPES, loc="upper left", bbox_to_anchor=_fig_xy(BOX_D[0], D_KEY_TOP), ncol=2,
               frameon=False, fontsize=FS_SMALL, handlelength=0.9, handleheight=0.7, columnspacing=0.6,
               handletextpad=0.3, labelspacing=0.2, borderpad=0.0, borderaxespad=0.0)


def draw_authorizations(fig, fda) -> None:
    # The pathology line is labelled once at its end, like the two radiology lines;
    # panel F lists the pathology devices themselves.
    fda_style.CATEGORY_LABELS["pathology"] = "Pathology (all device classes)"
    fda_style.SERIES_END_LABELS["pathology"] = "Pathology\n(all device classes)"
    fda_panel._label_pathology_line = lambda ax, cumulative, first_year: None

    def end_label_only(ax, cumulative, devices, last_year):
        frame = fda_panel._series_frame(cumulative, "pathology")
        if frame.empty:
            return []
        return [fda_panel.GutterLabel(y_anchor=fda_panel._log(float(frame["cumulative_count"].iloc[-1])),
                                      x_anchor=float(frame["year"].iloc[-1]),
                                      text=fda_style.SERIES_END_LABELS["pathology"],
                                      colour=fda_panel.category_color("pathology"), size=style.FS_SERIES_LABEL)]

    fda_panel._device_entries = end_label_only
    latest = fda.authorizations["decision_date"].max()   # the snapshot ends before December: last year partial
    partial = fda.years[-1] if int(latest.year) < fda.years[-1] or int(latest.month) < 12 else None
    panel = fda_panel.draw(fig, fda.cumulative, fda.authorizations, _r(BOX_E), partial_year=partial)
    panel.ax.set_title("", loc="left")
    panel.ax.tick_params(axis="x", which="major", labelrotation=90)
    panel.ax.set_ylabel("Cumulative authorizations\n(log scale)", fontsize=FS_LABEL, style="italic", color=style.SUBTLE)


def draw_pathway(fig, devices: pd.DataFrame) -> None:
    devices = devices.assign(key=devices.function_row.str[:2])
    t = devices.pivot_table(index="key", columns="pathway", values="submission_number", aggfunc="count",
                            fill_value=0).reindex(columns=list(fda_style.PATHWAY_ORDER), fill_value=0)
    path = devices[devices.domain == "pathology"].copy()
    unnamed = sorted(set(path.submission_number) - set(PATHOLOGY_DEVICE_NAMES))
    if unnamed:
        raise ValueError(f"no panel F display name for pathology devices {unnamed}")
    path["name"] = path.submission_number.map(PATHOLOGY_DEVICE_NAMES)
    path = path.sort_values(["key", "year", "name"]).reset_index(drop=True)
    deep_path, fill_path = fda_style.DOMAIN_COLORS_DEEP["pathology"], fda_style.DOMAIN_COLORS["pathology"]

    # radiology: one normalized stacked bar per device function
    rad_rows = [r for r in FUNCTION_ROWS if r[1] == "radiology"]
    fill, deep = fda_style.DOMAIN_COLORS["radiology"], fda_style.DOMAIN_COLORS_DEEP["radiology"]
    ax = fig.add_axes(_r(BOX_F_RADIOLOGY))
    for i, (key, _, label) in enumerate(rad_rows):
        y = len(rad_rows) - 1 - i
        counts = t.loc[key]
        total, x = int(counts.sum()), 0.0
        solid_share, solid_count = 0.0, ""
        for pathway in fda_style.PATHWAY_ORDER:
            c = int(counts[pathway])
            if not c:
                continue
            share = 100 * c / total
            hatch = fda_style.PATHWAY_HATCH.get(pathway) or None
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
    _note(ax, fda_style.DOMAIN_LABELS.get("radiology", "Radiology"), (0, (len(rad_rows) - 1) / 2), (-6.4, 0),
          rotation=90, fontsize=FS_LABEL, fontweight="bold", color=deep, va="center", ha="center")
    ax.set_ylim(-0.5, len(rad_rows) - 0.5)
    _share_axis(ax, "% of each row's authorizations")

    # pathology: one line per device under its class (axes in points)
    left, bottom, width, height = BOX_F_PATHOLOGY
    lines, line = [], 0.0
    for key, _, label in (r for r in FUNCTION_ROWS if r[1] == "pathology"):
        members = path[path.key == key]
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
        raise LayoutError(f"panel F: {len(path)} pathology devices do not fit")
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
            ax2.text(x_right, base + 0.3, f"n = {n}", fontsize=FS_SMALL, color=style.SUBTLE, va="baseline", ha="right")
            continue
        dev, mid = payload, base + 2.0
        ax2.plot([x_class, x_right], [mid, mid], color="#E8E8E8", linewidth=0.6, zorder=0)
        ax2.text(x_device, base, dev.name, fontsize=FS_LABEL, color=style.INK, va="baseline")
        hatch = fda_style.PATHWAY_HATCH.get(dev.pathway) or None
        ax2.add_patch(plt.Rectangle((112.7, mid - 2.9), 8.6, 5.8, zorder=3,
                                    facecolor=style.HATCH_GROUND if hatch else fill_path,
                                    edgecolor=deep_path if hatch else fill_path, hatch=hatch, linewidth=0.8))
        ax2.text(x_right, base + 0.3, str(dev.year), fontsize=FS_SMALL, color=style.INK, va="baseline", ha="right")
    ax2.text(3.55, first_baseline - span * pitch / 2 + 2.0, fda_style.DOMAIN_LABELS.get("pathology", "Pathology"),
             rotation=90, fontsize=FS_LABEL, fontweight="bold", color=deep_path, va="center", ha="center")
    handles = []
    for pathway in fda_style.PATHWAY_ORDER:
        hatch = fda_style.PATHWAY_HATCH.get(pathway) or None
        handles.append(plt.Rectangle((0, 0), 1, 1, hatch=hatch, linewidth=0.8,
                                     facecolor=style.HATCH_GROUND if hatch else style.BAR_FILL,
                                     edgecolor=style.HATCH_LINE if hatch else style.BAR_FILL))
    fig.legend(handles, [fda_style.PATHWAY_LABELS.get(p, p) for p in fda_style.PATHWAY_ORDER],
               loc="upper right", bbox_to_anchor=_fig_xy(F_KEY_RIGHT, F_KEY_TOP), ncol=len(handles),
               frameon=False, fontsize=FS_LABEL, handlelength=1.55, handleheight=1.03, handletextpad=0.6,
               columnspacing=2.1, borderpad=0.0, borderaxespad=0.0)


def check_layout(fig) -> None:
    """Stop if any label left the canvas or landed on another label."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    w, h = fig.get_size_inches() * fig.dpi
    shrink = 1.2 * fig.dpi / 72.0
    boxes, off = [], []
    for text in fig.findobj(Text):
        if not text.get_visible() or not text.get_text().strip():
            continue
        b = text.get_window_extent(renderer)
        if b.x0 < 0 or b.y0 < 0 or b.x1 > w or b.y1 > h:
            off.append(_one_line(text.get_text()))
        if b.width > 2 * shrink and b.height > 2 * shrink:
            boxes.append((b.x0 + shrink, b.y0 + shrink, b.x1 - shrink, b.y1 - shrink, text.get_text()))
    if off:
        raise LayoutError("off the canvas: " + "; ".join(off[:8]))
    hits = [f"{_one_line(a[4])!r} on {_one_line(b[4])!r}" for i, a in enumerate(boxes) for b in boxes[i + 1:]
            if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]]
    if hits:
        raise LayoutError("labels overlap: " + "; ".join(hits[:8]))


def main() -> int:
    write_tables()
    for k, v in PRINT_TYPE.items():
        setattr(style, k, v)
    style.THEME_LABELS.update({"clinical_fda": "Clinical evidence /\nauthorization",
                               "digital_twins": "Digital\ntwins",
                               "multimodal_integration": "Multi-modal\nintegration"})
    # A theme with very few combinations (digital twins) gets a block only as wide as its columns.
    note = modality_panel.block_note_text
    modality_panel.block_note_text = lambda sm: (f"n = {sm.total_papers:,}" if 0 < sm.total_sets <= 3 else note(sm))
    lit = literature_io.load_figure_data(TABLES)
    fda = fda_io.load_figure_data(TABLES)
    rc = style.rc_params()
    rc["svg.hashsalt"] = "figure3"   # stable SVG ids, so reruns give identical files
    with plt.rc_context(rc):
        fig = plt.figure(figsize=CANVAS)
        draw_combinations(fig, lit.combinations)                                           # A
        draw_digital_twins(fig, pd.read_csv(TABLES / "dt_elements.csv"))                   # B
        draw_theme_years(fig, lit.theme_years)                                             # C
        draw_article_types(fig, pd.read_csv(TABLES / "article_types.csv"))                 # D
        draw_authorizations(fig, fda)                                                      # E
        draw_pathway(fig, pd.read_csv(DATA / "fda_devices.csv", dtype={"submission_number": str}))  # F
        for letter, (x, y) in LETTERS.items():
            fig.text(*_fig_xy(x, y), letter, fontsize=FS_LETTER, fontfamily="serif", fontweight="bold",
                     color=style.INK, va="baseline", ha="left")
            fig.text(*_fig_xy(x + TITLE_DX, y + TITLE_RISE), PANEL_TITLES[letter], fontsize=FS_TITLE,
                     fontfamily="serif", fontweight="bold", color=style.INK, va="top", ha="left", linespacing=1.07)
        check_layout(fig)
        fig.savefig(OUT / "figure3.pdf", metadata={"CreationDate": None, "ModDate": None})
        fig.savefig(OUT / "figure3.svg", metadata={"Date": None})
        fig.savefig(OUT / "figure3.png")
    print(f"wrote {OUT / 'figure3.pdf'} (and .png, .svg); panel tables in {TABLES}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

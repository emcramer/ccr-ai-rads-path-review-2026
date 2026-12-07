"""Assemble Figure 3 (revision): the four panels of the combined figure plus two new ones.

Panels follow the order in which the manuscript cites them:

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
    blocks["digital_twins"] = dt[dt.final_include].modalities.map(_modset)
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
# Three rows, read left to right: A B / C D / E F. All geometry in inches.

# Panel F lists the eight pathology devices one per row, which needs more height than
# the three class bars it replaced. The extra height is added below row 3, so rows 1
# and 2 and panel E keep their size and only move up.
EXTRA_BOTTOM = 0.20
# Every panel title sits on the line of its panel letter. Panels A and C had no title of
# their own (A's theme headers and C's "partial" note reach the top of their rows), so
# rows 1 and 2 get this much extra height above their plots, which keep their size.
ROOM_A, ROOM_C = 0.40, 0.25
CANVAS = (15.60, 17.10 + EXTRA_BOTTOM + ROOM_A + ROOM_C)
COL2 = 7.70                       # left edge of the right-hand column
ROW_TOP = (17.02 + EXTRA_BOTTOM + ROOM_A + ROOM_C,   # y of the panel letters in rows 1-3
           10.80 + EXTRA_BOTTOM + ROOM_C,
           5.50 + EXTRA_BOTTOM)
TITLE_DY = 0.04                   # panel title top, below the panel letter's top
TITLE_X = (0.36, COL2 + 0.36)     # left and right columns
PANEL_TITLES = {
    "A": "Data modalities combined in primary AI research, by theme",
    "B": "Breakdown of primary research papers proposing DTs across NASEM criteria",
    "C": "Papers per year by AI research theme, all article types",
    "D": "Article types within each AI research theme",
    "E": "Cumulative FDA authorizations of cancer-directed AI devices",
    "F": "Authorization pathway by device function",
}

FUNCTION_ROWS = [  # (key prefix in config/device_function_rows.csv, field, label)
    ("R1", "radiology", "Detection and\ndiagnosis aids"),
    ("R2", "radiology", "Triage and\nprioritization"),
    ("R3", "radiology", "Lesion quantification and\nresponse assessment"),
    ("R4", "radiology", "Procedure guidance\nand planning"),
    ("R5", "radiology", "Radiotherapy contouring\nand planning"),
    ("R6", "radiology", "Other"),
    ("P1", "pathology", "Slide image analysis aids"),
    ("P2", "pathology", "Cytology screening systems"),
    ("P3", "pathology", "Sequencing assays"),
]

#: Display names for the pathology devices listed in panel F, matching the names panel E
#: prints beside its pathology line. FDA's own device strings are too long for the gutter.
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


def _r(l, b, w, h):
    return cp._rect(l, b, w, h, CANVAS)


def _clean(ax) -> None:
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xticks([])
    ax.set_yticks([])


def _title(fig, x_in: float, y_in: float, text: str) -> None:
    fig.text(x_in / CANVAS[0], y_in / CANVAS[1], text, fontsize=style.FS_THEME_TITLE,
             fontfamily="serif", fontweight="bold", color=style.INK, va="top", ha="left")


def _labelled_bars(ax, labels, values, vmax, value_text) -> None:
    """Rows with the label written above each bar, so long labels cost no width."""
    n = len(labels)
    for i, (lab, v, vt) in enumerate(zip(labels, values, value_text)):
        y = n - 1 - i
        ax.barh(y, vmax, height=0.34, color="#F2F2F2", zorder=1)
        ax.barh(y, v, height=0.34, color="#3D4147", zorder=2)
        ax.text(0, y + 0.27, lab, fontsize=style.FS_SERIES_LABEL, color=style.INK, va="bottom", ha="left")
        ax.text(vmax, y + 0.27, vt, fontsize=style.FS_BAR_VALUE, color=style.INK, va="bottom", ha="right",
                fontweight="bold")
    ax.set_xlim(0, vmax)
    ax.set_ylim(-0.4, n - 0.1)
    _clean(ax)


def draw_digital_twins(fig, top: float) -> None:
    """Panel B: elements of the definition demonstrated by self-named twins using imaging data.

    The flow chart of paper counts was removed on 2026-12-04 at the author's request; those
    counts are reported in the text.
    """
    el = pd.read_csv(OUT / "dt_elements.csv")
    w, h = CANVAS
    x0 = COL2 + 0.36
    _title(fig, x0, top, PANEL_TITLES["B"])
    n = int(el["of"].iloc[0])
    # The bars start just under the title; the "Elements demonstrated (n twins ...)"
    # subtitle was removed at the author's request, and each bar still prints "k of n".
    ax2 = fig.add_axes([x0 / w, (top - 3.25) / h, (w - 0.35 - x0) / w, 2.80 / h])
    _labelled_bars(ax2, el.label, el.n_papers, n, [f"{v} of {n}" for v in el.n_papers])


def draw_article_types(fig, top: float) -> None:
    """Panel D: article-type mix of the papers counted in panel C."""
    t = pd.read_csv(OUT / "article_types.csv")
    w, h = CANVAS
    x0 = COL2 + 0.36
    _title(fig, x0, top, PANEL_TITLES["D"])
    left, width = x0 + 1.60, 4.30
    ax = fig.add_axes([left / w, (top - 3.30) / h, width / w, 2.50 / h])
    themes = list(style.THEME_ORDER)
    for i, theme in enumerate(themes):
        y = len(themes) - 1 - i
        sub = t[t.theme == theme].set_index("article_type").n_papers
        total = int(sub.sum())
        x = 0.0
        for k, c in zip(TYPES, TYPE_COLORS):
            share = 100 * sub[k] / total if total else 0
            ax.barh(y, share, left=x, height=0.6, color=c, edgecolor="#5C6068", linewidth=0.5)
            if k == TYPES[0]:
                ax.text(share / 2, y, f"{share:.0f}%", fontsize=style.FS_BAR_VALUE, color="white",
                        va="center", ha="center")
            x += share
        ax.text(-2.5, y, style.theme_label(theme).replace("Digital\ntwins", "Digital twins"),
                fontsize=style.FS_SERIES_LABEL, color=style.INK, va="center", ha="right", linespacing=1.1)
        ax.text(102, y, f"n = {total:,}", fontsize=style.FS_BAR_VALUE, color=style.SUBTLE,
                va="center", ha="left")
    ax.set_xlim(0, 100)
    ax.set_ylim(-0.5, len(themes) - 0.5)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.set_yticks([])
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.tick_params(labelsize=style.FS_TICK, colors=style.INK, length=3)
    ax.set_xlabel("% of theme's papers", fontsize=style.FS_AXIS_LABEL, color=style.SUBTLE, style="italic")
    handles = [plt.Rectangle((0, 0), 1, 1, facecolor=c, edgecolor="#5C6068", linewidth=0.5)
               for c in TYPE_COLORS]
    fig.legend(handles, TYPES, loc="upper left", bbox_to_anchor=(left / w, (top - 0.38) / h), ncol=4,
               frameon=False, fontsize=style.FS_NOTE, handlelength=1.0, columnspacing=1.1,
               handletextpad=0.4, borderaxespad=0)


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


#: Where each pathway's column sits in the pathology device grid, on the 0-100 axis the
#: radiology bars share, so the columns fall under thirds of the bars above them.
PATHWAY_COLUMN = {"510(k)": 100 / 6, "De Novo": 50.0, "PMA": 500 / 6}
RAD_PITCH = 0.31     # inches per radiology bar row
PATH_PITCH = 0.195   # inches per pathology text line
CLASS_GAP = 0.40     # extra lines between pathology classes


def draw_pathway(fig, top: float) -> None:
    """Panel F: radiology as pathway shares by device function; pathology device by device.

    Radiology has 193 devices, so its rows stay normalized stacked bars. Pathology has
    eight, so each is listed by name under its device class, with a marker and decision
    year in the column of the pathway it was authorized through (Reviewer comment on
    device classes; replaces a device-level supplementary table).
    """
    t = pathway_by_function()
    t.to_csv(OUT / "pathway_by_function.csv")
    devices = pathology_devices()
    by_class = devices.pivot_table(index="key", columns="pathway", values="submission_number",
                                   aggfunc="count", fill_value=0)
    for key in by_class.index:   # the grid and the pathway table must count the same devices
        for pathway in clinops_style.PATHWAY_ORDER:
            listed = int(by_class.loc[key].get(pathway, 0))
            if listed != int(t.loc[key, pathway]):
                raise ValueError(f"{key} {pathway}: {listed} devices listed, {t.loc[key, pathway]} counted")

    w, h = CANVAS
    x0 = COL2 + 0.36
    _title(fig, x0, top, PANEL_TITLES["F"])
    left, width = x0 + 2.25, 3.95
    deep_path = clinops_style.DOMAIN_COLORS_DEEP["pathology"]
    fill_path = clinops_style.DOMAIN_COLORS["pathology"]

    # ---- radiology: one normalized stacked bar per device function
    rad_rows = [r for r in FUNCTION_ROWS if r[1] == "radiology"]
    n_rad = len(rad_rows)
    rad_top = top - 0.45
    rad_h = n_rad * RAD_PITCH
    ax = fig.add_axes([left / w, (rad_top - rad_h) / h, width / w, rad_h / h])
    for i, (key, field, label) in enumerate(rad_rows):
        y = n_rad - 1 - i
        fill = clinops_style.DOMAIN_COLORS[field]
        deep = clinops_style.DOMAIN_COLORS_DEEP[field]
        counts = t.loc[key]
        total = int(counts.sum())
        x = 0.0
        for pathway in clinops_style.PATHWAY_ORDER:
            c = int(counts[pathway])
            if not c:
                continue
            share = 100 * c / total
            hatch = clinops_style.PATHWAY_HATCH.get(pathway) or None
            ax.barh(y, share, left=x, height=0.62, facecolor=style.HATCH_GROUND if hatch else fill,
                    edgecolor=deep if hatch else fill, hatch=hatch, linewidth=0.8)
            if share >= 6:
                ax.text(x + share / 2, y, str(c), fontsize=style.FS_BAR_VALUE, va="center", ha="center",
                        color=style.INK if hatch else "white",
                        bbox=dict(facecolor="white", edgecolor="none", pad=0.6) if hatch else None)
            x += share
        ax.text(-2.0, y, label, fontsize=style.FS_SERIES_LABEL, color=style.INK, va="center", ha="right",
                linespacing=1.05)
        ax.text(102, y, f"n = {total}", fontsize=style.FS_BAR_VALUE, color=style.SUBTLE, va="center", ha="left")
    ax.text(-56, (n_rad - 1) / 2, clinops_style.DOMAIN_LABELS.get("radiology", "Radiology"), rotation=90,
            fontsize=style.FS_SERIES_LABEL, fontweight="bold",
            color=clinops_style.DOMAIN_COLORS_DEEP["radiology"], va="center", ha="center")
    ax.set_xlim(0, 100)
    ax.set_ylim(-0.5, n_rad - 0.5)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.set_yticks([])
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.tick_params(labelsize=style.FS_TICK, colors=style.INK, length=3)
    ax.set_xlabel("% of each row's authorizations", fontsize=style.FS_AXIS_LABEL, color=style.SUBTLE,
                  style="italic")

    # ---- pathology: one line per device under its class, marker in its pathway's column
    lines: list[tuple[str, object, float]] = []   # (kind, payload, y)
    y = 0.0
    for key, field, label in (r for r in FUNCTION_ROWS if r[1] == "pathology"):
        members = devices[devices.key == key]
        lines.append(("class", (label, len(members)), y))
        y -= 1
        for dev in members.itertuples():
            lines.append(("device", dev, y))
            y -= 1
        y -= CLASS_GAP
    y_low = y + CLASS_GAP + 1 - 0.5          # half a line below the last device
    y_high = 0.5
    path_h = (y_high - y_low) * PATH_PITCH
    key_gap = 0.62                            # from the radiology axis to the column key
    path_top = rad_top - rad_h - key_gap - 0.22
    ax2 = fig.add_axes([left / w, (path_top - path_h) / h, width / w, path_h / h])
    ax2.set_xlim(0, 100)
    ax2.set_ylim(y_low, y_high)
    _clean(ax2)

    # Column key, which is also the pathway legend for the radiology bars above it.
    key_y = y_high + 0.20 / PATH_PITCH
    for pathway, col in PATHWAY_COLUMN.items():
        hatch = clinops_style.PATHWAY_HATCH.get(pathway) or None
        ax2.add_patch(plt.Rectangle((col - 10.5, key_y - 0.32), 4.2, 0.64, clip_on=False,
                                    facecolor=style.HATCH_GROUND if hatch else style.BAR_FILL,
                                    edgecolor=style.HATCH_LINE if hatch else style.BAR_FILL,
                                    hatch=hatch, linewidth=0.8))
        ax2.text(col - 4.8, key_y, clinops_style.PATHWAY_LABELS.get(pathway, pathway),
                 fontsize=style.FS_NOTE, color=style.INK, va="center", ha="left", clip_on=False)
    for x in (100 / 3, 200 / 3):
        ax2.plot([x, x], [y_low, y_high], color=style.INK_LIGHT, linewidth=0.7, zorder=0)

    for kind, payload, yy in lines:
        if kind == "class":
            label, n = payload
            ax2.text(-2.0, yy, label, fontsize=style.FS_SERIES_LABEL, color=deep_path, fontweight="bold",
                     va="center", ha="right")
            ax2.text(102, yy, f"n = {n}", fontsize=style.FS_BAR_VALUE, color=style.SUBTLE,
                     va="center", ha="left")
            continue
        dev = payload
        col = PATHWAY_COLUMN[dev.pathway]
        ax2.plot([0, 100], [yy, yy], color="#EDEDED", linewidth=0.6, zorder=0)
        ax2.text(-2.0, yy, dev.name, fontsize=style.FS_SERIES_LABEL, color=style.INK, va="center", ha="right")
        # A box styled exactly like that pathway's bar segment, so the hatching reads the
        # same in both halves of the panel.
        hatch = clinops_style.PATHWAY_HATCH.get(dev.pathway) or None
        ax2.add_patch(plt.Rectangle((col - 6.0, yy - 0.34), 5.0, 0.68, zorder=3, clip_on=False,
                                    facecolor=style.HATCH_GROUND if hatch else fill_path,
                                    edgecolor=deep_path if hatch else fill_path, hatch=hatch,
                                    linewidth=0.8))
        ax2.text(col + 0.6, yy, str(dev.year), fontsize=style.FS_BAR_VALUE, color=style.INK,
                 va="center", ha="left")
    ax2.text(-56, (lines[0][2] + lines[-1][2]) / 2, clinops_style.DOMAIN_LABELS.get("pathology", "Pathology"),
             rotation=90, fontsize=style.FS_SERIES_LABEL, fontweight="bold", color=deep_path,
             va="center", ha="center")


def _panel_e_overrides() -> None:
    """Panel E without per-device labels: panel F now lists the pathology devices.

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


def build(*, prepare_tables: bool = False) -> Path:
    if prepare_tables:
        prepare()
    style.THEME_LABELS["clinical_fda"] = "Clinical evidence /\nauthorization"
    for key in list(style.SERIES_END_LABELS):
        if key[0] == "clinical_fda":
            style.SERIES_END_LABELS[key] = f"Clinical evidence /\nauthorization ({key[1]})"
    # A theme with very few combinations (digital twins: two) gets a block only as wide as
    # its own columns. The sibling sizes a block to its caption, so the caption is shortened
    # and the title wrapped for such a block; otherwise it is mostly empty space.
    _note = trends_a.block_note_text
    trends_a.block_note_text = lambda sm: (f"n = {sm.total_papers:,}" if 0 < sm.total_sets <= 3 else _note(sm))
    style.THEME_LABELS["digital_twins"] = "Digital\ntwins"
    trends_data = trends_io.load_figure_data(OUT)
    clinops_data = clinops_io.load_figure_data(cp.DEFAULT_CLINOPS_INPUT)
    _panel_e_overrides()
    w, h = CANVAS
    FIG.mkdir(exist_ok=True)
    with plt.rc_context(style.rc_params()):
        fig = plt.figure(figsize=CANVAS)
        trends_a.draw(fig, trends_data.combinations, _r(1.780, ROW_TOP[0] - 0.06 - ROOM_A - 5.54, 5.795, 5.54),
                      top_n=trends_a.DEFAULT_TOP_N, scale=trends_a.DEFAULT_BAR_SCALE)             # A
        draw_digital_twins(fig, ROW_TOP[0] - TITLE_DY)                                                # B
        style.THEME_LABELS["digital_twins"] = "Digital twins"
        trends_b.draw(fig, trends_data.theme_years, _r(0.720, ROW_TOP[1] - 0.45 - ROOM_C - 4.184, 5.295, 4.184))  # C
        draw_article_types(fig, ROW_TOP[1] - TITLE_DY)                                                # D
        panel_e = clinops_a.draw(fig, clinops_data.cumulative, clinops_data.authorizations,
                       _r(0.62, 0.75 + EXTRA_BOTTOM, 4.85, 4.35), partial_year=clinops_plot.partial_year(clinops_data),
                       title_x=-(0.62 - 0.36) / 4.85)                                             # E
        panel_e.ax.set_title("", loc="left")   # replaced by the figure-level title below
        draw_pathway(fig, ROW_TOP[2] - TITLE_DY)                                                      # F
        for i, letter in enumerate("ACE"):   # B, D and F title themselves
            _title(fig, TITLE_X[0], ROW_TOP[i] - TITLE_DY, PANEL_TITLES[letter])
        for i, letter in enumerate("ABCDEF"):
            fig.text((0.09 if i % 2 == 0 else COL2 + 0.09) / w, ROW_TOP[i // 2] / h, letter,
                     fontsize=style.FS_PANEL_LETTER, fontfamily="serif", fontweight="bold",
                     color=style.INK, va="top", ha="left")
        for ext, kw in (("pdf", {}), ("png", {"dpi": 170}), ("svg", {})):
            fig.savefig(FIG / f"figure3_v2.{ext}", **kw)
        plt.close(fig)
    return FIG / "figure3_v2.png"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="fig3v2.build", description=__doc__.splitlines()[0])
    ap.add_argument("--prepare", action="store_true",
                    help="rebuild data/processed/figure/ before drawing (see module docstring)")
    print(build(prepare_tables=ap.parse_args(argv).prepare))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

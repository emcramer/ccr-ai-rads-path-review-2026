"""Figure 3 v2 at print size: 7 in wide, 11 pt labels, 9 pt axis ticks.

The canvas is the page width, so a size on screen at 100% is the size in print. Height is
whatever the panels need; it is printed at the end so the layout decision can be made from
the drawn figure.

Layout (reading order kept):  A full width / B | C / D | E / F full width.

Differences from fig3v2.build, all to buy type size:
* A shows 6 combinations per theme and shortens two long row labels.
* C and E are drawn here, with a key below the plot instead of end-of-line labels.
  E numbers the pathology devices; the legend names them.
* B, D and F write each row's name and count above its bar.

Usage (from figures/, same PYTHONPATH as fig3v2.build):

    python -m fig3v2.build_big
"""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

import clinops.plot as clinops_plot
import clinops.plotting as cs
import combined.plot as cp
from clinops.plotting import io as clinops_io
from clinops.plotting import panel_a as clinops_a
from trends.plotting import io as trends_io
from trends.plotting import panel_a as trends_a
from trends.plotting import panel_b as trends_b
from trends.plotting import style

from fig3v2 import build as base

W = 7.0                 # page width, inches
L, T, LETTER = 11.0, 9.0, 14.0   # label, tick and panel-letter sizes, points
M = 0.10                # outer margin
GUT = 0.30              # gutter between the two columns
COLW = (W - 2 * M - GUT) / 2
X2 = M + COLW + GUT     # left edge of the right-hand column
GAP = 0.28              # clearance between rows of panels
TOP_N = 6

# Heights in inches, top to bottom.
H_A, H_BC, H_DE, H_F = 5.35, 4.75, 4.30, 3.05
H = M + H_A + GAP + H_BC + GAP + H_DE + GAP + H_F + M

THEME_SHORT = {"foundation_models": "Foundation models", "multimodal_integration": "Multi-modal",
               "digital_twins": "Digital twins", "clinical_fda": "Clinical evidence",
               "virtual_staining": "Virtual staining", "agentic_ai": "Agentic systems"}
FIELD_KEY = [("radiology", "Radiology"), ("pathology", "Pathology"), ("both", "Both"), ("all", "All fields")]
ROWS_F = [(k, f, lab.replace("\n", " ")) for k, f, lab in base.FUNCTION_ROWS]


def _ax(fig, left, top, w, h):
    """Axes from inches, measured from the top-left corner of the canvas."""
    return fig.add_axes([left / W, (H - top - h) / H, w / W, h / H])


def _text(fig, x, top, s, size=L, **kw):
    kw.setdefault("color", style.INK)
    kw.setdefault("va", "top")
    kw.setdefault("ha", "left")
    return fig.text(x / W, (H - top) / H, s, fontsize=size, **kw)


def _title(fig, x, top, s):
    _text(fig, x, top, s, fontfamily="serif", fontweight="bold")


def _letter(fig, x, top, s):
    _text(fig, x, top, s, size=LETTER, fontfamily="serif", fontweight="bold")


def _bare(ax):
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xticks([])
    ax.set_yticks([])


def _axis_style(ax, xlabel=None, ylabel=None):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(style.RULE)
        ax.spines[s].set_linewidth(0.6)
    ax.tick_params(labelsize=T, colors=style.SUBTLE, length=2.5, pad=2)
    if xlabel:
        ax.set_xlabel(xlabel, fontsize=L, color=style.SUBTLE, style="italic", labelpad=2)
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=L, color=style.SUBTLE, style="italic", labelpad=2)


# ------------------------------------------------------------------ panels

def panel_a(fig, top, data):
    _letter(fig, M, top, "A")
    gutter = 1.42                      # row labels sit left of the matrix
    left = M + gutter
    rect = (left / W, (H - top - H_A) / H, (W - left - 0.42) / W, (H_A - 0.02) / H)
    trends_a.draw(fig, data.combinations, rect, top_n=TOP_N, scale=trends_a.DEFAULT_BAR_SCALE)


def _stacked_rows(ax, rows, vmax=100.0, pitch=1.0):
    """Rows of (label, value_text, [(width, facecolor, edgecolor, hatch, inner_text, inner_color)])."""
    n = len(rows)
    for i, (label, value_text, segs) in enumerate(rows):
        y = (n - 1 - i) * pitch
        x = 0.0
        for width, face, edge, hatch, inner, inner_color in segs:
            ax.barh(y, width, left=x, height=0.36 * pitch, facecolor=face, edgecolor=edge, hatch=hatch,
                    linewidth=0.6, zorder=2)
            if inner:
                ax.text(x + width / 2, y, inner, fontsize=T, color=inner_color, va="center", ha="center",
                        zorder=3, bbox=dict(facecolor="white", edgecolor="none", pad=0.4) if hatch else None)
            x += width
        ax.text(0, y + 0.24 * pitch, label, fontsize=L, color=style.INK, va="bottom", ha="left")
        ax.text(vmax, y + 0.24 * pitch, value_text, fontsize=L, color=style.SUBTLE, va="bottom", ha="right")
    ax.set_xlim(0, vmax)
    ax.set_ylim(-0.30 * pitch, (n - 1) * pitch + 0.72 * pitch)


def panel_b(fig, top):
    """Element bars only. The paper counts leading to these twins are given in the text."""
    _letter(fig, M, top, "B")
    el = pd.read_csv(base.OUT / "dt_elements.csv")
    x0 = M + 0.02
    _title(fig, x0 + 0.28, top + 0.03, "Digital Twins vs. NASEM Definition")
    n = int(el["of"].iloc[0])
    _text(fig, x0, top + 0.42, f"Elements shown by the {n} imaging-based twins", color=style.SUBTLE)
    ax2 = _ax(fig, x0, top + 0.70, COLW - 0.04, 2.75)
    rows = [(r.label, f"{r.n_papers} of {n}",
             [(100 * r.n_papers / n, "#3D4147", "#3D4147", None, "", ""),
              (100 - 100 * r.n_papers / n, "#F2F2F2", "#F2F2F2", None, "", "")]) for r in el.itertuples()]
    _stacked_rows(ax2, rows)
    _bare(ax2)


def _line(ax, x, y, colour, dash, marker, partial_year):
    done = x <= (partial_year - 1 if partial_year else x.max())
    ax.plot(x[done], y[done], color=colour, linestyle=dash, linewidth=1.3, marker=marker, markersize=2.8,
            markeredgewidth=0, zorder=3)
    if partial_year and done.sum() and (~done).any():
        k = int(done.sum())
        ax.plot(x[k - 1:k + 1], y[k - 1:k + 1], color=colour, linestyle=(0, (1.2, 1.2)), linewidth=1.0, zorder=3)
        ax.plot(x[~done], y[~done], color=colour, linestyle="none", marker=marker, markersize=3.4,
                markerfacecolor="white", markeredgecolor=colour, markeredgewidth=0.8, zorder=4)


def panel_c(fig, top, data):
    _letter(fig, X2, top, "C")
    ty = data.theme_years
    upper, lower = trends_b._partition(ty)
    years = sorted(int(v) for v in ty.year.unique())
    partial = next((int(v) for v in ty.loc[ty.partial_year == 1, "year"].unique()), None)
    _title(fig, X2 + 0.30, top + 0.03, "Papers per Year by Theme")
    left, w = X2 + 0.52, COLW - 0.58
    ph = 1.22
    axes = []
    for i, series in enumerate((upper, lower)):
        ax = _ax(fig, left, top + 0.40 + i * (ph + 0.20), w, ph)
        if partial:
            ax.axvspan(partial - 0.5, partial + 0.5, color=style.PARTIAL_BAND, linewidth=0, zorder=0)
        for theme, domain in series:
            f = trends_b._series_frame(ty, theme, domain)
            if f.empty:
                continue
            _line(ax, f.year.to_numpy(), f.n_papers.to_numpy(), style.series_color(theme, domain),
                  style.series_dash(theme, domain), style.series_marker(theme, domain), partial)
        ax.set_xlim(years[0] - 0.4, years[-1] + 0.5)
        ax.set_ylim(bottom=0)
        ax.yaxis.grid(True, color="#E8E8E8", linewidth=0.5)
        ax.set_axisbelow(True)
        _axis_style(ax)
        ax.set_xticks(years[::2])
        ax.set_xticklabels([] if i == 0 else [str(y) for y in years[::2]], rotation=45, ha="right",
                           rotation_mode="anchor")
        axes.append(ax)
    fig.text((left - 0.44) / W, (H - top - 0.40 - ph - 0.06) / H, "Papers per year", rotation=90, fontsize=L,
             color=style.SUBTLE, style="italic", va="center", ha="center")
    themes = [Line2D([], [], color=style.INK, linestyle=style.series_dash(t, "all"), linewidth=1.3,
                     label=THEME_SHORT[t]) for t in style.THEME_ORDER]
    fields = [Line2D([], [], color=style.DOMAIN_COLORS[d], linestyle="none", marker=style.DOMAIN_MARKERS[d],
                     markersize=5, label=lab) for d, lab in FIELD_KEY]
    ky = (H - top - 0.40 - 2 * ph - 0.20 - 0.62) / H
    kw = dict(loc="upper left", ncol=1, frameon=False, fontsize=L, handletextpad=0.4, labelspacing=0.22,
              borderaxespad=0, labelcolor=style.INK)
    fig.legend(handles=themes, bbox_to_anchor=(X2 / W, ky), handlelength=2.0, **kw)
    fig.legend(handles=fields, bbox_to_anchor=((X2 + 2.15) / W, ky), handlelength=1.0, **kw)


def panel_d(fig, top):
    _letter(fig, M, top, "D")
    t = pd.read_csv(base.OUT / "article_types.csv")
    x0 = M + 0.02
    _title(fig, x0 + 0.28, top + 0.03, "Article Types by Theme")
    handles = [plt.Rectangle((0, 0), 1, 1, facecolor=c, edgecolor="#5C6068", linewidth=0.5)
               for c in base.TYPE_COLORS]
    fig.legend(handles, ["Primary research", "Review", "Editorial, letter", "Other"], loc="upper left",
               bbox_to_anchor=(x0 / W, (H - top - 0.36) / H), ncol=2, frameon=False, fontsize=L,
               handlelength=1.0, columnspacing=0.8, handletextpad=0.4, labelspacing=0.2, borderaxespad=0)
    ax = _ax(fig, x0, top + 0.86, COLW - 0.04, H_DE - 0.86 - 0.42)
    rows = []
    for theme in style.THEME_ORDER:
        sub = t[t.theme == theme].set_index("article_type").n_papers
        total = int(sub.sum())
        segs = []
        for k, c in zip(base.TYPES, base.TYPE_COLORS):
            share = 100 * sub[k] / total if total else 0
            segs.append((share, c, "#5C6068", None, f"{share:.0f}%" if k == base.TYPES[0] else "", "white"))
        rows.append((THEME_SHORT[theme], f"n = {total:,}", segs))
    _stacked_rows(ax, rows)
    _axis_style(ax, xlabel="% of theme's papers")
    ax.spines["left"].set_visible(False)
    ax.set_yticks([])
    ax.set_xticks([0, 25, 50, 75, 100])


def panel_e(fig, top, clin):
    _letter(fig, X2, top, "E")
    _title(fig, X2 + 0.30, top + 0.03, "Cumulative FDA Authorizations")
    cum = clin.cumulative
    partial = clinops_plot.partial_year(clin)
    left, w, ph = X2 + 0.52, COLW - 0.62, 2.45
    ax = _ax(fig, left, top + 0.42, w, ph)
    years = sorted(int(v) for v in cum.year.unique())
    if partial:
        ax.axvspan(partial - 0.5, partial + 0.5, color=style.PARTIAL_BAND, linewidth=0, zorder=0)
    for cat in cs.CATEGORY_ORDER:
        f = clinops_a._series_frame(cum, cat)
        f = f[f.cumulative_count >= 1]
        _line(ax, f.year.to_numpy(), f.cumulative_count.to_numpy(), cs.CATEGORY_COLORS[cat],
              cs.CATEGORY_DASHES[cat], cs.CATEGORY_MARKERS[cat], partial)
    # Pathology devices: numbered in decision order; the legend names them.
    dev = clinops_a._pathology_devices(clin.authorizations).reset_index(drop=True)
    path = clinops_a._series_frame(cum, "pathology").set_index("year").cumulative_count
    for year, grp in dev.groupby("year"):
        idx = [i + 1 for i in grp.index]
        tag = str(idx[0]) if len(idx) == 1 else f"{idx[0]}–{idx[-1]}"
        ax.annotate(tag, (year, path.loc[year]), xytext=(5, 6) if year < 2000 else (-4, 5),
                    textcoords="offset points", fontsize=T, color=cs.DOMAIN_COLORS_DEEP["pathology"],
                    ha="left" if year < 2000 else "right", va="bottom", fontweight="bold", zorder=6,
                    bbox=dict(facecolor="white", edgecolor="none", pad=0.5))
    ax.set_yscale("log")
    ax.set_ylim(0.8, 200)
    ax.set_yticks([1, 2, 5, 10, 20, 50, 100])
    ax.set_yticklabels(["1", "2", "5", "10", "20", "50", "100"])
    ax.minorticks_off()
    ax.set_xlim(years[0] - 0.8, years[-1] + 0.8)
    ax.set_xticks([y for y in years if y % 5 == 0])
    ax.yaxis.grid(True, color="#E8E8E8", linewidth=0.5)
    ax.set_axisbelow(True)
    _axis_style(ax, xlabel="Decision year", ylabel="Authorizations (log)")
    labels = {"radiology_cancer_detection": "Radiology: detection", "radiology_radiation_therapy":
              "Radiology: treatment planning", "pathology": "Pathology (numbered devices)"}
    handles = [Line2D([], [], color=cs.CATEGORY_COLORS[c], linestyle=cs.CATEGORY_DASHES[c], linewidth=1.3,
                      marker=cs.CATEGORY_MARKERS[c], markersize=3.5, label=labels[c]) for c in cs.CATEGORY_ORDER]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(X2 / W, (H - top - 0.42 - ph - 0.62) / H),
               ncol=1, frameon=False, fontsize=L, handlelength=2.4, handletextpad=0.5, labelspacing=0.22,
               borderaxespad=0, labelcolor=style.INK)
    names = [cs.DEVICE_LABELS.get(s, d).replace("\n", " ") for s, d in zip(dev.submission_number, dev.device)]
    (base.OUT / "panel_e_devices.txt").write_text(
        "\n".join(f"{i + 1}. {' '.join(n.split())}" for i, n in enumerate(names)) + "\n")


def panel_f(fig, top):
    _letter(fig, M, top, "F")
    t = base.pathway_by_function()
    x0 = M + 0.02
    _title(fig, x0 + 0.28, top + 0.03, "Authorization Pathway by Device Function")
    handles = [plt.Rectangle((0, 0), 1, 1,
                             facecolor=style.HATCH_GROUND if cs.PATHWAY_HATCH.get(p) else style.BAR_FILL,
                             edgecolor=style.HATCH_LINE if cs.PATHWAY_HATCH.get(p) else style.BAR_FILL,
                             hatch=cs.PATHWAY_HATCH.get(p) or None) for p in cs.PATHWAY_ORDER]
    fig.legend(handles, [cs.PATHWAY_LABELS.get(p, p) for p in cs.PATHWAY_ORDER], loc="upper right",
               bbox_to_anchor=((W - M) / W, (H - top - 0.02) / H), ncol=3, frameon=False, fontsize=L,
               handlelength=1.5, columnspacing=1.0, handletextpad=0.4, borderaxespad=0)
    # Two blocks side by side so nine rows cost five rows of height.
    blocks = [("radiology", [r for r in ROWS_F if r[1] == "radiology"][:3]),
              ("radiology", [r for r in ROWS_F if r[1] == "radiology"][3:]),
              ("pathology", [r for r in ROWS_F if r[1] == "pathology"])]
    bw = (W - 2 * M - 2 * 0.30) / 3
    for j, (field, items) in enumerate(blocks):
        bx = x0 + j * (bw + 0.30)
        head = {0: "Radiology", 1: "Radiology (continued)", 2: "Pathology"}[j]
        _text(fig, bx, top + 0.42, head, color=cs.DOMAIN_COLORS_DEEP[field], fontweight="bold")
        ax = _ax(fig, bx, top + 0.66, bw, H_F - 0.66 - 0.44)
        fill, deep = cs.DOMAIN_COLORS[field], cs.DOMAIN_COLORS_DEEP[field]
        rows = []
        for key, _, label in items:
            counts = t.loc[key]
            total = int(counts.sum())
            segs = []
            for p in cs.PATHWAY_ORDER:
                c = int(counts[p])
                if not c:
                    continue
                hatch = cs.PATHWAY_HATCH.get(p) or None
                share = 100 * c / total
                segs.append((share, style.HATCH_GROUND if hatch else fill, deep if hatch else fill, hatch,
                             str(c) if share >= 9 else "", style.INK if hatch else "white"))
            rows.append((_wrap(label), f"n = {total}", segs))
        while len(rows) < 3:
            rows.append(("", "", []))
        _stacked_rows(ax, rows)
        _axis_style(ax, xlabel="% of row" if j == 1 else None)
        ax.spines["left"].set_visible(False)
        ax.set_yticks([])
        ax.set_xticks([0, 50, 100])
        ax.set_xticklabels(["0", "50", "100"])
        ax.get_xticklabels()[-1].set_ha("right")   # keep the last tick label on the canvas


def _wrap(label: str) -> str:
    short = {"Lesion quantification and response assessment": "Quantification",
             "Radiotherapy contouring and planning": "Radiotherapy planning",
             "Procedure guidance and planning": "Procedure guidance",
             "Detection and diagnosis aids": "Detection, diagnosis",
             "Triage and prioritization": "Triage",
             "Slide image analysis aids": "Slide image analysis",
             "Cytology screening systems": "Cytology screening"}
    return short.get(label, label)


def build() -> Path:
    base.prepare()
    saved = {k: getattr(style, k) for k in dir(style) if k.startswith("FS_")}
    labels = dict(style.THEME_LABELS), dict(style.MODALITY_LABELS)
    note = trends_a.block_note_text
    min_fs = trends_a._MIN_LEGIBLE_VALUE_FS
    try:
        for k in saved:
            setattr(style, k, L)
        style.FS_TICK = T
        style.FS_BAR_VALUE = T
        style.FS_PANEL_LETTER = LETTER
        style.THEME_LABELS.update({"clinical_fda": "Clinical\nevidence", "digital_twins": "Digital\ntwins",
                                   "foundation_models": "Foundation\nmodels",
                                   "multimodal_integration": "Multi-modal\nintegration"})
        style.MODALITY_LABELS.update({"spatial_transcriptomics": "Spatial transcript.",
                                      "clinical_data": "Other clinical data"})
        trends_a.block_note_text = lambda sm: f"n = {sm.total_papers:,}"
        min_fs, trends_a._MIN_LEGIBLE_VALUE_FS = trends_a._MIN_LEGIBLE_VALUE_FS, T   # stand values on end at 9 pt
        trends_data = trends_io.load_figure_data(base.OUT)
        clin = clinops_io.load_figure_data(cp.DEFAULT_CLINOPS_INPUT)
        with plt.rc_context(style.rc_params()):
            fig = plt.figure(figsize=(W, H))
            y = M
            panel_a(fig, y, trends_data)
            y += H_A + GAP
            panel_b(fig, y)
            panel_c(fig, y, trends_data)
            y += H_BC + GAP
            panel_d(fig, y)
            panel_e(fig, y, clin)
            y += H_DE + GAP
            panel_f(fig, y)
            fig.canvas.draw()
            margin, overflows = clinops_plot.measure_margin(fig)
            sizes = sorted({round(t.get_fontsize(), 1) for t in fig.findobj(plt.Text) if t.get_text().strip()})
            for ext, kw in (("pdf", {}), ("png", {"dpi": 300}), ("svg", {})):
                fig.savefig(base.FIG / f"figure3_v2_biggerfont.{ext}", **kw)
            plt.close(fig)
    finally:
        for k, v in saved.items():
            setattr(style, k, v)
        style.THEME_LABELS.clear(); style.THEME_LABELS.update(labels[0])
        style.MODALITY_LABELS.clear(); style.MODALITY_LABELS.update(labels[1])
        trends_a.block_note_text = note
        trends_a._MIN_LEGIBLE_VALUE_FS = min_fs
    print(f"canvas {W:.2f} x {H:.2f} in; type sizes drawn (pt): {sizes}; least margin {margin:.3f} in")
    for text, amount in overflows[:12]:
        print(f"  OFF CANVAS by {-amount:.3f} in: {text!r}")
    return base.FIG / "figure3_v2_biggerfont.png"


if __name__ == "__main__":
    print(build())

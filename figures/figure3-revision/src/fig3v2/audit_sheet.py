"""Build a blind human-audit workbook with a dropdown in every answer cell.

Input: a CSV with at least ``pmid``, ``title``, ``abstract``.
Output: an .xlsx with two sheets:

* ``Audit``: one row per paper; every answer column is a dropdown, so no label is typed.
* ``Key``: what each column means, taken from config/criteria.yaml.

Usage (from figures/figure3-revision, ~/.venvs/ccr-trends):

    python -m fig3v2.audit_sheet --sample <sample.csv> --out data/audit/audit_sheet.xlsx
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd
import yaml
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[2]

YES_NO = ["yes", "no", "unsure"]
THEMES = [
    ("foundation_models", "Foundation model"),
    ("multimodal_integration", "Multimodal integration"),
    ("digital_twins", "Digital twin"),
    ("clinical_fda", "Clinical evidence / authorization"),
    ("virtual_staining", "Virtual staining"),
    ("agentic_ai", "Agentic AI"),
]
DT_ROUTE = ["not a twin", "A: calls itself a twin", "B: meets NASEM definition", "A and B"]
TIERS = ["none", "T1 retrospective, single source", "T2 external validation", "T3 reader study",
         "T4 prospective", "T5 randomized trial", "T6 authorization / LDT"]
MODALITIES = [
    ("he_histology", "H&E histology"), ("ihc", "IHC"),
    ("spatial_proteomics", "Spatial proteomics"),
    ("spatial_transcriptomics", "Spatial transcriptomics"),
    ("spatial_metabolomics", "Spatial metabolomics"),
    ("pathology_report", "Pathology report"),
    ("mri", "MRI"), ("ct", "CT"), ("pet", "PET"), ("ultrasound", "Ultrasound"),
    ("mammography", "Mammography"), ("xray", "Radiography"),
    ("radiology_report", "Radiology report"),
    ("genomics", "Molecular (bulk)"),
    ("clinical_data", "Other structured clinical data"),
    ("other", "Other data"),
]
USED = ["used", "unsure"]   # blank = not used

HEAD_FILL = {"gate": "D9D9D9", "theme": "CFE2F3", "detail": "FFF2CC", "mod": "EAD1DC", "note": "FFFFFF"}


def build(sample: pd.DataFrame, out: Path) -> None:
    crit = yaml.safe_load((ROOT / "config" / "criteria.yaml").read_text())
    wb = Workbook()
    ws = wb.active
    ws.title = "Audit"

    cols = [("item", None, "note"), ("pmid", None, "note"), ("title", None, "note"),
            ("abstract", None, "note"),
            ("Primary research?", YES_NO, "gate"), ("About cancer?", YES_NO, "gate")]
    cols += [(label + "?", YES_NO, "theme") for _, label in THEMES]
    cols += [("Digital twin route", DT_ROUTE, "detail"), ("Clinical evidence tier", TIERS, "detail")]
    cols += [(label, USED, "mod") for _, label in MODALITIES]
    cols += [("Note (optional)", None, "note")]

    for j, (name, _, kind) in enumerate(cols, start=1):
        c = ws.cell(row=1, column=j, value=name)
        c.font = Font(bold=True)
        c.fill = PatternFill("solid", fgColor=HEAD_FILL[kind])
        c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center",
                                text_rotation=90 if kind == "mod" else 0)
    ws.row_dimensions[1].height = 150

    n = len(sample)
    for i, r in enumerate(sample.itertuples(index=False), start=2):
        ws.cell(row=i, column=1, value=i - 1)
        ws.cell(row=i, column=2, value=str(r.pmid))
        ws.cell(row=i, column=3, value=r.title).alignment = Alignment(wrap_text=True, vertical="top")
        ab = r.abstract if isinstance(r.abstract, str) else "(no abstract; title only)"
        ws.cell(row=i, column=4, value=ab).alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[i].height = 230

    for j, (name, choices, kind) in enumerate(cols, start=1):
        letter = get_column_letter(j)
        ws.column_dimensions[letter].width = {"title": 34, "abstract": 95, "pmid": 11, "item": 5}.get(
            name, 5 if kind == "mod" else 16 if kind in ("theme", "gate") else 26)
        if choices:
            dv = DataValidation(type="list", formula1='"' + ",".join(choices) + '"',
                                allow_blank=True, showErrorMessage=True,
                                errorTitle="Pick from the list",
                                error="Choose one of the dropdown options.")
            ws.add_data_validation(dv)
            dv.add(f"{letter}2:{letter}{n + 1}")
    ws.freeze_panes = "E2"

    key = wb.create_sheet("Key")
    rows = [("HOW TO FILL", "Every answer cell is a dropdown. Leave a modality cell blank if the "
             "paper does not use it. Judge from the title and abstract only.")]
    rows += [("Primary research?", crit["shared"]["G1"]["text"]),
             ("About cancer?", crit["shared"]["G2"]["text"]),
             ("Modality 'used'", crit["shared"]["G4"]["text"])]
    for k, label in THEMES:
        th = crit["themes"][k]
        req = {**th.get("required", {}), **th.get("route_A", {}), **th.get("route_B", {})}
        rows.append((label + "?", th["definition"]))
        rows += [(f"   {i}", t) for i, t in req.items()]
        rows += [("   exclude", "; ".join(th.get("exclude", [])))]
    rows += [(f"Tier {t}", d) for t, d in crit["themes"]["clinical_fda"]["tiers"].items()]
    rows += [("Other structured clinical data",
              "Demographics, stage, routine labs, vital signs. Radiology and pathology reports "
              "have their own columns.")]
    for i, (a, b) in enumerate(rows, start=1):
        key.cell(row=i, column=1, value=a).font = Font(bold=not a.startswith("   "))
        key.cell(row=i, column=2, value=b).alignment = Alignment(wrap_text=True, vertical="top")
    key.column_dimensions["A"].width = 34
    key.column_dimensions["B"].width = 130

    out.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="fig3v2.audit_sheet")
    ap.add_argument("--sample", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    build(pd.read_csv(a.sample, dtype={"pmid": str}), a.out)
    print(a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

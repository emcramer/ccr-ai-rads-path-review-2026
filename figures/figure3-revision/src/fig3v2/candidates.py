"""Tier 0 filter, per-theme sampling, and grading batches for Panel C.

Tier 0 (no agents): a primary-research record is a candidate for a theme when the theme's
pattern fires in the title or the abstract's *core* text (not Background/Conclusion), and,
for multimodal integration, the core text names two or more non-clinical Panel C rows
(criteria D-1, D-2). Every `patient_model`-arm record is a Route B digital-twin candidate.

Sampling: themes with more than --cap candidates are sampled at random (seeded); digital
twins are a census. The frame size per theme is written out so shares can carry intervals.

Usage (from figures/figure3-revision, ~/.venvs/ccr-trends, PYTHONPATH=src:../trends-figure/src):

    python -m fig3v2.candidates --cap 600 --seed 20261203 --batch-size 15
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import pandas as pd

from trends import classify as C

ROOT = Path(__file__).resolve().parents[2]
PANEL_C = ["foundation_models", "multimodal_integration", "digital_twins", "clinical_fda"]
CENSUS = {"digital_twins"}
FRAME = re.compile(
    r"^(BACKGROUND|INTRODUCTION|CONTEXT|PURPOSE|RATIONALE|CONCLUSIONS?|INTERPRETATION|SIGNIFICANCE"
    r"|IMPLICATIONS?|DISCUSSION|CLINICAL RELEVANCE|ADVANCES IN KNOWLEDGE|KEY POINTS|SUMMARY STATEMENT)",
    re.I)


def core_text(title: str, abstract: str | None, structured: bool) -> str:
    out = [str(title)]
    ab = str(abstract or "")
    if structured:
        out += [p for p in ab.split("\n\n") if not FRAME.match(p.strip())]
    else:
        s = re.split(r"(?<=[.!?])\s+(?=[A-Z])", ab)
        out += s[1:-2] if len(s) >= 4 else s
    return " ".join(out)


def tier0(records: pd.DataFrame, labels: pd.DataFrame, config_dir: Path) -> pd.DataFrame:
    themes, mods = C.load_dictionaries(config_dir)
    m = records.merge(labels.drop(columns=["year", "year_source"]), on="pmid")
    m = m[m.is_primary_research == 1]
    rows = []
    for r in m.itertuples():
        labelled = [t for t in PANEL_C if getattr(r, "theme_" + t) == 1]
        route_b = r.arm_patient_model == 1
        if not labelled and not route_b:
            continue
        ct = core_text(r.title, r.abstract, bool(r.abstract_structured))
        tm = C.match_text(themes, ct)
        kept = []
        for t in labelled:
            if not (t in tm and tm[t].matched):
                continue
            if t == "multimodal_integration":
                used = {k for k, v in C.match_text(mods, ct).items() if v.matched}
                if len(used - {"clinical_data", "other"}) < 2:
                    continue
            kept.append(t)
        if route_b and "digital_twins" not in kept:
            kept.append("digital_twins")
        if kept:
            rows.append({"pmid": r.pmid, "year": r.year, "arms": r.arms,
                         "tier0_themes": "+".join(kept)})
    return pd.DataFrame(rows)


def sample(cand: pd.DataFrame, cap: int, seed: int) -> tuple[pd.DataFrame, dict]:
    frame, chosen = {}, {}
    for t in PANEL_C:
        pool = cand[cand.tier0_themes.str.split("+").apply(lambda a: t in a)]
        frame[t] = len(pool)
        take = pool if (t in CENSUS or len(pool) <= cap) else pool.sample(cap, random_state=seed)
        for p in take.pmid:
            chosen.setdefault(p, []).append(t)
    out = cand[cand.pmid.isin(chosen)].copy()
    out["sampled_for"] = out.pmid.map(lambda p: "+".join(chosen[p]))
    design = {"cap": cap, "seed": seed, "frame": frame,
              "sampled": {t: sum(t in v for v in chosen.values()) for t in PANEL_C},
              "unique_papers": len(out)}
    return out, design


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="fig3v2.candidates")
    ap.add_argument("--cap", type=int, default=600)
    ap.add_argument("--seed", type=int, default=20261203)
    ap.add_argument("--batch-size", type=int, default=15)
    a = ap.parse_args(argv)

    rec = pd.read_parquet(ROOT / "data/interim/records.parquet")
    rec["pmid"] = rec.pmid.astype(str)
    lab = pd.read_csv(ROOT / "data/processed/all_arms/paper_labels.csv", comment="#", dtype={"pmid": str})
    cand = tier0(rec, lab, ROOT / "config")
    cand.to_csv(ROOT / "data/processed/tier0_candidates.csv", index=False)
    smp, design = sample(cand, a.cap, a.seed)

    gdir = ROOT / "data/grading"
    bdir = gdir / "batches"
    bdir.mkdir(parents=True, exist_ok=True)
    for old in bdir.glob("batch_*.json"):
        old.unlink()
    smp = smp.sample(frac=1, random_state=a.seed).reset_index(drop=True)   # shuffle
    full = smp.merge(rec[["pmid", "title", "abstract", "journal", "publication_types"]], on="pmid")
    n = 0
    for i in range(0, len(full), a.batch_size):
        chunk = full.iloc[i:i + a.batch_size]
        papers = [{"pmid": r.pmid, "year": int(r.year), "journal": r.journal,
                   "publication_types": str(r.publication_types), "title": r.title,
                   "abstract": r.abstract if isinstance(r.abstract, str) else None}
                  for r in chunk.itertuples()]
        (bdir / f"batch_{n:04d}.json").write_text(json.dumps(papers, indent=1, ensure_ascii=False))
        n += 1
    smp.to_csv(gdir / "sample.csv", index=False)
    design["batches"] = n
    design["batch_size"] = a.batch_size
    (gdir / "design.json").write_text(json.dumps(design, indent=2))
    print(json.dumps(design, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

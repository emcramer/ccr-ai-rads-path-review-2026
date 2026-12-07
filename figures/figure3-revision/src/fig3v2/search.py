"""Expand config/search.yaml into per-arm retrieval configs, and merge parsed arms.

The retrieval and parsing code is reused unchanged from ``trends`` (../trends-figure).
This module only does the two things v1 could not:

* ``configs``: write one ``trends.fetch``-compatible corpus config per search arm.
* ``merge``: union the parsed arms by PMID, tag each record with the arms that
  returned it, and check every recall anchor is present.

Usage (from figures/figure3-revision, with ~/.venvs/ccr-trends):

    python -m fig3v2.search configs --out data/raw/<date>/configs
    python -m trends.fetch --config data/raw/<date>/configs/<arm>.yaml --out data/raw/<date>/<arm>
    python -m trends.parse --raw-dir data/raw/<date>/<arm> --out data/interim/<arm>
    python -m fig3v2.search merge --raw-date <date>
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
SEARCH_CONFIG = ROOT / "config" / "search.yaml"


def load_search(path: Path = SEARCH_CONFIG) -> dict:
    return yaml.safe_load(path.read_text())


def expand(template: str, blocks: dict[str, str]) -> str:
    """Substitute {BLOCK} names with their normalized, parenthesized query text."""
    norm = {k: " ".join(v.split()) for k, v in blocks.items()}

    def sub(m: re.Match) -> str:
        key = m.group(1)
        if key not in norm:
            raise KeyError(f"search.yaml: unknown block {{{key}}}")
        return f"({norm[key]})"

    return re.sub(r"\{(\w+)\}", sub, template)


def arm_queries(cfg: dict) -> dict[str, str]:
    return {name: expand(arm["query"], cfg["blocks"]) for name, arm in cfg["arms"].items()}


def write_arm_configs(cfg: dict, out: Path) -> list[Path]:
    """One corpus config per arm, in the schema trends.config.load_corpus_config reads."""
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, query in arm_queries(cfg).items():
        doc = {
            "version": int(cfg["version"]),
            "date_range": cfg["date_range"],
            "retrieval": cfg["retrieval"],
            "query": query,
            "_generated_from": f"figure3-revision/config/search.yaml v{cfg['version']} arm={name}",
        }
        p = out / f"{name}.yaml"
        p.write_text(yaml.safe_dump(doc, sort_keys=False, width=100))
        paths.append(p)
    return paths


def merge(cfg: dict, interim: Path) -> pd.DataFrame:
    """Union parsed arms by PMID. Adds ``arms`` (sorted, '+'-joined) and per-arm flags."""
    frames = []
    for name in cfg["arms"]:
        f = interim / name / "records.parquet"
        if not f.exists():
            raise FileNotFoundError(f"arm {name}: {f} missing; run trends.parse first")
        d = pd.read_parquet(f)
        d["pmid"] = d["pmid"].astype(str)
        d["_arm"] = name
        frames.append(d)
    allrec = pd.concat(frames, ignore_index=True)
    arms = allrec.groupby("pmid")["_arm"].apply(lambda s: "+".join(sorted(set(s))))
    first = allrec.drop_duplicates("pmid").drop(columns="_arm").set_index("pmid")
    first["arms"] = arms
    for name in cfg["arms"]:
        first[f"arm_{name}"] = first["arms"].str.split("+").apply(lambda a: name in a).astype(int)
    first["panel_d_eligible"] = first["arms"].str.split("+").apply(
        lambda a: any("D" in cfg["arms"][x]["panels"] for x in a)).astype(int)
    return first.reset_index()


def missing_anchors(cfg: dict, pmids: set[str]) -> dict[str, list[str]]:
    return {t: [p for p in v if p not in pmids]
            for t, v in cfg["recall_anchors"].items() if any(p not in pmids for p in v)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="fig3v2.search")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("configs"); c.add_argument("--out", type=Path, required=True)
    m = sub.add_parser("merge")
    m.add_argument("--interim", type=Path, default=ROOT / "data" / "interim")
    m.add_argument("--out", type=Path, default=ROOT / "data" / "interim" / "records.parquet")
    a = ap.parse_args(argv)
    cfg = load_search()
    if a.cmd == "configs":
        for p in write_arm_configs(cfg, a.out):
            print(p)
        return 0
    rec = merge(cfg, a.interim)
    miss = missing_anchors(cfg, set(rec["pmid"]))
    rec.to_parquet(a.out, index=False)
    summary = {
        "records": len(rec),
        "by_arm": {n: int(rec[f"arm_{n}"].sum()) for n in cfg["arms"]},
        "only_in_supplementary": int((rec["arm_core"] == 0).sum()),
        "panel_d_eligible": int(rec["panel_d_eligible"].sum()),
        "missing_anchors": miss,
    }
    (a.out.parent / "merge_summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))
    return 1 if miss else 0


if __name__ == "__main__":
    sys.exit(main())

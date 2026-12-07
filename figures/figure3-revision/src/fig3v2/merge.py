"""Collect grading-workflow output into data/grading/graded.csv and report coverage.

Usage: python -m fig3v2.merge <workflow output json>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]


def main(argv: list[str] | None = None) -> int:
    src = Path((argv or sys.argv[1:])[0])
    data = json.loads(src.read_text())
    data = data.get("result", data)
    rows = []
    for b in data["batches"]:
        for r in b["results"]:
            r = dict(r)
            r["batch"] = b["batch"]
            r["modalities_used"] = "+".join(sorted(set(r["modalities_used"])))
            rows.append(r)
    g = pd.DataFrame(rows)
    g["pmid"] = g["pmid"].astype(str)
    smp = pd.read_csv(ROOT / "data/grading/sample.csv", dtype={"pmid": str})
    dup = int(g.pmid.duplicated().sum())
    g = g.drop_duplicates("pmid")
    extra = sorted(set(g.pmid) - set(smp.pmid))
    missing = sorted(set(smp.pmid) - set(g.pmid))
    g = g[g.pmid.isin(smp.pmid)].merge(smp, on="pmid")
    g.to_csv(ROOT / "data/grading/graded.csv", index=False)
    print(json.dumps({"graded": len(g), "sample": len(smp), "duplicates_dropped": dup,
                      "not_in_sample": extra, "missing": missing,
                      "missing_batches": data.get("missing", [])}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Guards for figure3-revision: config integrity, criteria/doc agreement, and anchor recall."""
from pathlib import Path

import pandas as pd
import pytest
import yaml

from fig3v2.search import arm_queries, expand, load_search, missing_anchors

ROOT = Path(__file__).resolve().parents[1]
CRITERIA = yaml.safe_load((ROOT / "config" / "criteria.yaml").read_text())
CRITERIA_MD = (ROOT / "docs" / "criteria.md").read_text()
SEARCH = load_search()
MERGED = ROOT / "data" / "interim" / "records.parquet"


def test_criteria_approved_and_all_decisions_resolved():
    assert CRITERIA["status"] == "approved"
    unresolved = [k for k, v in CRITERIA["decisions"].items() if v.get("resolved") is None]
    assert not unresolved, unresolved


def test_every_criterion_id_is_documented():
    sections = ("required", "supporting", "route_A", "route_B")
    ids = [k for th in CRITERIA["themes"].values() for s in sections for k in th.get(s, {})]
    ids += list(CRITERIA["shared"])
    assert [i for i in ids if i not in CRITERIA_MD] == []


def test_criteria_themes_match_figure_theme_keys():
    from trends.plotting import style
    assert set(CRITERIA["themes"]) == set(style.THEME_ORDER)


def test_every_arm_expands_without_unknown_blocks():
    queries = arm_queries(SEARCH)
    assert set(queries) == set(SEARCH["arms"])
    assert all("{" not in q for q in queries.values())


def test_core_arm_is_the_submitted_query():
    corpus = yaml.safe_load((ROOT.parent / "trends-figure" / "config" / "corpus.yaml").read_text())
    # The expanded arm adds one layer of parentheses per block; compare without them.
    norm = lambda s: " ".join(s.replace("(", " ").replace(")", " ").split())
    assert norm(corpus["query"]) == norm(expand(SEARCH["arms"]["core"]["query"], SEARCH["blocks"]))


def test_search_window_matches_submitted_figure():
    corpus = yaml.safe_load((ROOT.parent / "trends-figure" / "config" / "corpus.yaml").read_text())
    assert SEARCH["date_range"] == corpus["date_range"]


@pytest.mark.skipif(not MERGED.exists(), reason="run fig3v2.search merge first")
def test_all_recall_anchors_retrieved():
    pmids = set(pd.read_parquet(MERGED, columns=["pmid"])["pmid"].astype(str))
    assert missing_anchors(SEARCH, pmids) == {}

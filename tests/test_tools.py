"""Smoke tests for the recruiting tools."""

from src.tools import rank_candidates


def test_rank_candidates_sorts_descending():
    scored = [
        {"candidate": {"name": "A"}, "score": 50},
        {"candidate": {"name": "B"}, "score": 90},
        {"candidate": {"name": "C"}, "score": 70},
    ]
    ranked = rank_candidates(scored)
    assert ranked[0]["candidate"]["name"] == "B"
    assert ranked[1]["candidate"]["name"] == "C"
    assert ranked[2]["candidate"]["name"] == "A"


def test_rank_candidates_empty():
    assert rank_candidates([]) == []

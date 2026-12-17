"""OWNER: Member 4. Checks the scoring code on hand-computed cases. Run: python -m pytest tests"""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "evaluation"))
from evaluate import edit_set, prf, score  # noqa: E402


def out(text, category=None):
    """Build a minimal engine result for the scoring tests."""
    return {"corrected": text, "error_category": category}


def test_f_half_favours_precision():
    """F0.5 is higher for good precision than for equally good recall."""
    p, r, f = prf(tp=2, fp=0, fn=2)
    assert (p, r) == (1.0, 0.5) and f == pytest.approx(0.8333, abs=1e-4)
    assert prf(2, 2, 0)[2] == pytest.approx(0.5556, abs=1e-4)  # same counts, precision and recall swapped


def test_edit_needs_right_span_and_correction():
    """An edit in the right place with the wrong word does not count."""
    gold = edit_set("She go home.", "She goes home.")
    assert gold == {(1, 2, "goes")}
    assert edit_set("She go home.", "She went home.") & gold == set()


def test_score_counts():
    """Edit and sentence counts match values worked out by hand."""
    items = [
        {"input": "She go home.", "gold": "She goes home.", "category": "Subject-verb agreement"},
        {"input": "He have a car.", "gold": "He has a car.", "category": "Subject-verb agreement"},
        {"input": "I see it.", "gold": "I see it.", "category": None},
    ]
    s = score(items, [out("She goes home.", "Subject-verb agreement"), out("He have a car."), out("I saw it.", "Verb tense")])
    assert (s["tp"], s["fp"], s["fn"]) == (1, 1, 1)
    assert (s["fixed"], s["errors"], s["changed"], s["controls"], s["exact"]) == (1, 2, 1, 1, 1)


def test_hard_controls_are_controls():
    """The 40 hard controls are all correct sentences without a category."""
    data = json.loads((ROOT / "data" / "hard_controls.json").read_text())
    assert len(data) == 40 and all(d["input"] == d["gold"] and d["category"] is None for d in data)

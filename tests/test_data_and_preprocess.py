"""OWNER: Member 1. Run from repo root:  python tests/test_data_and_preprocess.py"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
from categories import CATEGORIES, errant_to_category  # noqa: E402
from preprocess import _regex_split, clean_text, split_sentences  # noqa: E402

def test_clean_preserves_grammar():
    """Cleaning changes whitespace only, not words or case."""
    s = "  She   goes\tto   The College. "
    assert clean_text(s) == "She goes to The College."  # case + words untouched


def test_split_basic():
    """Two sentences in one text are separated."""
    out = split_sentences("She go to college every day. They was playing cricket.")
    assert out == ["She go to college every day.", "They was playing cricket."]


def test_split_empty():
    """Empty and blank input give no sentences."""
    assert split_sentences("") == [] and split_sentences("   \n ") == []


def test_split_abbreviation_regex():
    """The fallback splitter does not split after "Dr."."""
    out = _regex_split("Dr. Smith went home. He was tired!")
    assert out == ["Dr. Smith went home.", "He was tired!"], out


def test_split_question_exclamation():
    """Question and exclamation marks end a sentence."""
    assert len(split_sentences("Where are you? I am here! Fine.")) == 3


def test_test_set_valid():
    """The test set is large enough, has unique ids and uses valid categories."""
    data = json.loads((ROOT / "data" / "test_set.json").read_text())
    controls = [d for d in data if d["input"] == d["gold"]]
    errors = [d for d in data if d["input"] != d["gold"]]
    assert len(data) >= 30, len(data)
    assert len(controls) >= 8, len(controls)
    assert len({d["id"] for d in data}) == len(data), "duplicate ids"
    assert all(d["category"] in CATEGORIES for d in errors)
    assert all(d["category"] is None for d in controls)
    assert len({d["category"] for d in errors}) >= 4


def test_errant_mapping():
    """ERRANT types map to the expected categories."""
    assert errant_to_category("R:VERB:SVA") == "Subject-verb agreement"
    assert errant_to_category("M:DET") == "Article/determiner error"
    assert errant_to_category("U:PREP") == "Preposition error"
    assert errant_to_category("R:NOUN:NUM") == "Singular/plural noun"
    assert errant_to_category("M:PUNCT") == "Other"
    assert len(CATEGORIES) == 7


def test_reviewed_samples():
    """Every reviewed BEA sample contains an error and a valid category."""
    s = json.loads((ROOT / "data" / "bea_samples_reviewed.json").read_text())
    assert len(s) >= 40 and all(x["input"] != x["gold"] and x["category"] in CATEGORIES for x in s)


if __name__ == "__main__":
    fails = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            try:
                fn(); print("PASS", name)
            except AssertionError as e:
                fails += 1; print("FAIL", name, e)
    sys.exit(1 if fails else 0)

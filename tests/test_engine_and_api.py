"""OWNER: Member 2. Run from repo root:  python -m pytest tests  (loads the real models)"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
import app as app_module  # noqa: E402
from engine import EngineUnavailable, correct_sentence  # noqa: E402


@pytest.fixture
def client():
    """Flask test client, so the API can be called without starting a server."""
    return app_module.app.test_client()


# Different sentences from data/test_set.json, so the evaluation set stays unseen.
@pytest.mark.parametrize("wrong, right, category", [
    ("Every student have a laptop.", "Every student has a laptop.", "Subject-verb agreement"),
    ("They is playing football.", "They are playing football.", "Subject-verb agreement"),
    ("Last week she buy a new phone.", "Last week she bought a new phone.", "Verb tense"),
    ("He waited for a hour.", "He waited for an hour.", "Article/determiner error"),
    ("She is married with a doctor.", "She is married to a doctor.", "Preposition error"),
    ("The boys lost his shoes.", "The boys lost their shoes.", "Pronoun agreement"),
    ("Where you are going?", "Where are you going?", "Word order"),
    ("He gave me two book.", "He gave me two books.", "Singular/plural noun"),
])
def test_each_category(wrong, right, category):
    """One error from each category is corrected, labelled and explained."""
    r = correct_sentence(wrong)
    assert r["corrected"] == right
    assert r["error_category"] == category
    assert r["explanation"]


@pytest.mark.parametrize("sentence", [
    "I have read the book you gave me yesterday.",
    "I have seen him before.",
    "If she were here, she would help.",
    "An unidentified man waited for an hour with an MBA student.",
    "The United States is a large country.",
    "I see all this during my morning walk.",  # the bare model changes 'see' to 'saw'
    "She's done it, hasn't she?",
    "12345 !!!",
])
def test_correct_sentences_unchanged(sentence):
    """Correct sentences, including difficult ones, are returned without edits."""
    r = correct_sentence(sentence)
    assert r["corrected"] == sentence
    assert r["error_category"] is r["error_span"] is r["explanation"] is None
    assert r["edits"] == []


def test_tense_depends_on_context():
    """The same verb is corrected only when a finished time is mentioned."""
    assert correct_sentence("We have visited Agra last month.")["corrected"] == "We visited Agra last month."
    assert correct_sentence("We have visited Agra.")["corrected"] == "We have visited Agra."
    assert "last month" in correct_sentence("We have visited Agra last month.")["explanation"]


@pytest.mark.parametrize("sentence", [
    "She was interested at first, but she soon got bored.",
    "He has been interested for years.",
    "Prices depend in part on demand.",
    "Married with three kids, she still finds time to paint.",
])
def test_preposition_rule_is_checked_by_guard(sentence):
    """The preposition rule alone would break these sentences; the guard rejects its edit."""
    assert correct_sentence(sentence, mode="rules")["corrected"] != sentence
    assert correct_sentence(sentence)["corrected"] == sentence


def test_several_errors_in_one_sentence():
    """All errors in a sentence are corrected and listed in order."""
    r = correct_sentence("It was an unique idea and we was happy.")
    assert r["corrected"] == "It was a unique idea and we were happy."
    assert [e["category"] for e in r["edits"]] == ["Article/determiner error", "Subject-verb agreement"]


def test_edit_offsets_and_spacing():
    """Offsets point to the right text, and the original spacing is kept."""
    s = "He doesn't has a  car, and they was late."
    r = correct_sentence(s)
    assert r["corrected"] == "He doesn't have a  car, and they were late."
    assert all(s[e["start"]:e["end"]] == e["error_span"] for e in r["edits"])
    assert all(r["corrected"][e["corrected_start"]:e["corrected_end"]] == e["replacement"] for e in r["edits"])


def test_guard_reduces_changes():
    """Without the guard, the model changes this correct sentence."""
    s = "I see all this during my morning walk."
    assert correct_sentence(s, use_guard=False)["corrected"] != s


def test_api_assignment_example(client):
    """The example request from the assignment gives the expected corrections."""
    res = client.post("/correct", json={"text": "She go to college every day. They was playing cricket."})
    assert res.status_code == 200
    assert [r["corrected"] for r in res.get_json()["results"]] == [
        "She goes to college every day.", "They were playing cricket."]


@pytest.mark.parametrize("kwargs, status", [
    ({"json": {"text": "   "}}, 400), ({"json": {}}, 400), ({"json": {"text": 5}}, 400), ({"json": ["x"]}, 400),
    ({"data": "{bad", "content_type": "application/json"}, 400), ({"data": "text=hi"}, 400),
    ({"json": {"text": "a" * 5001}}, 413),
])
def test_api_rejects_bad_input(client, kwargs, status):
    """Invalid, empty and overlong requests return an error message and status."""
    res = client.post("/correct", **kwargs)
    assert res.status_code == status and res.get_json()["error"]


def test_api_reports_missing_engine(client, monkeypatch):
    """If the models cannot be loaded, the API returns 503."""
    def fail(_):
        """Stand-in for correct_sentence() that behaves as if the model were missing."""
        raise EngineUnavailable("model missing")
    monkeypatch.setattr(app_module, "correct_sentence", fail)
    res = client.post("/correct", json={"text": "Hello."})
    assert res.status_code == 503 and "model missing" in res.get_json()["error"]


def test_api_reports_unexpected_error(client, monkeypatch):
    """Any other engine failure returns a JSON 500 without internal details."""
    def fail(_):
        """Stand-in for correct_sentence() that fails the way torch might."""
        raise RuntimeError("tensor size mismatch")
    monkeypatch.setattr(app_module, "correct_sentence", fail)
    res = client.post("/correct", json={"text": "Hello."})
    assert res.status_code == 500 and res.get_json()["error"]
    assert "tensor" not in res.get_data(as_text=True)


def test_http_errors_are_json(client):
    """Unknown pages and wrong methods keep their status but return JSON."""
    missing, wrong_method = client.get("/no-such-page"), client.put("/correct")
    assert missing.status_code == 404 and missing.get_json()["error"]
    assert wrong_method.status_code == 405 and wrong_method.get_json()["error"]
    assert "POST" in wrong_method.headers["Allow"]

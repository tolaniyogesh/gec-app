"""OWNER: Member 2 (NLP engine).

Public contract used by app.py AND evaluation/evaluate.py:

    correct_sentence(sentence: str, use_guard: bool = True, mode: str = "hybrid") -> dict
      -> {"original", "corrected", "error_category", "error_span", "explanation", "edits"}

For a correct sentence: corrected == original, error_category == None, edits == [].

Pipeline (mode="hybrid"):
  1. rules.py       context-aware rules on the spaCy parse; preposition edits must also pass the guard
  2. T5             pretrained seq2seq model proposes a corrected sentence (INFERENCE ONLY, not fine-tuned by us)
  3. ERRANT         aligns input and proposal and splits the difference into typed edits
  4. guard          keeps an edit only if it is one of our 7 grammar categories AND the model is
                    clearly more confident with the edit than without it
  5. classification each surviving edit gets a category + explanation
mode="rules" / mode="model" run one half only; use_guard=False accepts every model edit (for Task 4).
"""
import re
import threading
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache

import rules
from categories import EXPLANATIONS, NUMBER, ORDER, OTHER, PREP, PRONOUN, errant_to_category

MODEL_NAME = "Unbabel/gec-t5_small"
MODEL_REVISION = "c958d53bfbce19c87342b69fc6bcaba7303d076f"  # pinned so results are reproducible
PREFIX = "gec: "
MAX_TOKENS = 200  # longer "sentences" are only checked by the rules
# Minimum log-probability gain an edit must bring. Tuned on data/bea_samples_reviewed.json
# with tools/tune_guard.py - never on data/test_set.json.
GUARD_MARGIN = 1.0
MODES = ("hybrid", "rules", "model")

_POSSESSIVES = {"my", "your", "his", "her", "its", "our", "their"}
_PRONOUNS = _POSSESSIVES | {"i", "me", "you", "he", "him", "she", "it", "we", "us", "they", "them", "myself", "yourself",
                            "himself", "herself", "itself", "ourselves", "yourselves", "themselves",
                            "hisself", "theirselves", "mine", "yours", "hers", "ours", "theirs"}


class EngineUnavailable(RuntimeError):
    """Raised when the NLP models cannot be loaded.

    Usual causes are a missing package or no internet connection on the first run.
    """


@dataclass
class Edit:
    """One correction between a source and a corrected sentence.

    Attributes:
        parts: List of (start, end, c_start, c_end). Source tokens [start:end] are
            replaced by corrected tokens [c_start:c_end]. A word-order edit can
            have several parts: where the words are removed and where they go.
        category: Error category from categories.py.
    """
    parts: list  # [(start, end, c_start, c_end)]
    category: str


# ---------------------------------------------------------------- model loading
_lock = threading.RLock()


@lru_cache(maxsize=1)
def _load_annotator():
    """Load ERRANT and its spaCy model once and reuse them.

    Returns:
        The ERRANT annotator.

    Raises:
        EngineUnavailable: If ERRANT, spaCy or en_core_web_sm is not installed.
    """
    try:
        import errant
        return errant.load("en")
    except (ImportError, OSError) as e:
        raise EngineUnavailable("spaCy/ERRANT or en_core_web_sm is not installed (see README).") from e


@lru_cache(maxsize=1)
def _load_t5():
    """Load the T5 tokenizer and model once and reuse them.

    The first call downloads the model; later runs use the local copy.

    Returns:
        Tuple (tokenizer, model).

    Raises:
        EngineUnavailable: If transformers is missing or the model cannot be loaded.
    """
    try:
        from transformers import AutoTokenizer, T5ForConditionalGeneration
        tok = AutoTokenizer.from_pretrained(MODEL_NAME, revision=MODEL_REVISION)
        model = T5ForConditionalGeneration.from_pretrained(MODEL_NAME, revision=MODEL_REVISION).eval()
        return tok, model
    except (ImportError, OSError) as e:
        raise EngineUnavailable(f"Could not load {MODEL_NAME} (needs internet on first run).") from e


def warm_up():
    """Load all models now, so the first request does not have to wait.

    Raises:
        EngineUnavailable: If a model cannot be loaded.
    """
    with _lock:
        _load_annotator()
        _load_t5()


def _parse(text):
    """Parse a sentence with spaCy.

    Args:
        text: Sentence to parse.

    Returns:
        spaCy Doc with tokens, tags and dependencies.
    """
    return _load_annotator().parse(text, tokenise=True)


# ---------------------------------------------------------------- T5
def _t5_correct(text):
    """Ask T5 for a corrected version of a sentence, using beam search.

    Args:
        text: Sentence to correct.

    Returns:
        The sentence proposed by the model. The input is returned unchanged if it
        is longer than MAX_TOKENS or the model returns nothing.
    """
    import torch
    tok, model = _load_t5()
    enc = tok(PREFIX + text, return_tensors="pt")
    if enc.input_ids.shape[1] > MAX_TOKENS:
        return text
    with torch.inference_mode():
        out = model.generate(**enc, num_beams=5, max_new_tokens=MAX_TOKENS + 50)
    return tok.decode(out[0], skip_special_tokens=True).strip() or text


def _t5_logprobs(source, targets):
    """Score how likely the model finds each target sentence for a given source.

    Args:
        source: Sentence given to the encoder.
        targets: Possible corrected sentences.

    Returns:
        List with log P(target | source) for each target, summed over its tokens.
        A higher value means the model prefers that sentence.
    """
    import torch
    tok, model = _load_t5()
    enc = tok([PREFIX + source] * len(targets), return_tensors="pt")
    labels = tok(targets, return_tensors="pt", padding=True).input_ids
    labels[labels == tok.pad_token_id] = -100
    with torch.inference_mode():
        logp = model(**enc, labels=labels).logits.log_softmax(-1)
    mask = labels != -100
    return (logp.gather(-1, labels.clamp(min=0).unsqueeze(-1)).squeeze(-1) * mask).sum(-1).tolist()


# ---------------------------------------------------------------- edits
def _words(doc, spans):
    """Collect the lowercase words inside several token ranges.

    Args:
        doc: spaCy Doc.
        spans: List of (start, end) token ranges.

    Returns:
        List of lowercase words in order.
    """
    return [t.lower_ for s, e in spans for t in doc[s:e]]


def _categorise(errant_type, old, new):
    """Choose the error category of a single edit.

    ERRANT's label is used except in three cases: the same words in a different
    order are a word-order error, one pronoun replaced by another is a pronoun error
    (ERRANT treats "her" -> "their" as a determiner), and person/people is a
    singular/plural error.

    Args:
        errant_type: ERRANT label such as "R:PREP".
        old: Lowercase words removed from the source.
        new: Lowercase words added in the correction.

    Returns:
        Error category from categories.py.
    """
    if old and Counter(old) == Counter(new) and old != new:
        return ORDER
    if len(old) == len(new) == 1:
        if old[0] in _PRONOUNS and new[0] in _PRONOUNS:
            return PRONOUN  # her -> their is R:DET for ERRANT
        if {old[0], new[0]} == {"person", "people"}:
            return NUMBER
    return errant_to_category(errant_type)


def _extract_edits(src, cor):
    """Find the typed edits that turn one sentence into another.

    ERRANT reports a moved word as a deletion plus an insertion. Neighbouring edits
    that remove and add the same words are therefore merged into one word-order edit,
    so that the guard accepts or rejects the whole move.

    Args:
        src: Parsed source sentence.
        cor: Parsed corrected sentence.

    Returns:
        List of Edit objects from left to right.
    """
    raw = [e for e in _load_annotator().annotate(src, cor) if e.type != "noop"]
    spans = [(e.o_start, e.o_end, e.c_start, e.c_end) for e in raw]
    edits, i = [], 0
    while i < len(raw):
        # shortest run of edits from i whose removed and inserted words are the same -> a word-order move
        for j in range(i + 2, len(raw) + 1):
            old = _words(src, [(s, e) for s, e, _, _ in spans[i:j]])
            new = _words(cor, [(s, e) for _, _, s, e in spans[i:j]])
            if Counter(old) == Counter(new):
                # a run of pure case changes (He -> he) is not a move
                category = ORDER if old != new or any(s == e for s, e, _, _ in spans[i:j]) else OTHER
                edits.append(Edit(spans[i:j], category))
                i = j
                break
        else:
            s, e, cs, ce = spans[i]
            edits.append(Edit([spans[i]], _categorise(raw[i].type, _words(src, [(s, e)]), _words(cor, [(cs, ce)]))))
            i += 1
    return edits


def _apply(src, cor, edits):
    """Apply a selection of edits to the source sentence.

    Text outside the edits, including spacing, stays exactly as the user typed it.

    Args:
        src: Parsed source sentence.
        cor: Parsed corrected sentence that the edits refer to.
        edits: Edits to apply.

    Returns:
        The resulting sentence.
    """
    out, pos = "", 0
    for s, e, cs, ce in sorted(p for ed in edits for p in ed.parts):
        out += "".join(t.text_with_ws for t in src[pos:s])
        new = cor[cs:ce].text
        if new:
            if s == e and s > 0 and cor[cs - 1].whitespace_ and not out.endswith(" "):
                out += " "
            trailing = src[e - 1].whitespace_ if e > s else cor[ce - 1].whitespace_
            out += new + trailing
        elif e > s and not src[e - 1].whitespace_:  # deleted the last word before punctuation
            out = out.rstrip(" ")
        pos = e
    return out + "".join(t.text_with_ws for t in src[pos:])


def _guard(src, cor, edits, margin):
    """Remove edits that are probably unnecessary (overcorrection prevention).

    Edits outside our seven categories are dropped first. Each remaining edit is then
    scored by its gain: the model's log-probability of the sentence with the edit minus
    the log-probability without it. The weakest edit is removed and the rest are scored
    again until every gain is at least `margin`.

    Args:
        src: Parsed source sentence.
        cor: Parsed sentence proposed by T5.
        edits: Edits between src and cor.
        margin: Minimum gain an edit needs. Higher values are stricter.

    Returns:
        List of the accepted edits.
    """
    edits = [e for e in edits if e.category != OTHER]
    while edits:
        full = _apply(src, cor, edits)
        without = [_apply(src, cor, edits[:i] + edits[i + 1:]) for i in range(len(edits))]
        score, *rest = _t5_logprobs(src.text, [full] + without)
        gains = [score - r for r in rest]
        worst = min(range(len(gains)), key=gains.__getitem__)
        if gains[worst] >= margin:
            break
        edits.pop(worst)
    return edits


def _apply_rules(doc, edits):
    """Apply rule edits to the text of a parsed sentence.

    Args:
        doc: Parsed sentence.
        edits: Non-overlapping RuleEdit objects from left to right.

    Returns:
        The resulting sentence.
    """
    text, offset = doc.text, 0
    for e in edits:
        span = doc[e.start:e.end]
        a, b = span.start_char + offset, span.end_char + offset
        if not e.replacement and text[b:b + 1] == " ":
            b += 1
        text = text[:a] + e.replacement + text[b:]
        offset += len(e.replacement) - (b - a)
    return text


def _guard_rules(doc, edits, margin):
    """Remove preposition rule edits that the model does not support.

    The preposition rule looks at one word and the preposition after it, so it cannot
    tell "interested at music" from "interested at first". T5 sees the whole sentence,
    so the edit must raise its log-probability by at least `margin`, like the model's
    own edits. The other rules check the sentence structure and are always kept.

    Args:
        doc: Parsed sentence.
        edits: RuleEdit objects from rules.find_edits().
        margin: Minimum gain a preposition edit needs.

    Returns:
        List of the accepted edits.
    """
    kept = []
    for e in edits:
        if e.category == PREP:
            before, after = _t5_logprobs(doc.text, [doc.text, _apply_rules(doc, [e])])
            if after - before < margin:
                continue
        kept.append(e)
    return kept


# ---------------------------------------------------------------- reporting
def _describe(src, cor, edit, rule_notes):
    """Convert an edit into the dictionary returned by the API.

    If a word was only added, the neighbouring word is included in the span, so the
    frontend has something to highlight in the original sentence.

    Args:
        src: Parsed original sentence.
        cor: Parsed corrected sentence.
        edit: Edit to describe.
        rule_notes: Explanations from the rules, keyed by (old text, new text). Other
            edits get a general explanation for their category.

    Returns:
        Dictionary with the category, error span, replacement, character offsets in
        both sentences, and explanation.
    """
    s, e = min(p[0] for p in edit.parts), max(p[1] for p in edit.parts)
    cs, ce = min(p[2] for p in edit.parts), max(p[3] for p in edit.parts)
    old, new = src[s:e].text, cor[cs:ce].text
    note = rule_notes.get((old, new))
    if note is None:
        base = EXPLANATIONS.get(edit.category, "Suggested by the language model.")
        if edit.category == ORDER:
            action = f"Change '{old}' to '{new}'."
        elif not old:
            action = f"Add '{new}'."
        elif not new:
            action = f"Remove '{old}'."
        else:
            action = f"Use '{new}' instead of '{old}'."
        note = f"{action} {base}"
    if s == e:
        if s < len(src) and not src[s].is_punct:
            e, ce = e + 1, ce + 1
        elif s > 0:
            s, cs = s - 1, cs - 1
    start = src[s].idx
    span, fix = src[s:e].text, cor[cs:ce].text
    fix_start = cor[cs].idx if cs < len(cor) else len(cor.text)
    return {"category": edit.category, "error_span": span, "replacement": fix,
            "start": start, "end": start + len(span),
            "corrected_start": fix_start, "corrected_end": fix_start + len(fix), "explanation": note}


def _result(sentence, edits):
    """Build the result dictionary for one sentence.

    "corrected" is set to the original sentence; _run() overwrites it when the
    sentence was changed.

    Args:
        sentence: Original sentence.
        edits: Edit dictionaries from _describe(); empty if nothing was changed.

    Returns:
        Dictionary in the format of docs/CONTRACT.md. The single-error fields describe
        the first edit and are None when there are no edits.
    """
    first = edits[0] if edits else {}
    return {
        "original": sentence,
        "corrected": sentence,
        "error_category": first.get("category"),
        "error_span": first.get("error_span"),
        "explanation": " ".join(e["explanation"] for e in edits) or None,
        "edits": edits,
    }


def _run(sentence, use_guard, mode, margin):
    """Run the correction pipeline on one sentence.

    The rules are applied first; in hybrid mode the guard checks their preposition
    edits. T5 then corrects the result, and the guard filters
    the model's edits. Finally the original and final sentences are compared to
    produce the list of errors.

    Args:
        sentence: Original sentence.
        use_guard: If False, all rule edits and the T5 output are accepted as they are.
        mode: "hybrid", "rules" or "model".
        margin: Minimum gain for the guard.

    Returns:
        Result dictionary in the format of docs/CONTRACT.md.
    """
    text, rule_notes = sentence, {}
    if mode != "model":
        doc = _parse(text)
        rule_edits = rules.find_edits(doc)
        if mode == "hybrid" and use_guard:
            rule_edits = _guard_rules(doc, rule_edits, margin)
        rule_notes = {(doc[e.start:e.end].text, e.replacement): e.explanation for e in rule_edits}
        text = _apply_rules(doc, rule_edits)
    if mode != "rules":
        proposal = _t5_correct(text)
        if proposal != text:
            src, cor = _parse(text), _parse(proposal)
            if use_guard:
                edits = _guard(src, cor, _extract_edits(src, cor), margin)
                text = _apply(src, cor, edits)
            else:
                text = proposal
    if text == sentence:
        return _result(sentence, [])
    src, cor = _parse(sentence), _parse(text)
    edits = [_describe(src, cor, e, rule_notes) for e in _extract_edits(src, cor)]
    return {**_result(sentence, edits), "corrected": text}


def correct_sentence(sentence: str, use_guard: bool = True, mode: str = "hybrid", margin: float | None = None) -> dict:
    """Detect, classify and correct the grammar errors in one sentence.

    Args:
        sentence: Sentence to check. Text without any letters is returned unchanged.
        use_guard: Whether to filter the model's edits to prevent overcorrection.
        mode: "hybrid" (rules and T5), "rules" or "model" (T5 only).
        margin: Minimum gain for the guard; GUARD_MARGIN if None.

    Returns:
        Dictionary with "original", "corrected", "error_category", "error_span",
        "explanation" and "edits". For a correct sentence, "corrected" equals
        "original", "edits" is empty and the other fields are None.

    Raises:
        ValueError: If mode is not one of MODES.
        EngineUnavailable: If the NLP models cannot be loaded.
    """
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}")
    if not re.search(r"[A-Za-z]", sentence):
        return _result(sentence, [])
    with _lock:  # the models are shared between Flask's request threads
        return _run(sentence, use_guard, mode, GUARD_MARGIN if margin is None else margin)

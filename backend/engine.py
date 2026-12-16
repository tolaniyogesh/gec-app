"""OWNER: Member 2 (NLP engine).

Public contract used by app.py AND evaluation/evaluate.py:

    correct_sentence(sentence: str, use_guard: bool = True, mode: str = "hybrid") -> dict
      -> {"original", "corrected", "error_category", "error_span", "explanation", "edits"}

For a correct sentence: corrected == original, error_category == None, edits == [].

Pipeline (mode="hybrid"):
  1. rules.py       context-aware rules on the spaCy parse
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
from categories import EXPLANATIONS, NUMBER, ORDER, OTHER, PRONOUN, errant_to_category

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
    """The NLP models could not be loaded (not installed, or no network on first run)."""


@dataclass
class Edit:
    """Replace source tokens [start:end] with target tokens [c_start:c_end]. `parts` holds a moved phrase."""
    parts: list  # [(start, end, c_start, c_end)]
    category: str


# ---------------------------------------------------------------- model loading
_lock = threading.RLock()


@lru_cache(maxsize=1)
def _load_annotator():
    try:
        import errant
        return errant.load("en")
    except (ImportError, OSError) as e:
        raise EngineUnavailable("spaCy/ERRANT or en_core_web_sm is not installed (see README).") from e


@lru_cache(maxsize=1)
def _load_t5():
    try:
        from transformers import AutoTokenizer, T5ForConditionalGeneration
        tok = AutoTokenizer.from_pretrained(MODEL_NAME, revision=MODEL_REVISION)
        model = T5ForConditionalGeneration.from_pretrained(MODEL_NAME, revision=MODEL_REVISION).eval()
        return tok, model
    except (ImportError, OSError) as e:
        raise EngineUnavailable(f"Could not load {MODEL_NAME} (needs internet on first run).") from e


def warm_up():
    with _lock:
        _load_annotator()
        _load_t5()


def _parse(text):
    return _load_annotator().parse(text, tokenise=True)


# ---------------------------------------------------------------- T5
def _t5_correct(text):
    import torch
    tok, model = _load_t5()
    enc = tok(PREFIX + text, return_tensors="pt")
    if enc.input_ids.shape[1] > MAX_TOKENS:
        return text
    with torch.inference_mode():
        out = model.generate(**enc, num_beams=5, max_new_tokens=MAX_TOKENS + 50)
    return tok.decode(out[0], skip_special_tokens=True).strip() or text


def _t5_logprobs(source, targets):
    """log P(target | source) under the model, for each target."""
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
    return [t.lower_ for s, e in spans for t in doc[s:e]]


def _categorise(errant_type, old, new):
    """ERRANT type -> our category, with fixes for cases ERRANT labels differently from us."""
    if old and Counter(old) == Counter(new) and old != new:
        return ORDER
    if len(old) == len(new) == 1:
        if old[0] in _PRONOUNS and new[0] in _PRONOUNS:
            return PRONOUN  # her -> their is R:DET for ERRANT
        if {old[0], new[0]} == {"person", "people"}:
            return NUMBER
    return errant_to_category(errant_type)


def _extract_edits(src, cor):
    """Typed edits between two parsed sentences; a deletion + insertion of the same words is one move."""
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
    """Apply edits to the source text, leaving every other character exactly as typed."""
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
    """Overcorrection prevention: drop out-of-scope edits, then edits the model is not confident about."""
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


# ---------------------------------------------------------------- reporting
def _describe(src, cor, edit, rule_notes):
    """One JSON-ready edit. Pure insertions are reported on the neighbouring word so the UI can highlight them."""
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
    text, rule_notes = sentence, {}
    if mode != "model":
        doc = _parse(text)
        offset = 0
        for e in rules.find_edits(doc):
            span = doc[e.start:e.end]
            a, b = span.start_char + offset, span.end_char + offset
            if not e.replacement and text[b:b + 1] == " ":
                b += 1
            rule_notes[(span.text, e.replacement)] = e.explanation
            text = text[:a] + e.replacement + text[b:]
            offset += len(e.replacement) - (b - a)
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
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}")
    if not re.search(r"[A-Za-z]", sentence):
        return _result(sentence, [])
    with _lock:  # the models are shared between Flask's request threads
        return _run(sentence, use_guard, mode, GUARD_MARGIN if margin is None else margin)

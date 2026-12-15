"""OWNER: Member 1 (Data & preprocessing).

Sentence tokenization + cleaning. Deliberately MINIMAL: we must NOT lowercase,
stem, remove stop words or strip punctuation, because that would destroy the
grammatical information (tense, number, articles, word order) the GEC model needs.
Uses nltk's punkt tokenizer when available, otherwise a regex splitter that
protects common abbreviations.
"""
import re

_ABBREV = ["Mr", "Mrs", "Ms", "Dr", "Prof", "Sr", "Jr", "St", "vs", "etc", "e.g", "i.e", "Fig", "No"]
_PLACEHOLDER = "\u0000"


def clean_text(text: str) -> str:
    """Normalise whitespace only - never alter words, case or punctuation."""
    text = text.replace(" ", " ")
    return re.sub(r"\s+", " ", text).strip()


def _regex_split(text: str) -> list[str]:
    for a in _ABBREV:
        text = re.sub(rf"\b{re.escape(a)}\.", a + _PLACEHOLDER, text)
    # sentence end = . ! ? optionally followed by a closing quote/bracket, then a capital start
    parts = re.split(r'(?:(?<=[.!?])|(?<=[.!?]["\')\]]))\s+(?=[A-Z0-9"\'(\[])', text)
    return [p.replace(_PLACEHOLDER, ".").strip() for p in parts if p.strip()]


def split_sentences(text: str) -> list[str]:
    """Split text into sentences (empty input -> [])."""
    text = clean_text(text)
    if not text:
        return []
    try:
        from nltk.tokenize import sent_tokenize
        sents = [s.strip() for s in sent_tokenize(text) if s.strip()]
    except Exception:  # nltk or punkt data not installed -> fallback
        return _regex_split(text)
    # punkt can split after "e.g."/"i.e." mid-sentence: re-join fragments that start lowercase
    merged = []
    for s in sents:
        if merged and s[0].islower() and merged[-1].endswith(".") and merged[-1].split()[-1].rstrip(".").lower() in {a.lower() for a in _ABBREV}:
            merged[-1] += " " + s
        else:
            merged.append(s)
    return merged

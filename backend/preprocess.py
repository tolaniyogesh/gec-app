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
    """Normalise whitespace without changing words, case or punctuation.

    Args:
        text: Raw user input.

    Returns:
        The text with each run of whitespace replaced by one space and the ends trimmed.
    """
    text = text.replace(" ", " ")
    return re.sub(r"\s+", " ", text).strip()


def _regex_split(text: str) -> list[str]:
    """Split text into sentences with regular expressions (fallback without NLTK).

    The full stops of known abbreviations are hidden behind a placeholder first, so
    "Dr. Smith" is not split. A new sentence must start with a capital letter, a
    digit, or an opening quote or bracket.

    Args:
        text: Text already cleaned by clean_text().

    Returns:
        List of sentences.
    """
    for a in _ABBREV:
        text = re.sub(rf"\b{re.escape(a)}\.", a + _PLACEHOLDER, text)
    # sentence end = . ! ? optionally followed by a closing quote/bracket, then a capital start
    parts = re.split(r'(?:(?<=[.!?])|(?<=[.!?]["\')\]]))\s+(?=[A-Z0-9"\'(\[])', text)
    return [p.replace(_PLACEHOLDER, ".").strip() for p in parts if p.strip()]


def split_sentences(text: str) -> list[str]:
    """Clean the text and split it into sentences.

    Uses NLTK's punkt tokenizer, or _regex_split() if NLTK or its data is missing.
    Punkt sometimes splits after an abbreviation such as "e.g."; those pieces are
    joined again when the next one starts with a lowercase letter.

    Args:
        text: Raw user input, one or more sentences.

    Returns:
        List of sentences; an empty list for blank input.
    """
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

"""OWNER: Member 1 (Data & preprocessing).

Sentence tokenization + cleaning. Must NOT strip tense, articles, number or word order.
Replace the regex splitter with nltk/spaCy when ready; keep the function signature.
"""
import re


def clean_text(text: str) -> str:
    """Normalise whitespace only - never alter words or grammar."""
    return re.sub(r"\s+", " ", text).strip()


def split_sentences(text: str) -> list[str]:
    """Split text into sentences. TODO(Member 1): swap in nltk.sent_tokenize / spaCy."""
    text = clean_text(text)
    if not text:
        return []
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]

"""OWNER: Member 2 (NLP engine).

Public contract used by app.py AND evaluation/evaluate.py:

    correct_sentence(sentence: str, use_guard: bool = True) -> dict
      -> {"original", "corrected", "error_category", "error_span", "explanation"}

For a correct sentence: corrected == original, error_category == None.
Currently a tiny rule-based STUB so the whole app runs end to end.
TODO(Member 2): replace/extend with LanguageTool + T5 (hybrid), classification,
the overcorrection guard (use_guard) and the context-dependent tense fix.
"""
import re

# (pattern, replacement, category, explanation) - stub rules only
_RULES = [
    (r"\b(She|He|It) go\b", r"\1 goes", "Subject-verb agreement", "Third-person singular subject needs 'goes'."),
    (r"\b(He|She|It) have\b", r"\1 has", "Subject-verb agreement", "Third-person singular subject needs 'has'."),
    (r"\b(They|We|You) was\b", r"\1 were", "Subject-verb agreement", "Plural subject needs 'were'."),
    (r"\binterested on\b", "interested in", "Preposition error", "'interested' takes the preposition 'in'."),
    (r"\ban (university|unicorn|European)\b", r"a \1", "Article/determiner error", "Use 'a' before a consonant sound."),
    (r"\bdiscussed about\b", "discussed", "Preposition error", "'discuss' is transitive; no 'about'."),
]


def correct_sentence(sentence: str, use_guard: bool = True) -> dict:
    corrected, category, span, expl = sentence, None, None, None
    for pat, rep, cat, ex in _RULES:
        m = re.search(pat, corrected)
        if m:
            span = m.group(0)
            corrected = re.sub(pat, rep, corrected, count=1)
            category, expl = cat, ex
            break
    return {
        "original": sentence,
        "corrected": corrected,
        "error_category": category,
        "error_span": span,
        "explanation": expl,
    }

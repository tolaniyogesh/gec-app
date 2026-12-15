"""OWNER: Member 1. Manual-review filter for data/bea_samples.json -> data/bea_samples_reviewed.json.

Ids were removed after reading every pair. Reasons: stylistic/lexical rewrites rather than grammar
(e.g. the->this, All->Every), meaning-changing or dubious gold, truncated fragments, or an ERRANT
label that doesn't match our category. Run from repo root:  python -I tools/review_bea_samples.py
"""
import json
from pathlib import Path

DROP = {
    11, 13, 17, 18,            # tense: dubious / stylistic gold
    25, 26, 30, 32, 34, 35,    # article: lexical swaps, truncated, or really pronoun agreement
    39, 49,                    # preposition: stylistic / not a preposition fix
    51, 53, 54, 55, 56, 58, 64, 65,  # pronoun: fragment, deletions, meaning change
    77, 80,                    # word order: complex rewrites
    84, 86, 90, 94,            # plural: lexical (cook->cooking, dressing->dress ...) or multi-change
}

root = Path(__file__).resolve().parent.parent
data = json.loads((root / "data" / "bea_samples.json").read_text())
kept = [dict(s, reviewed=True) for s in data if s["id"] not in DROP]
(root / "data" / "bea_samples_reviewed.json").write_text(json.dumps(kept, indent=1, ensure_ascii=False) + "\n")
by_cat = {}
for s in kept:
    by_cat[s["category"]] = by_cat.get(s["category"], 0) + 1
print(len(data), "->", len(kept), by_cat)

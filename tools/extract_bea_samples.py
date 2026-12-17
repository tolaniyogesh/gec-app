"""OWNER: Member 1. Extract clean per-category samples + statistics from BEA-2019 (W&I+LOCNESS) M2 data.

Usage:
  python -I tools/extract_bea_samples.py <path/to/ABCN.dev.gold.bea19.m2> [--n 15] [--seed 42]
Outputs: data/bea_samples.json, data/bea_stats.json

Pretrained-model note: no model is trained or fine-tuned on this data. It is used for analysis, sample extraction,
choosing the pretrained model and guard threshold, and a second evaluation set.
Selection rule: sentences with exactly ONE annotated edit (annotator 0) of the target ERRANT type,
5-25 tokens, so that each (incorrect -> corrected) pair isolates one error category.
"""
import argparse
import collections
import json
import random
import re
from pathlib import Path

# our category -> ERRANT type predicate
CATEGORIES = {
    "Subject-verb agreement": lambda t: t == "R:VERB:SVA",
    "Verb tense": lambda t: t == "R:VERB:TENSE",
    "Article/determiner error": lambda t: t.endswith(":DET"),
    "Preposition error": lambda t: t.endswith(":PREP"),
    "Pronoun agreement": lambda t: t.endswith(":PRON"),
    "Word order": lambda t: t == "R:WO",
    "Singular/plural noun": lambda t: t == "R:NOUN:NUM",
}


def detok(tokens):
    """Join tokens into normal text.

    Removes the spaces that M2 files have before punctuation and contractions.

    Args:
        tokens: List of tokens.

    Returns:
        The sentence as a string.
    """
    s = " ".join(tokens)
    s = re.sub(r" ([.,!?;:%)\]])", r"\1", s)
    s = re.sub(r"([(\[$]) ", r"\1", s)
    s = re.sub(r" (n't|'s|'ll|'m|'re|'ve|'d)\b", r"\1", s)
    s = re.sub(r"\bdo n't\b", "don't", s)
    return s.replace(" ' ", "'").strip()


def parse_m2(path):
    """Read sentences and their annotated edits from an M2 file.

    Only the edits of annotator 0 are used.

    Args:
        path: Path to the M2 file.

    Yields:
        Tuple (tokens, edits), where each edit is (start, end, type, replacement).
    """
    for block in Path(path).read_text(encoding="utf-8").strip().split("\n\n"):
        lines = block.split("\n")
        src = lines[0][2:].split()
        edits = []
        for a in lines[1:]:
            f = a[2:].split("|||")
            s, e = map(int, f[0].split())
            if f[1] == "noop" or int(f[-1]) != 0:  # annotator 0 only
                continue
            edits.append((s, e, f[1], f[2]))
        yield src, edits


def apply(src, edits):
    """Apply annotated edits to a tokenised sentence.

    Args:
        src: Source tokens.
        edits: Edits as returned by parse_m2().

    Returns:
        List of corrected tokens.
    """
    out, i = [], 0
    for s, e, _, rep in sorted(edits):
        out += src[i:s] + (rep.split() if rep else [])
        i = e
    return out + src[i:]


def main():
    """Extract samples per category and save them with the data set statistics.

    Reads the command-line arguments and writes data/bea_samples.json and
    data/bea_stats.json.
    """
    ap = argparse.ArgumentParser()
    ap.add_argument("m2")
    ap.add_argument("--n", type=int, default=15)
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    root = Path(__file__).resolve().parent.parent

    type_counts, pools, n_sent, n_err, n_edits = collections.Counter(), collections.defaultdict(list), 0, 0, 0
    for src, edits in parse_m2(a.m2):
        n_sent += 1
        n_err += bool(edits)
        n_edits += len(edits)
        for _, _, t, _ in edits:
            type_counts[t] += 1
        if len(edits) == 1 and 5 <= len(src) <= 25:
            for cat, pred in CATEGORIES.items():
                if pred(edits[0][2]):
                    pools[cat].append({"input": detok(src), "gold": detok(apply(src, edits)),
                                       "category": cat, "errant_type": edits[0][2], "source": "BEA-2019 dev"})
    rnd = random.Random(a.seed)
    samples = []
    for cat in CATEGORIES:
        pool = pools[cat]
        rnd.shuffle(pool)
        samples += pool[: a.n]
    for i, s in enumerate(samples, 1):
        s["id"] = i
    stats = {
        "file": Path(a.m2).name, "sentences": n_sent, "sentences_with_errors": n_err,
        "total_edits": n_edits,
        "category_edit_counts": {c: sum(v for t, v in type_counts.items() if p(t)) for c, p in CATEGORIES.items()},
        "single_edit_candidates_per_category": {c: len(pools[c]) for c in CATEGORIES},
        "top_errant_types": type_counts.most_common(15),
    }
    (root / "data" / "bea_samples.json").write_text(json.dumps(samples, indent=1, ensure_ascii=False) + "\n")
    (root / "data" / "bea_stats.json").write_text(json.dumps(stats, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps(stats, indent=1))
    print(len(samples), "samples written")


if __name__ == "__main__":
    main()

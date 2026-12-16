"""OWNER: Member 4 (Evaluation).

Runs the real engine over our test data in several configurations and reports
  - precision, recall and F0.5 on ERRANT edits (an edit counts only if its span AND its correction match the gold)
  - exact-match accuracy over whole sentences
  - overcorrection rate on correct (control) sentences
  - sentences fixed per error category

Run from repo root:  python evaluation/evaluate.py
Writes evaluation/results/summary.md and evaluation/results/per_sentence.csv
"""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "evaluation" / "results"
sys.path.insert(0, str(ROOT / "backend"))
from categories import CATEGORIES  # noqa: E402
from engine import _load_annotator, correct_sentence  # noqa: E402

CONFIGS = {
    "Rules only": dict(mode="rules"),
    "T5 only, no guard": dict(mode="model", use_guard=False),
    "T5 only + guard": dict(mode="model", use_guard=True),
    "Hybrid, no guard": dict(mode="hybrid", use_guard=False),
    "Hybrid + guard (final)": dict(mode="hybrid", use_guard=True),
}


def load(name):
    """Read a JSON file from the data folder.

    Args:
        name: File name, for example "test_set.json".

    Returns:
        The parsed content.
    """
    return json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))


def datasets():
    """Load all evaluation sets.

    The corrected BEA sentences are used a second time as correct sentences, to
    measure overcorrection on realistic text.

    Returns:
        Dictionary from set name to a list of items with id, input, gold and category.
    """
    bea = load("bea_samples_reviewed.json")
    return {
        "test": load("test_set.json"),
        "hard_controls": load("hard_controls.json"),
        "bea_errors": bea,
        "bea_controls": [{**d, "input": d["gold"], "category": None} for d in bea],
    }


def edit_set(source, target):
    """Find the ERRANT edits between two sentences.

    Args:
        source: Original sentence.
        target: Gold or system correction.

    Returns:
        Set of (start, end, correction) with token positions in the source.
    """
    a = _load_annotator()
    edits = a.annotate(a.parse(source, tokenise=True), a.parse(target, tokenise=True))
    return {(e.o_start, e.o_end, e.c_str) for e in edits if e.type != "noop"}


def prf(tp, fp, fn, beta=0.5):
    """Calculate precision, recall and F-score from edit counts.

    Args:
        tp: Proposed edits that match the gold.
        fp: Proposed edits that do not match the gold.
        fn: Gold edits that were not proposed.
        beta: Weight of recall against precision; 0.5 favours precision.

    Returns:
        Tuple (precision, recall, F-beta). Precision is 1.0 when nothing was proposed,
        and recall is 1.0 when there was nothing to find.
    """
    p = tp / (tp + fp) if tp + fp else 1.0  # no edits proposed -> no wrong edits
    r = tp / (tp + fn) if tp + fn else 1.0
    b = beta * beta
    return p, r, (1 + b) * p * r / (b * p + r) if p + r else 0.0


def score(items, outputs):
    """Compare system outputs with the gold corrections of one data set.

    Args:
        items: Test items with input, gold and category.
        outputs: Results of correct_sentence() in the same order.

    Returns:
        Dictionary with edit counts (tp, fp, fn), the metrics (p, r, f), and sentence
        counts: errors fixed, exact matches, correct sentences changed, fixed sentences
        with the right category label, and fixed sentences per category.
    """
    tp = fp = fn = 0
    for d, out in zip(items, outputs):
        gold, hyp = edit_set(d["input"], d["gold"]), edit_set(d["input"], out["corrected"])
        tp, fp, fn = tp + len(gold & hyp), fp + len(hyp - gold), fn + len(gold - hyp)
    p, r, f = prf(tp, fp, fn)
    errors = [(d, o) for d, o in zip(items, outputs) if d["input"] != d["gold"]]
    controls = [(d, o) for d, o in zip(items, outputs) if d["input"] == d["gold"]]
    fixed = [(d, o) for d, o in errors if o["corrected"] == d["gold"]]
    return {
        "tp": tp, "fp": fp, "fn": fn, "p": p, "r": r, "f": f,
        "fixed": len(fixed), "errors": len(errors),
        "exact": sum(o["corrected"] == d["gold"] for d, o in zip(items, outputs)), "n": len(items),
        "changed": sum(o["corrected"] != d["input"] for d, o in controls), "controls": len(controls),
        "label_ok": sum(o["error_category"] == d["category"] for d, o in fixed),
        "by_category": Counter(d["category"] for d, _ in fixed),
    }


def ratio(k, n):
    """Format a count as "k/n (percent)".

    Args:
        k: Number of cases.
        n: Total, greater than zero.
    """
    return f"{k}/{n} ({100 * k / n:.1f}%)"


def metric_table(scores):
    """Build the Markdown table that compares the configurations.

    Args:
        scores: Dictionary from configuration name to the result of score().

    Returns:
        Markdown table as a string.
    """
    rows = ["| Configuration | TP | FP | FN | Precision | Recall | F0.5 | Exact match |", "|---|---|---|---|---|---|---|---|"]
    for name, s in scores.items():
        rows.append(f"| {name} | {s['tp']} | {s['fp']} | {s['fn']} | {s['p']:.3f} | {s['r']:.3f} | {s['f']:.3f} | "
                    f"{ratio(s['exact'], s['n'])} |")
    return "\n".join(rows)


def main():
    """Evaluate every configuration on every data set and save the results.

    Writes summary.md (tables) and per_sentence.csv (every output) to
    evaluation/results, and prints the summary.
    """
    data = datasets()
    scores, rows = {ds: {} for ds in data}, []
    for name, kwargs in CONFIGS.items():
        print("running:", name, flush=True)
        for ds, items in data.items():
            outputs = [correct_sentence(d["input"], **kwargs) for d in items]
            scores[ds][name] = score(items, outputs)
            rows += [{"configuration": name, "dataset": ds, "id": d["id"], "input": d["input"], "gold": d["gold"],
                      "output": o["corrected"], "gold_category": d["category"] or "", "predicted_category": o["error_category"] or "",
                      "exact_match": o["corrected"] == d["gold"]} for d, o in zip(items, outputs)]

    test = scores["test"]
    n_err = Counter(d["category"] for d in data["test"] if d["category"])
    over = ["| Configuration | Test-set controls | Hard controls | BEA corrected sentences* |", "|---|---|---|---|"]
    for name in CONFIGS:
        over.append(f"| {name} | " + " | ".join(ratio(scores[ds][name]["changed"], scores[ds][name]["controls"])
                                                for ds in ("test", "hard_controls", "bea_controls")) + " |")
    cats = ["| Category | " + " | ".join(CONFIGS) + " |", "|---" * (len(CONFIGS) + 1) + "|"]
    for c in CATEGORIES:
        cats.append(f"| {c} | " + " | ".join(f"{test[n]['by_category'][c]}/{n_err[c]}" for n in CONFIGS) + " |")
    cats.append("| **All** | " + " | ".join(f"{test[n]['fixed']}/{test[n]['errors']}" for n in CONFIGS) + " |")
    labels = ", ".join(f"{n}: {s['label_ok']}/{s['fixed']}" for n, s in test.items())

    summary = "\n\n".join([
        "# Evaluation results\n\nGenerated by `python evaluation/evaluate.py`. Do not edit by hand.",
        f"## Test set ({test['Rules only']['errors']} incorrect + {test['Rules only']['controls']} correct sentences)", metric_table(test),
        "## Incorrect test sentences fixed exactly, by category", "\n".join(cats),
        f"Correct category label on the fixed sentences: {labels}.",
        "## Overcorrection: correct sentences that were changed", "\n".join(over),
        "## BEA-2019 reviewed samples* (69 incorrect sentences)", metric_table(scores["bea_errors"]),
        "\\* The model and the guard threshold were chosen on the BEA samples, so those figures are slightly optimistic.",
    ]) + "\n"
    OUT.mkdir(exist_ok=True)
    (OUT / "summary.md").write_text(summary, encoding="utf-8")
    with open(OUT / "per_sentence.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    print(summary)


if __name__ == "__main__":
    main()

"""OWNER: Member 2. Choose engine.GUARD_MARGIN on the reviewed BEA-2019 samples (NOT on data/test_set.json).

For each margin: how many incorrect samples are fixed exactly, and how many of the 69 gold (correct)
sentences are wrongly modified.  Run from repo root:  python tools/tune_guard.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
from engine import correct_sentence  # noqa: E402

dev = json.loads((ROOT / "data" / "bea_samples_reviewed.json").read_text())


def report(name, **kw):
    """Print how one configuration performs on the BEA samples.

    Args:
        name: Label for the printed line.
        **kw: Options passed on to correct_sentence().
    """
    fixed = sum(correct_sentence(d["input"], **kw)["corrected"] == d["gold"] for d in dev)
    over = sum(correct_sentence(d["gold"], **kw)["corrected"] != d["gold"] for d in dev)
    print(f"{name:<28} fixed {fixed:>2}/{len(dev)}   correct sentences modified {over:>2}/{len(dev)}", flush=True)


if __name__ == "__main__":
    report("rules only", mode="rules")
    report("model only, no guard", mode="model", use_guard=False)
    report("hybrid, no guard", use_guard=False)
    for m in (0, 0.25, 0.5, 1, 1.5, 2, 3):
        report(f"hybrid, guard margin {m}", margin=m)

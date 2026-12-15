"""OWNER: Member 4 (Evaluation).

Runs backend.engine.correct_sentence over data/test_set.json and reports metrics.
Currently implements exact-match and overcorrection rate only.
TODO(Member 4): add ERRANT-based precision / recall / F0.5, GLEU, per-category
breakdown, and a comparison table across configs (e.g. use_guard on/off, LanguageTool vs T5).
Run from repo root:  python evaluation/evaluate.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
from engine import correct_sentence  # noqa: E402


def evaluate(use_guard: bool = True) -> dict:
    data = json.loads((ROOT / "data" / "test_set.json").read_text())
    exact = over = n_ctrl = n_err = 0
    for item in data:
        out = correct_sentence(item["input"], use_guard=use_guard)["corrected"]
        exact += out == item["gold"]
        if item["input"] == item["gold"]:  # control sentence
            n_ctrl += 1
            over += out != item["input"]
        else:
            n_err += 1
    return {
        "use_guard": use_guard,
        "n_total": len(data),
        "exact_match": exact / len(data),
        "overcorrection_rate": over / n_ctrl if n_ctrl else None,
    }


if __name__ == "__main__":
    for guard in (True, False):
        print(evaluate(guard))

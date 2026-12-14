"""Replay the eight-pair regression without calling a model."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dialbench.analysis import summarise  # noqa: E402


def records(shared):
    return [
        {
            "model": model,
            "family": "arith",
            "dial": i / 10,
            "instance_id": f"x{i}",
            "digest": f"same-question-{i}" if shared else f"{model}-question-{i}",
            "correct": model == "A",
        }
        for model in ("A", "B")
        for i in range(8)
    ]


def main():
    different = summarise(records(False), reps=5)["pairs"][0]
    shared = summarise(records(True), reps=5)["pairs"][0]
    if (different["n"], different["p"], different["p_holm"]) != (0, None, None):
        raise SystemExit("Incorrectly scored different questions as a paired comparison")
    if (shared["n"], shared["p"], shared["p_holm"]) != (8, 0.0078125, 0.0078125):
        raise SystemExit("Failed to retain eight true pairs in the positive control")
    print("Same IDs, different questions: 0 pairs, no paired p-value.")
    print("Same questions (positive control): 8 pairs, exact paired p = 0.0078125.")


if __name__ == "__main__":
    main()

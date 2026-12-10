"""Evaluation runner: 30 self-labeled cases through the real graph.

Run from the project root:  python eval/run_eval.py
Labels were written by the project author (self-labeled, small set), so
treat the numbers as a sanity check, not a benchmark.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.evaluation import run_evaluation  # noqa: E402


def main() -> None:
    result = run_evaluation()
    print(f"Cases: {result['cases']} (self-labeled)")
    print(f"Category accuracy: {result['category_correct']}/{result['category_total']} = {result['category_accuracy']:.1%}")
    print(f"In-scope detection: {result['scope_correct']}/{result['scope_total']} = {result['scope_accuracy']:.1%}")
    print(f"Escalation-level accuracy: {result['level_correct']}/{result['level_total']} = {result['level_accuracy']:.1%}")
    print(f"Average latency: {result['average_latency_seconds']:.2f}s per case (template mode)")
    if result["failures"]:
        print("Failures (id, field, expected, got):")
        for failure in result["failures"]:
            print(" ", (failure["id"], failure["field"], failure["expected"], failure["got"]))
    else:
        print("No failures on this small self-labeled set.")


if __name__ == "__main__":
    main()

"""Evaluation runner: 30 self-labeled cases through the real graph.

Run from the project root:  python eval/run_eval.py
Labels were written by the project author (self-labeled, small set), so
treat the numbers as a sanity check, not a benchmark.
"""
import json
import os
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.pop("GROQ_API_KEY", None)  # evaluate the deterministic path

from langgraph.types import Command  # noqa: E402

from core.graph import build_graph  # noqa: E402
from core.state import initial_state  # noqa: E402

CASES = Path(__file__).with_name("test_cases.jsonl")


def main() -> None:
    graph = build_graph()
    rows = [json.loads(line) for line in CASES.read_text(encoding="utf-8").splitlines() if line.strip()]
    cat_total = cat_ok = scope_ok = level_total = level_ok = 0
    latencies = []
    failures = []
    for case in rows:
        config = {"configurable": {"thread_id": uuid.uuid4().hex}}
        started = time.time()
        result = graph.invoke(initial_state(case["text"]), config)
        rounds = 0
        while result.get("__interrupt__") and rounds < 3:
            result = graph.invoke(Command(resume="maloom nahi"), config)
            rounds += 1
        latencies.append(time.time() - started)

        if result.get("in_scope") == case["expected_in_scope"]:
            scope_ok += 1
        else:
            failures.append((case["id"], "scope", case["expected_in_scope"],
                             result.get("in_scope")))
        if case["expected_category"]:
            cat_total += 1
            if result.get("category") == case["expected_category"]:
                cat_ok += 1
            else:
                failures.append((case["id"], "category",
                                 case["expected_category"], result.get("category")))
        if case["expected_level"]:
            level_total += 1
            if result.get("escalation_level") == case["expected_level"]:
                level_ok += 1
            else:
                failures.append((case["id"], "level", case["expected_level"],
                                 result.get("escalation_level")))

    print(f"Cases: {len(rows)} (self-labeled)")
    print(f"Category accuracy: {cat_ok}/{cat_total} = {cat_ok / cat_total:.1%}")
    print(f"In-scope detection: {scope_ok}/{len(rows)} = {scope_ok / len(rows):.1%}")
    print(f"Escalation-level accuracy: {level_ok}/{level_total} = {level_ok / level_total:.1%}")
    print(f"Average latency: {sum(latencies) / len(latencies):.2f}s per case (template mode)")
    if failures:
        print("Failures (id, field, expected, got):")
        for failure in failures:
            print(" ", failure)
    else:
        print("No failures on this small self-labeled set.")


if __name__ == "__main__":
    main()

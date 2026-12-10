"""Actual evaluation runner shared by CLI and Streamlit dashboard.

The 30 cases are self-labeled by the project author. Results are a sanity /
regression check, not an independent benchmark.
"""
from __future__ import annotations

import json
import os
import time
import uuid
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List

from langgraph.types import Command

from core.graph import build_graph
from core.state import initial_state

CASES_PATH = Path(__file__).resolve().parent.parent / "eval" / "test_cases.jsonl"


def load_cases(path: Path = CASES_PATH) -> List[Dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()]


def run_evaluation(path: Path = CASES_PATH) -> Dict[str, Any]:
    # Evaluate deterministic template path, not optional LLM polish.
    old_key = os.environ.pop("GROQ_API_KEY", None)
    try:
        graph = build_graph()
        rows = load_cases(path)
        cat_total = cat_ok = scope_ok = level_total = level_ok = 0
        latencies: List[float] = []
        failures: List[Dict[str, Any]] = []
        category_pairs: Counter = Counter()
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
                failures.append({"id": case["id"], "field": "scope",
                                 "expected": case["expected_in_scope"],
                                 "got": result.get("in_scope")})
            if case["expected_category"]:
                cat_total += 1
                category_pairs[(case["expected_category"], result.get("category"))] += 1
                if result.get("category") == case["expected_category"]:
                    cat_ok += 1
                else:
                    failures.append({"id": case["id"], "field": "category",
                                     "expected": case["expected_category"],
                                     "got": result.get("category")})
            if case["expected_level"]:
                level_total += 1
                if result.get("escalation_level") == case["expected_level"]:
                    level_ok += 1
                else:
                    failures.append({"id": case["id"], "field": "level",
                                     "expected": case["expected_level"],
                                     "got": result.get("escalation_level")})
        return {
            "cases": len(rows),
            "category_correct": cat_ok,
            "category_total": cat_total,
            "category_accuracy": cat_ok / cat_total if cat_total else 0,
            "scope_correct": scope_ok,
            "scope_total": len(rows),
            "scope_accuracy": scope_ok / len(rows) if rows else 0,
            "level_correct": level_ok,
            "level_total": level_total,
            "level_accuracy": level_ok / level_total if level_total else 0,
            "average_latency_seconds": sum(latencies) / len(latencies) if latencies else 0,
            "failures": failures,
            "category_pairs": [
                {"expected": expected, "predicted": predicted, "count": count}
                for (expected, predicted), count in sorted(category_pairs.items())
            ],
            "limitation": ("30 self-labeled cases; labels author ne likhe hain. "
                           "Ye sanity/regression check hai, independent benchmark nahi."),
        }
    finally:
        if old_key is not None:
            os.environ["GROQ_API_KEY"] = old_key

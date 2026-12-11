"""Adapter: hard-eval script ko asli LangGraph se jodta hai.

predict(text) graph ko chalata hai. Clarifier (human-in-the-loop) ko
"maloom nahi" jawab de kar auto-skip kiya jata hai, warna eval interrupt
par ruk jayegi. Template mode mein GROQ_API_KEY hata di jati hai taake
numbers deterministic rules ke hon; LLM mode sirf tab jab key mojood ho.
"""
from __future__ import annotations

import os
import uuid

from langgraph.types import Command

from core.graph import build_graph
from core.state import initial_state

_GRAPH = None


def _graph():
    global _GRAPH
    if _GRAPH is None:
        _GRAPH = build_graph()
    return _GRAPH


def predict(text: str, use_llm: bool = False) -> dict:
    old_key = None
    if not use_llm:
        old_key = os.environ.pop("GROQ_API_KEY", None)
    try:
        graph = _graph()
        config = {"configurable": {"thread_id": uuid.uuid4().hex}}
        result = graph.invoke(initial_state(text), config)
        rounds = 0
        while result.get("__interrupt__") and rounds < 3:
            result = graph.invoke(Command(resume="maloom nahi"), config)
            rounds += 1
    finally:
        if old_key is not None:
            os.environ["GROQ_API_KEY"] = old_key
    threat = (
        "dhamki" in (result.get("refer_out_reason") or "")
        or any("Dhamki" in issue for issue in result.get("critic_issues", []))
    )
    return {
        "in_scope": bool(result.get("in_scope")),
        "category": result.get("category") if result.get("in_scope") else None,
        "level": result.get("escalation_level") if result.get("in_scope") else None,
        "threat_flagged": threat,
        "draft_method": result.get("draft_method"),
    }

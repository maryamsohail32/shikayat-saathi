"""Service layer shared by the FastAPI backend and the Streamlit UI.

One place that:
- runs the LangGraph Supervisor workflow with a checkpointer thread_id
  (conversation memory: a clarification answer resumes the same thread),
- converts graph state into a clean JSON-able result,
- turns failures into structured errors instead of stack traces.
"""
from __future__ import annotations

import uuid
from typing import Any, Dict, Optional

from langgraph.types import Command

from core.graph import build_graph
from core.report import DISCLAIMER
from core.state import initial_state
from core.supervisor import annotate_trace, routing_summary

_GRAPH = None


def get_graph():
    """Single compiled graph with MemorySaver checkpointer.

    The checkpointer is what gives conversation memory: state is saved
    per thread_id, so a follow-up message on the same thread resumes
    exactly where the Clarifier paused.
    """
    global _GRAPH
    if _GRAPH is None:
        _GRAPH = build_graph()
    return _GRAPH


def _pending_interrupt(graph, config) -> Optional[str]:
    snapshot = graph.get_state(config)
    for task in getattr(snapshot, "tasks", []) or []:
        for interrupt in getattr(task, "interrupts", []) or []:
            value = getattr(interrupt, "value", interrupt)
            if isinstance(value, dict):
                return value.get("question") or str(value)
            return str(value)
    return None


def result_payload(state: Dict[str, Any], thread_id: str,
                   pending_question: Optional[str] = None) -> Dict[str, Any]:
    if pending_question:
        status = "needs_clarification"
    elif not state.get("in_scope", True):
        status = "referred_out"
    else:
        status = "completed"
    routing = routing_summary(state)
    return {
        "thread_id": thread_id,
        "status": status,
        "pending_question": pending_question,
        "supervisor_route": routing["supervisor_route"],
        "supervisor_decisions": routing["supervisor_decisions"],
        "active_sub_agent": routing["active_sub_agent"],
        "sub_agents_visited": routing["sub_agents_visited"],
        "category": state.get("category"),
        "severity": state.get("severity"),
        "confidence": state.get("confidence"),
        "escalation_level": state.get("escalation_level"),
        "authority": state.get("authority"),
        "authority_reason": state.get("authority_reason"),
        "escalation_ladder": state.get("escalation_ladder", []),
        "facts": state.get("facts", {}),
        "missing_fields": state.get("missing_fields", []),
        "summary_roman_urdu": state.get("summary_roman_urdu"),
        "draft": state.get("draft"),
        "draft_urdu": state.get("draft_urdu"),
        "draft_method": state.get("draft_method"),
        "llm_mode": state.get("llm_mode"),
        "critic_passed": state.get("critic_passed"),
        "critic_issues": state.get("critic_issues", []),
        "needs_review": state.get("needs_review", False),
        "action_plan": state.get("action_plan", []),
        "evidence_checklist": state.get("evidence_checklist", []),
        "followup_dates": state.get("followup_dates", []),
        "refer_out_reason": state.get("refer_out_reason"),
        "trace": annotate_trace(state.get("trace", [])),
        "disclaimer": DISCLAIMER,
    }


def run_chat(message: str, tone: str = "polite",
             thread_id: Optional[str] = None,
             graph=None) -> Dict[str, Any]:
    """Run one chat turn.

    - No thread_id: new conversation, Supervisor routes the complaint.
    - thread_id of a paused thread: the message is the clarification
      answer and the same checkpointed thread resumes (memory).
    - thread_id of a finished thread: a fresh complaint on that thread.
    """
    graph = graph or get_graph()
    thread_id = thread_id or uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread_id}}
    try:
        pending = _pending_interrupt(graph, config) if thread_id else None
        if pending:
            graph.invoke(Command(resume=message), config)
        else:
            graph.invoke(initial_state(message, tone=tone), config)
        state = dict(graph.get_state(config).values)
        return result_payload(state, thread_id,
                              _pending_interrupt(graph, config))
    except Exception as exc:  # structured error, never a stack trace
        return {
            "thread_id": thread_id,
            "status": "error",
            "error": {"type": type(exc).__name__,
                      "message": "Complaint process nahi ho saki. "
                                 "Dobara koshish karein."},
            "disclaimer": DISCLAIMER,
        }


def thread_state(thread_id: str, graph=None) -> Optional[Dict[str, Any]]:
    """Checkpointed conversation state for a thread, or None."""
    graph = graph or get_graph()
    config = {"configurable": {"thread_id": thread_id}}
    snapshot = graph.get_state(config)
    if not snapshot.values:
        return None
    return result_payload(dict(snapshot.values), thread_id,
                          _pending_interrupt(graph, config))

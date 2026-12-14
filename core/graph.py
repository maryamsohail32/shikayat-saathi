"""LangGraph workflow assembly for Shikayat Saathi.

Flow:
  START -> Supervisor Agent (routes to specialized sub-agents)
        -> Safety Router --(out of scope)--> Refer Out -> END
                | in scope
                v
  Intake -> Triage -> Completeness Checker
                ^              | missing info (max 2 rounds)
                |              v
                +--- Clarifier (interrupt: human-in-the-loop)
                               | complete
                               v
  Authority Router -> Drafter -> Critic --(issues, max 2 revisions)--> Drafter
                                    | passed / limit reached
                                    v
                              Action Planner -> END
"""
from __future__ import annotations

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from core import nodes, rules
from core.supervisor import supervisor_node
from core.state import ComplaintState


# Routing decisions live in core/rules.py (unit-tested there); these
# aliases keep the graph wiring readable.
_after_safety = rules.route_after_safety
_after_completeness = rules.route_after_completeness
_after_critic = rules.route_after_critic


def build_graph(checkpointer=None):
    graph = StateGraph(ComplaintState)
    graph.add_node("supervisor", supervisor_node)
    graph.add_node("safety_router", nodes.safety_router)
    graph.add_node("refer_out", nodes.refer_out)
    graph.add_node("intake", nodes.intake)
    graph.add_node("triage", nodes.triage)
    graph.add_node("completeness_check", nodes.completeness_check)
    graph.add_node("clarifier", nodes.clarifier)
    graph.add_node("authority_router", nodes.authority_router)
    graph.add_node("drafter", nodes.drafter)
    graph.add_node("critic", nodes.critic)
    graph.add_node("action_planner", nodes.action_planner)

    graph.add_edge(START, "supervisor")
    graph.add_edge("supervisor", "safety_router")
    graph.add_conditional_edges("safety_router", _after_safety,
                                {"intake": "intake", "refer_out": "refer_out"})
    graph.add_edge("refer_out", END)
    graph.add_edge("intake", "triage")
    graph.add_edge("triage", "completeness_check")
    graph.add_conditional_edges("completeness_check", _after_completeness,
                                {"clarifier": "clarifier",
                                 "authority_router": "authority_router"})
    graph.add_edge("clarifier", "intake")  # loop back with the user's answer
    graph.add_edge("authority_router", "drafter")
    graph.add_edge("drafter", "critic")
    graph.add_conditional_edges("critic", _after_critic,
                                {"drafter": "drafter",
                                 "action_planner": "action_planner"})
    graph.add_edge("action_planner", END)
    return graph.compile(checkpointer=checkpointer or MemorySaver())

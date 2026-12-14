"""Supervisor layer for the Shikayat Saathi LangGraph workflow.

Final Capstone architecture (Supervisor-Subagent):

    Supervisor Agent
      -> Intake & Triage Agent      (safety, intake, triage, clarifier)
      -> Authority & Source Agent   (authority router + verified KB tools)
      -> Drafting & Critic Agent    (drafter + critic loop)
      -> Action Planning Agent      (evidence, follow-up, escalation)

The Supervisor is the first LangGraph node. It reads the complaint,
records a routing decision in shared state, and hands execution to the
specialized sub-agents in order. Each sub-agent owns distinct worker
nodes and distinct tool bindings, so the trace can show exactly which
sub-agent and which tool handled every step. Conditional edges inside
the graph (refer-out, clarifier loop, critic loop) still decide the
fine-grained path; the Supervisor decides the sub-agent route and
explains it.
"""
from __future__ import annotations

import time
from typing import Any, Dict, List

# --- Sub-agent registry: distinct roles, worker nodes, tool bindings ---
SUB_AGENTS: List[Dict[str, Any]] = [
    {
        "id": "intake_triage",
        "name": "Intake & Triage Agent",
        "role": "Samajhna: scope check, facts nikalna, category decide karna, "
                "missing info par user se sawal poochna.",
        "nodes": ["safety_router", "intake", "triage",
                  "completeness_check", "clarifier", "refer_out"],
        "tools": ["fact_extraction (core.nodes)",
                  "category_rules (core.rules)",
                  "clarifier_interrupt (LangGraph interrupt)"],
    },
    {
        "id": "authority_source",
        "name": "Authority & Source Agent",
        "role": "Decide karna: company, formal written complaint ya "
                "regulator, verified official source ke sath.",
        "nodes": ["authority_router"],
        "tools": ["authority_kb (data/authorities.json via core.kb)",
                  "official_source_finder (core.source_finder)"],
    },
    {
        "id": "drafting_critic",
        "name": "Drafting & Critic Agent",
        "role": "Letter banana aur check karna: English/Urdu draft, "
                "PII masking, critic revision loop.",
        "nodes": ["drafter", "critic"],
        "tools": ["template_letter (core.nodes)",
                  "groq_llm_polish (core.llm, optional)",
                  "pii_masking (core.privacy)"],
    },
    {
        "id": "action_planning",
        "name": "Action Planning Agent",
        "role": "Plan banana: evidence checklist, follow-up dates aur "
                "escalation ladder.",
        "nodes": ["action_planner"],
        "tools": ["evidence_checklist (core.nodes)",
                  "followup_reminders (core.presentation)",
                  "escalation_ladder (core.kb)"],
    },
]

NODE_TO_SUB_AGENT: Dict[str, str] = {
    node: agent["id"] for agent in SUB_AGENTS for node in agent["nodes"]
}
SUB_AGENT_BY_ID: Dict[str, Dict[str, Any]] = {a["id"]: a for a in SUB_AGENTS}

# Which tool each worker node primarily uses (for UI/API trace display).
NODE_TO_TOOL: Dict[str, str] = {
    "supervisor": "supervisor_router (core.supervisor)",
    "safety_router": "category_rules (core.rules)",
    "refer_out": "category_rules (core.rules)",
    "intake": "fact_extraction (core.nodes)",
    "triage": "category_rules (core.rules)",
    "completeness_check": "category_rules (core.rules)",
    "clarifier": "clarifier_interrupt (LangGraph interrupt)",
    "authority_router": "authority_kb (data/authorities.json via core.kb)",
    "drafter": "template_letter / groq_llm_polish (core.llm)",
    "critic": "critic_rules (core.rules)",
    "action_planner": "evidence_checklist (core.nodes)",
}

# Trace entries store display names; map them back to node ids.
TRACE_NAME_TO_NODE: Dict[str, str] = {
    "Supervisor": "supervisor",
    "Safety Router": "safety_router",
    "Refer Out": "refer_out",
    "Intake": "intake",
    "Triage": "triage",
    "Completeness Checker": "completeness_check",
    "Clarifier": "clarifier",
    "Authority Router": "authority_router",
    "Drafter": "drafter",
    "Critic": "critic",
    "Action Planner": "action_planner",
}

_CATEGORY_HINTS: Dict[str, List[str]] = {
    "electricity": ["bijli", "electric", "k-electric", "kelectric", "wapda",
                    "lesco", "meter", "load shedding", "loadshedding"],
    "gas": ["gas", "ssgc", "sngpl", "cylinder"],
    "telecom": ["internet", "wifi", "ptcl", "jazz", "zong", "telenor",
                "ufone", "broadband", "signal", "package"],
    "banking": ["bank", "account", "card", "atm", "transaction", "meezan",
                "hbl", "ubl", "alfalah", "easypaisa", "jazzcash"],
    "ecommerce": ["order", "daraz", "parcel", "courier", "delivery",
                  "refund", "seller", "online"],
}


def category_hint(text: str) -> str | None:
    """Cheap keyword hint so the Supervisor can explain its route.

    This is only a routing hint for the decision trace. The Triage
    worker node makes the real category decision later.
    """
    low = (text or "").lower()
    best, best_hits = None, 0
    for category, words in _CATEGORY_HINTS.items():
        hits = sum(1 for w in words if w in low)
        if hits > best_hits:
            best, best_hits = category, hits
    return best


def supervisor_plan(text: str) -> Dict[str, Any]:
    """Return the Supervisor routing decision for a new complaint."""
    hint = category_hint(text)
    route = [agent["id"] for agent in SUB_AGENTS]
    if hint:
        reason = (f"Complaint mein {hint} ke signals mile. Route: "
                  "Intake & Triage -> Authority & Source -> "
                  "Drafting & Critic -> Action Planning.")
    else:
        reason = ("Category abhi clear nahi, is liye pehle Intake & Triage "
                  "Agent samjhega, phir Authority & Source, Drafting & "
                  "Critic aur Action Planning chalenge.")
    return {"route": route, "category_hint": hint, "reason": reason,
            "first_sub_agent": route[0]}


def supervisor_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """LangGraph node: record the Supervisor decision in shared state."""
    started = time.perf_counter()
    plan = supervisor_plan(state.get("raw_text", ""))
    decision = {
        "supervisor": "Supervisor Agent",
        "route": plan["route"],
        "category_hint": plan["category_hint"],
        "reason": plan["reason"],
        "next_sub_agent": plan["first_sub_agent"],
    }
    return {
        "supervisor_route": plan["route"],
        "supervisor_decisions": [decision],
        "active_sub_agent": plan["first_sub_agent"],
        "trace": [{
            "node": "Supervisor",
            "decision": plan["reason"],
            "latency_ms": round((time.perf_counter() - started) * 1000, 2),
            "input_summary": (state.get("raw_text", "")[:120]),
            "output_summary": "Route: " + " -> ".join(plan["route"]),
            "edge": "supervisor -> safety_router (sub-agent route decided)",
            "sub_agent": "supervisor",
            "tool": NODE_TO_TOOL["supervisor"],
        }],
    }


def annotate_trace(trace: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Add sub_agent + tool to every trace entry for UI/API display."""
    annotated = []
    for entry in trace or []:
        node_id = TRACE_NAME_TO_NODE.get(entry.get("node", ""), "")
        item = dict(entry)
        item.setdefault("node_id", node_id)
        item.setdefault("sub_agent",
                        "supervisor" if node_id == "supervisor"
                        else NODE_TO_SUB_AGENT.get(node_id, ""))
        item.setdefault("tool", NODE_TO_TOOL.get(node_id, ""))
        annotated.append(item)
    return annotated


def routing_summary(state: Dict[str, Any]) -> Dict[str, Any]:
    """Compact supervisor routing view for API responses and the UI."""
    trace = annotate_trace(state.get("trace", []))
    visited: List[str] = []
    for entry in trace:
        sub = entry.get("sub_agent")
        if sub and sub != "supervisor" and sub not in visited:
            visited.append(sub)
    return {
        "supervisor_route": state.get("supervisor_route")
        or [a["id"] for a in SUB_AGENTS],
        "supervisor_decisions": state.get("supervisor_decisions", []),
        "active_sub_agent": visited[-1] if visited
        else state.get("active_sub_agent"),
        "sub_agents_visited": visited,
        "sub_agents": SUB_AGENTS,
    }

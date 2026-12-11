"""
diagram.py - LangGraph workflow ka rendered diagram (raw Mermaid code ki jagah).

st.graphviz_chart DOT string ko browser mein render karta hai, isliye alag se
Graphviz install karne ki zarurat nahi.

ZAROORI (viva honesty): NODE_KIND ko apne asli code ke mutabiq theek karo.
Agar tum "llm" likho aur node mein LLM call hi na ho, teacher pakar lega.
  llm   = node LLM call karta hai
  rule  = sirf Python rules / regex / if-else
  tool  = KB lookup, date calculator jaise tools
  human = user se input ka intezar (human-in-the-loop)
"""
from __future__ import annotations

from typing import Iterable

import streamlit as st

from core.theme import chip_html, show

# Node key -> (screen par dikhne wala naam)
LABELS: dict[str, str] = {
    "safety_router": "Safety Router",
    "refer_out": "Refer Out",
    "intake": "Intake",
    "triage": "Triage",
    "completeness_check": "Completeness Check",
    "clarifier": "Clarifier",
    "authority_router": "Authority Router",
    "drafter": "Drafter",
    "critic": "Critic",
    "action_planner": "Action Planner",
}

# Adapted to actual v3 code: only Drafter calls the LLM (Groq polish, optional);
# Intake/Triage/Critic are deterministic rules; Authority/Action use KB/tools.
NODE_KIND: dict[str, str] = {
    "safety_router": "rule",
    "refer_out": "rule",
    "intake": "rule",
    "triage": "rule",
    "completeness_check": "rule",
    "clarifier": "human",
    "authority_router": "tool",
    "drafter": "llm",
    "critic": "rule",
    "action_planner": "tool",
}

# kind -> (fill, border, legend naam, chip tone)
KIND_STYLE: dict[str, tuple[str, str, str, str]] = {
    "llm": ("#103D31", "#2EE6A8", "LLM agent", "primary"),
    "rule": ("#12291F", "#C3D6CC", "Rule-based", "neutral"),
    "tool": ("#0C1D17", "#2EE6A8", "Tool / KB", "neutral"),
    "human": ("#3A2A0C", "#FFB84D", "Human-in-the-loop", "amber"),
}

# (from, to, label, conditional?)  -- conditional edges dashed dikhte hain.
# Ye tumhare Mermaid output (screenshot) se match karta hai.
EDGES: list[tuple[str, str, str, bool]] = [
    ("__start__", "safety_router", "", False),
    ("safety_router", "intake", "in scope", True),
    ("safety_router", "refer_out", "out of scope", True),
    ("intake", "triage", "", False),
    ("triage", "completeness_check", "", False),
    ("completeness_check", "authority_router", "info complete", True),
    ("completeness_check", "clarifier", "info missing", True),
    ("clarifier", "intake", "user ne jawab diya", False),
    ("authority_router", "drafter", "", False),
    ("drafter", "critic", "", False),
    ("critic", "action_planner", "passed / max revisions", True),
    ("critic", "drafter", "issues: revise", True),
    ("action_planner", "__end__", "", False),
    ("refer_out", "__end__", "", False),
]


def build_dot(active: str | None = None, visited: Iterable[str] = ()) -> str:
    """Graphviz DOT string banata hai.
    active: jo node abhi chal raha hai (solid off-white fill se highlight).
    visited: wo nodes jo run mein aa chuke (mota border).
    """
    visited_set = set(visited)
    lines = [
        "digraph G {",
        '  rankdir=TB; bgcolor="transparent"; nodesep=0.5; ranksep=0.55; pad=0.3;',
        '  node [shape=box style="rounded,filled" fontname="Helvetica-Bold" fontsize=15 '
        'fontcolor="#F2F8F5" penwidth=2 margin="0.3,0.16"];',
        '  edge [color="#C3D6CC" fontcolor="#C3D6CC" fontname="Helvetica" fontsize=12 penwidth=1.7 arrowsize=0.9];',
        '  "__start__" [label="START" shape=circle fixedsize=true width=0.85 fillcolor="#0C1D17" color="#C3D6CC"];',
        '  "__end__" [label="END" shape=doublecircle fixedsize=true width=0.85 fillcolor="#0C1D17" color="#C3D6CC"];',
    ]
    for key, label in LABELS.items():
        fill, border, _, _ = KIND_STYLE[NODE_KIND.get(key, "rule")]
        penwidth = 4 if key in visited_set else 2
        if key == active:
            lines.append(f'  "{key}" [label="{label}" fillcolor="#F2F8F5" fontcolor="#06110D" color="#FFB84D" penwidth=5];')
        else:
            lines.append(f'  "{key}" [label="{label}" fillcolor="{fill}" color="{border}" penwidth={penwidth}];')
    for src, dst, label, conditional in EDGES:
        attrs = []
        if label:
            attrs.append(f'label="  {label}  "')
        if conditional:
            attrs.append('style=dashed color="#FFB84D" fontcolor="#FFB84D"')
        attr_text = f" [{' '.join(attrs)}]" if attrs else ""
        lines.append(f'  "{src}" -> "{dst}"{attr_text};')
    lines.append("}")
    return "\n".join(lines)


def show_diagram(active: str | None = None, visited: Iterable[str] = ()) -> None:
    """Diagram aur uski legend page par dikhata hai.
    active / visited: build_dot jaise. Live run ke dauran inhein update karke dobara call kar sakti ho.
    """
    st.graphviz_chart(build_dot(active, visited), width="stretch")
    legend = "".join(chip_html(name, tone) for _, _, name, tone in KIND_STYLE.values())
    legend += chip_html("Dashed amber line = conditional edge", "amber")
    show(legend)

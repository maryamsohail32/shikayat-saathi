"""Shared typed state for the Shikayat Saathi LangGraph workflow."""
from __future__ import annotations

import operator
from typing import Annotated, Any, Dict, List, Literal, Optional, TypedDict


class ComplaintState(TypedDict, total=False):
    # Input
    case_id: str
    raw_text: str
    language: Literal["roman_urdu", "english", "mixed"]
    tone: Literal["polite", "firm"]

    # Safety Router
    in_scope: bool
    refer_out_reason: Optional[str]

    # Intake / Triage
    facts: Dict[str, Any]
    fact_sources: Dict[str, str]
    completeness: Dict[str, Any]
    category: Optional[Literal["electricity", "telecom", "banking"]]
    severity: Optional[Literal["low", "medium", "high"]]
    severity_reason: Optional[str]
    confidence: float

    # Completeness / Clarifier loop (human-in-the-loop)
    missing_fields: List[str]
    clarification_rounds: int
    pending_question: Optional[str]
    clarification_answers: List[str]

    # Authority Router
    prior_attempt: bool
    escalation_level: int  # 1 = company, 2 = regulator / ombudsman forum
    authority: Optional[Dict[str, Any]]
    authority_reason: Optional[str]
    escalation_ladder: List[Dict[str, Any]]

    # Drafter / Critic loop
    draft: Optional[str]
    draft_urdu: Optional[str]
    summary_roman_urdu: Optional[str]
    draft_method: str  # "template" or "groq-llm-polished"
    critic_passed: bool
    critic_issues: List[str]
    revision_count: int
    needs_review: bool

    # Action Planner
    action_plan: List[Dict[str, str]]
    evidence_checklist: List[str]
    followup_dates: List[Dict[str, str]]

    # Trace: reducer appends instead of overwriting, so every node can log.
    trace: Annotated[List[Dict[str, Any]], operator.add]


def initial_state(raw_text: str, tone: str = "polite", case_id: str = "") -> ComplaintState:
    return ComplaintState(
        case_id=case_id,
        raw_text=raw_text.strip(),
        language="mixed",
        tone="firm" if tone == "firm" else "polite",
        in_scope=True,
        refer_out_reason=None,
        facts={},
        fact_sources={},
        completeness={},
        category=None,
        severity=None,
        severity_reason=None,
        confidence=0.0,
        missing_fields=[],
        clarification_rounds=0,
        pending_question=None,
        clarification_answers=[],
        prior_attempt=False,
        escalation_level=1,
        authority=None,
        authority_reason=None,
        escalation_ladder=[],
        draft=None,
        draft_urdu=None,
        summary_roman_urdu=None,
        draft_method="template",
        critic_passed=False,
        critic_issues=[],
        revision_count=0,
        needs_review=False,
        action_plan=[],
        evidence_checklist=[],
        followup_dates=[],
        trace=[],
    )

"""Pydantic request/response models for the Shikayat Saathi API."""
from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """One chat turn. Send thread_id back to continue a conversation."""

    message: str = Field(..., min_length=3, max_length=4000,
                         description="Complaint text, or the answer to a "
                                     "clarification question.")
    tone: Literal["polite", "firm"] = "polite"
    thread_id: Optional[str] = Field(
        None, description="Conversation thread. Omit for a new thread; "
                          "the response returns one to reuse.")


class TraceEntry(BaseModel):
    node: str
    node_id: str = ""
    sub_agent: str = ""
    tool: str = ""
    decision: str = ""
    latency_ms: Optional[float] = None


class ChatResponse(BaseModel):
    thread_id: str
    status: Literal["completed", "needs_clarification",
                    "referred_out", "error"]
    pending_question: Optional[str] = None
    supervisor_route: List[str] = []
    supervisor_decisions: List[Dict[str, Any]] = []
    active_sub_agent: Optional[str] = None
    sub_agents_visited: List[str] = []
    category: Optional[str] = None
    severity: Optional[str] = None
    confidence: Optional[float] = None
    escalation_level: Optional[int] = None
    authority: Optional[Dict[str, Any]] = None
    authority_reason: Optional[str] = None
    escalation_ladder: List[Dict[str, Any]] = []
    facts: Dict[str, Any] = {}
    missing_fields: List[str] = []
    summary_roman_urdu: Optional[str] = None
    draft: Optional[str] = None
    draft_urdu: Optional[str] = None
    draft_method: Optional[str] = None
    llm_mode: Optional[str] = None
    critic_passed: Optional[bool] = None
    critic_issues: List[str] = []
    needs_review: bool = False
    action_plan: List[Dict[str, Any]] = []
    evidence_checklist: List[str] = []
    followup_dates: List[Dict[str, Any]] = []
    refer_out_reason: Optional[str] = None
    trace: List[TraceEntry] = []
    disclaimer: str = ""


class SubAgentInfo(BaseModel):
    id: str
    name: str
    role: str
    nodes: List[str]
    tools: List[str]


class AgentsResponse(BaseModel):
    supervisor: str
    sub_agents: List[SubAgentInfo]
    checkpointer: str
    memory: str


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str

"""Deterministic rules for Shikayat Saathi.

Adapted from Maryam's upgrade pack to the actual v3/v4 implementation:
five categories (electricity, gas, telecom, banking, ecommerce) and
three escalation levels (1 = informal/helpline/company support,
2 = formal written company complaint, 3 = regulator/consumer body).
This module depends on neither LangGraph nor Streamlit, so every rule is
unit-testable in isolation. Nodes and graph routing import from here;
there is one source of truth for loop limits and required fields.
"""
from __future__ import annotations

import re
from typing import Any, Dict, Iterable, List, Literal, Mapping, Tuple

MAX_CLARIFICATION_ROUNDS = 2
MAX_REVISIONS = 2

CATEGORIES = ("electricity", "gas", "telecom", "banking", "ecommerce")
MAX_ESCALATION_LEVEL = 3

# Fields the Clarifier asks about when missing. Same for all three
# categories in the current implementation.
_COMMON_REQUIRED = ["company", "when_started", "prior_attempt_known"]
REQUIRED_FIELDS: Dict[str, List[str]] = {cat: list(_COMMON_REQUIRED)
                                         for cat in CATEGORIES}

# Fields counted by the UI completeness meter (deterministic field count,
# explicitly not AI confidence).
TRACKED_FIELDS = ["issue_summary", "company", "when_started",
                  "prior_attempt_known", "amount_pkr", "reference_number"]


def _present(facts: Mapping[str, Any], field: str) -> bool:
    # False is an answered value (e.g. prior_attempt_known=False after an
    # explicit "pehli baar hai"), so only None/empty count as missing.
    return facts.get(field) not in (None, "")


def missing_fields(category: str | None,
                   facts: Mapping[str, Any]) -> List[str]:
    """Required fields for `category` that are absent from `facts`."""
    required = REQUIRED_FIELDS.get(category or "", REQUIRED_FIELDS["electricity"])
    return [name for name in required if not _present(facts, name)]


def completeness_for(facts: Mapping[str, Any]) -> Dict[str, Any]:
    """Deterministic field-count meter. This is not AI confidence."""
    present = [f for f in TRACKED_FIELDS if _present(facts, f)]
    missing = [f for f in TRACKED_FIELDS if f not in present]
    return {"present": present, "missing": missing,
            "present_count": len(present), "total_count": len(TRACKED_FIELDS),
            "ratio": round(len(present) / len(TRACKED_FIELDS), 3)}


def completeness_score(facts: Mapping[str, Any]) -> Tuple[int, int]:
    """(filled tracked fields, total tracked fields) for the UI meter."""
    meter = completeness_for(facts)
    return meter["present_count"], meter["total_count"]


def decide_level(prior_kind: str | None, unresolved: bool,
                 explicit_level: int = 1) -> int:
    """Escalation level 1, 2 or 3.

    1 = no prior attempt (informal/helpline/company support first);
    2 = prior informal attempt (call/helpline/message/branch) unresolved,
        so now a formal written company complaint;
    3 = prior formal written complaint unresolved, so now the
        regulator/consumer body. An explicit escalation (My Cases) can
    raise the level, capped at 3.
    """
    if prior_kind == "formal" and unresolved:
        level = 3
    elif prior_kind == "informal" and unresolved:
        level = 2
    else:
        level = 1
    return max(1, min(MAX_ESCALATION_LEVEL, max(level, int(explicit_level or 1))))


# ------------------------------------------------- conditional-edge routing
def route_after_safety(state: Mapping[str, Any]) -> Literal["intake", "refer_out"]:
    return "intake" if state.get("in_scope") else "refer_out"


def route_after_completeness(
        state: Mapping[str, Any]) -> Literal["authority_router", "clarifier"]:
    if not state.get("missing_fields") or \
            state.get("clarification_rounds", 0) >= MAX_CLARIFICATION_ROUNDS:
        return "authority_router"
    return "clarifier"


def route_after_critic(
        state: Mapping[str, Any]) -> Literal["action_planner", "drafter"]:
    if state.get("critic_passed") or \
            state.get("revision_count", 0) >= MAX_REVISIONS:
        return "action_planner"
    return "drafter"


# ------------------------------------------------------- critic rule checks
_PLACEHOLDER_RE = re.compile(r"\[\[[A-Z_]+\d*\]\]")
_NUMBER_RE = re.compile(r"\d[\d,]*")

THREAT_PATTERNS = [
    r"maar\s+d(?:un|ungi|unga)", r"jaan\s+se", r"\bbomb\b", r"aag\s+laga",
    r"dekh\s+l(?:un|ungi|unga)", r"badla\s+l(?:un|ungi|unga)",
    r"khair\s+nahi", r"\bkill\b", r"\bburn\b", r"\bdestroy you\b",
    "جلا", r"مار\s*دو",
]
_THREAT_RE = re.compile("|".join(THREAT_PATTERNS), re.IGNORECASE)


def has_threat_language(text: str) -> bool:
    """True if threat language is present (EN/Roman Urdu/Urdu heuristic)."""
    return bool(_THREAT_RE.search(text or ""))


def strip_threat_language(text: str) -> str:
    """Remove threat phrases (used by the Drafter revision pass)."""
    return _THREAT_RE.sub("", text or "")


def _numbers(text: str) -> set:
    return {m.group(0).replace(",", "").strip(",")
            for m in _NUMBER_RE.finditer(text or "")}


def ungrounded_numbers(letter: str, facts: Mapping[str, Any],
                       allowed_extra: Iterable[str] = ()) -> List[str]:
    """Numbers in the letter that appear in no fact and were not supplied
    by the system: the invented-amount/date check. PII placeholders such
    as [[CNIC_1]] are ignored."""
    cleaned = _PLACEHOLDER_RE.sub(" ", letter or "")
    allowed: set = set()
    for value in facts.values():
        allowed |= _numbers(str(value))
    for extra in allowed_extra:
        allowed |= _numbers(str(extra))
    return sorted(_numbers(cleaned) - allowed)


def critic_issues(letter: str, facts: Mapping[str, Any],
                  allowed_extra: Iterable[str] = ()) -> List[str]:
    """Deterministic critic checks. Empty list means the draft passes."""
    letter = letter or ""
    low = letter.lower()
    issues: List[str] = []
    if "subject:" not in low:
        issues.append("Subject line missing hai")
    company = str(facts.get("company") or "").strip()
    if company and company.lower() not in low:
        issues.append("Company ka naam letter mein nahi hai")
    amount = str(facts.get("amount_pkr") or "")
    if amount and amount not in letter.replace(",", ""):
        issues.append("Amount letter mein missing ya badla hua hai")
    bad = ungrounded_numbers(letter, facts, allowed_extra)
    if bad:
        issues.append("Letter mein aisi rakam/number hai jo facts mein nahi: "
                      + ", ".join(bad))
    if has_threat_language(letter):
        issues.append("Dhamki wali language hai, hatani hai")
    if not re.search(r"\b(request|kindly|please|requested|resolve|refund|"
                     r"correct|درخواست)\b", letter, re.IGNORECASE):
        issues.append("Clear request (kya chahiye) missing hai")
    return issues

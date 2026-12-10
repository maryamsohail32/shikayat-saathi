"""Markdown report builder for download."""
from __future__ import annotations

from typing import Any, Dict

DISCLAIMER = ("Disclaimer: Shikayat Saathi is a drafting and routing assistant. "
              "It is not legal advice and it does not submit complaints for you. "
              "Always confirm channels and details on the official website before sending.")


def build_report(state: Dict[str, Any]) -> str:
    facts = state.get("facts", {})
    authority = state.get("authority") or {}
    lines = [
        "# Shikayat Saathi: Complaint Pack",
        "",
        f"- Category: {state.get('category')}",
        f"- Company: {facts.get('company', 'not provided')}",
        f"- Severity: {state.get('severity')}",
        f"- Escalation level: {state.get('escalation_level')}",
        f"- Send to: {authority.get('name', '')}",
        f"- Official source: {authority.get('source_url', '')} "
        f"(checked {authority.get('verified_on', '')})",
        "",
        "## Summary (Roman Urdu)",
        state.get("summary_roman_urdu") or "",
        "",
        "## Complaint Letter",
        "```text",
        state.get("draft") or "",
        "```",
        "",
        "## Evidence Checklist",
    ]
    lines += [f"- [ ] {item}" for item in state.get("evidence_checklist", [])]
    lines += ["", "## Action Plan"]
    for step in state.get("action_plan", []):
        lines.append(f"{step['step']}. {step['action']}")
        if step.get("source_url"):
            lines.append(f"   Official link: {step['source_url']}")
    lines += ["", "## Agent Trace"]
    for entry in state.get("trace", []):
        lines.append(f"- {entry.get('node')}: {entry.get('decision')} "
                     f"({entry.get('latency_ms')} ms)")
    lines += ["", "---", DISCLAIMER, ""]
    return "\n".join(lines)

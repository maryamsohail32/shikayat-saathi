"""Presentation/export helpers for Shikayat Saathi.

These helpers are deterministic and testable. They do not invent metrics:
completeness is a field count, follow-up dates are personal reminders, and
WhatsApp/ICS/print exports only package the already-generated case.
"""
from __future__ import annotations

import html
from copy import deepcopy
from datetime import date, datetime, time, timedelta
from typing import Any, Dict, Iterable, List
from urllib.parse import quote

from core import nodes
from core.report import DISCLAIMER

FIELD_LABELS = {
    "issue_summary": "Issue summary",
    "company": "Company / operator / bank",
    "when_started": "Kab se / date",
    "prior_attempt_known": "Pehli complaint ki maloomat",
    "amount_pkr": "Amount (Rs)",
    "reference_number": "Reference number",
    "units": "Units",
    "account_ref_masked": "Account/consumer reference (masked)",
}


def completeness_for(facts: Dict[str, Any]) -> Dict[str, Any]:
    return nodes.completeness_for(facts)


def fact_rows(state: Dict[str, Any]) -> List[Dict[str, str]]:
    facts = state.get("facts", {})
    sources = state.get("fact_sources", {})
    rows = []
    for key, value in facts.items():
        if key in {"prior_attempt"}:
            continue
        rows.append({
            "field": key,
            "label": FIELD_LABELS.get(key, key.replace("_", " ").title()),
            "value": str(value),
            "source": sources.get(key, "System ne text se nikala"),
        })
    return rows


def whatsapp_share_url(text: str) -> str:
    return "https://wa.me/?text=" + quote(text or "")


def followup_schedule(start: date) -> List[Dict[str, str]]:
    return [
        {"label": "Pehla follow-up", "date": (start + timedelta(days=7)).isoformat(),
         "note": "Complaint number se status check karein."},
        {"label": "Doosra follow-up", "date": (start + timedelta(days=15)).isoformat(),
         "note": "Jawab na aye to escalation par ghaur karein."},
    ]


def _ics_escape(text: str) -> str:
    return (text.replace("\\", "\\\\").replace(";", "\\;")
            .replace(",", "\\,").replace("\n", "\\n"))


def build_ics(state: Dict[str, Any], start: date | None = None) -> str:
    start = start or date.today()
    authority = (state.get("authority") or {}).get("name", "mutaliqa idara")
    company = state.get("facts", {}).get("company", "company")
    stamp = datetime.now().strftime("%Y%m%dT%H%M%S")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Shikayat Saathi//Follow-up//EN"]
    for index, item in enumerate(followup_schedule(start), 1):
        day = date.fromisoformat(item["date"])
        begin = datetime.combine(day, time(10, 0)).strftime("%Y%m%dT%H%M%S")
        end = datetime.combine(day, time(10, 30)).strftime("%Y%m%dT%H%M%S")
        summary = f"Shikayat Saathi follow-up: {company}"
        description = (f"{item['label']}: {item['note']} Authority: {authority}. "
                       "Complaint number se status check karein.")
        lines += [
            "BEGIN:VEVENT",
            f"UID:shikayat-saathi-{start.isoformat()}-{index}@local",
            f"DTSTAMP:{stamp}",
            f"DTSTART:{begin}",
            f"DTEND:{end}",
            f"SUMMARY:{_ics_escape(summary)}",
            f"DESCRIPTION:{_ics_escape(description)}",
            "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


def build_printable_html(state: Dict[str, Any]) -> str:
    facts = state.get("facts", {})
    authority = state.get("authority") or {}
    meter = state.get("completeness") or completeness_for(facts)
    checklist = "".join(
        f"<li>☐ {html.escape(item)}</li>" for item in state.get("evidence_checklist", []))
    plan = "".join(
        f"<li>{html.escape(str(step.get('action', '')))}</li>"
        for step in state.get("action_plan", []))
    trace = "".join(
        f"<tr><td>{html.escape(str(e.get('node', '')))}</td>"
        f"<td>{html.escape(str(e.get('decision', '')))}</td>"
        f"<td>{html.escape(str(e.get('latency_ms', '')))} ms</td></tr>"
        for e in state.get("trace", []))
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>Shikayat Saathi Case Report</title>
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Nastaliq+Urdu:wght@400;600;700&display=swap');
body{{font-family:Arial,sans-serif;color:#14213D;background:#F4EFE6;max-width:900px;margin:32px auto;padding:0 24px;line-height:1.55;font-size:19px}}
h1{{color:#1B2A5C}} .card{{background:#FFFFFF;border:2px solid #CFC4B0;border-radius:14px;padding:20px;margin:16px 0}}
.letter{{white-space:pre-wrap;background:#FFFDF8;color:#1A1A1A;border:2px solid #CFC4B0;padding:24px;font-family:Georgia,serif}}
.urdu{{direction:rtl;text-align:right;white-space:pre-wrap;font-family:'Noto Nastaliq Urdu',serif;font-size:28px;line-height:2.35;padding-top:36px;padding-bottom:36px}}
table{{border-collapse:collapse;width:100%}}td,th{{border:2px solid #CFC4B0;padding:10px;text-align:left;background:#FFFFFF}}
@media print{{button{{display:none}}}}
</style></head><body>
<h1>Shikayat Saathi Case Report</h1>
<p><strong>Category:</strong> {html.escape(str(state.get('category') or ''))} |
<strong>Company:</strong> {html.escape(str(facts.get('company') or 'Not provided'))} |
<strong>Severity:</strong> {html.escape(str(state.get('severity') or ''))} |
<strong>Level:</strong> {html.escape(str(state.get('escalation_level') or ''))}</p>
<div class="card"><h2>Summary</h2><p>{html.escape(state.get('summary_roman_urdu') or '')}</p>
<p><strong>Completeness:</strong> {meter.get('present_count', 0)}/{meter.get('total_count', 0)} tracked fields present. Ye field-count hai, AI confidence nahi.</p>
<p><strong>Authority:</strong> {html.escape(authority.get('name', ''))}<br>
{html.escape(state.get('authority_reason') or '')}<br>
Official source: {html.escape(authority.get('source_url', ''))} (checked {html.escape(authority.get('verified_on', ''))})</p></div>
<h2>Complaint Letter (English)</h2><div class="letter">{html.escape(state.get('draft') or '')}</div>
<h2>Complaint Letter (Urdu)</h2><div class="letter urdu">{html.escape(state.get('draft_urdu') or '')}</div>
<h2>Evidence Checklist</h2><ul>{checklist}</ul>
<h2>Action Plan</h2><ol>{plan}</ol>
<h2>Agent Trace</h2><table><tr><th>Agent</th><th>Decision</th><th>Time</th></tr>{trace}</table>
<p><em>{html.escape(DISCLAIMER)}</em></p>
</body></html>"""


def regenerate_case(state: Dict[str, Any], edited_facts: Dict[str, Any],
                    tone: str | None = None) -> Dict[str, Any]:
    """Regenerate letter/plan from user-edited facts.

    This intentionally reruns Authority Router, Drafter, Critic and Action
    Planner only. It does not rerun the whole graph or pretend the user edit
    came from the original complaint text.
    """
    updated = deepcopy(state)
    facts = dict(updated.get("facts", {}))
    sources = dict(updated.get("fact_sources", {}))
    for key, value in edited_facts.items():
        if value in (None, ""):
            facts.pop(key, None)
            sources.pop(key, None)
        else:
            facts[key] = value
            sources[key] = "User ne edit kiya"
    if "prior_attempt" in edited_facts:
        facts["prior_attempt_known"] = True
        sources["prior_attempt_known"] = "User ne edit kiya"
    updated["facts"] = facts
    updated["fact_sources"] = sources
    updated["completeness"] = completeness_for(facts)
    if tone in {"polite", "firm"}:
        updated["tone"] = tone
    updated["missing_fields"] = [
        field for field in nodes.REQUIRED_FIELDS.get(updated.get("category") or "electricity", [])
        if not facts.get(field)
    ]
    updated["revision_count"] = 0
    updated["critic_issues"] = []

    trace: List[Dict[str, Any]] = [{
        "node": "User Edit", "decision": "Facts edit karke letter regenerate kiya",
        "input_summary": "Editable facts card", "output_summary": ", ".join(sorted(edited_facts.keys())),
        "edge": "user edit -> authority_router", "latency_ms": 0.0,
    }]
    for func in (nodes.authority_router, nodes.drafter, nodes.critic):
        result = func(updated)
        trace.extend(result.pop("trace", []))
        updated.update(result)
    # One critic revision pass, matching the graph loop limit style.
    while not updated.get("critic_passed") and updated.get("revision_count", 0) < nodes.MAX_REVISIONS:
        for func in (nodes.drafter, nodes.critic):
            result = func(updated)
            trace.extend(result.pop("trace", []))
            updated.update(result)
    result = nodes.action_planner(updated)
    trace.extend(result.pop("trace", []))
    updated.update(result)
    updated["trace"] = list(state.get("trace", [])) + trace
    return updated


def mermaid_diagram(graph: Any | None = None) -> str:
    if graph is not None:
        try:
            return graph.get_graph().draw_mermaid()
        except Exception:
            pass
    return """graph TD
    START([START]) --> safety_router[Safety Router]
    safety_router -. out of scope .-> refer_out[Refer Out]
    safety_router -. in scope .-> intake[Intake]
    intake --> triage[Triage]
    triage --> completeness_check[Completeness Checker]
    completeness_check -. missing info .-> clarifier[Clarifier]
    clarifier --> intake
    completeness_check -. complete .-> authority_router[Authority Router]
    authority_router --> drafter[Drafter]
    drafter --> critic[Critic]
    critic -. revision .-> drafter
    critic -. pass / limit .-> action_planner[Action Planner]
    refer_out --> END([END])
    action_planner --> END
"""

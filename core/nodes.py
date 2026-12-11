"""LangGraph nodes (agents) for Shikayat Saathi.

Every node is a small, explainable function: it reads the shared state,
does one job, returns only the fields it updates, and appends a trace entry.
Deterministic rules are the default so the whole workflow runs without any
API key; the optional Groq polish happens inside the Drafter only.
"""
from __future__ import annotations

import re
import time
from datetime import date, timedelta
from typing import Any, Dict, List

from langgraph.types import interrupt

from core.kb import authority_for, ladder_for
from core.llm import polish_letter_detailed
from core.state import ComplaintState

MAX_CLARIFICATION_ROUNDS = 2
MAX_REVISIONS = 2

CATEGORY_KEYWORDS: Dict[str, List[str]] = {
    "electricity": [
        "bijli", "electric", "k-electric", "kelectric", "lesco", "iesco",
        "mepco", "hesco", "pesco", "fESCO".lower(), "gepco", "sepco",
        "qesco", "meter", "units", "load shedding", "loadshedding",
        "transformer", "voltage", "disco", "power outage", "bijli ka bill",
        "الیکٹرک", "بجلی",
    ],
    "telecom": [
        "internet", "wifi", "broadband", "sim", "jazz", "zong", "ufone",
        "telenor", "ptcl", "nayatel", "stormfiber", "transworld",
        "mobile balance", "package", "signal", "network", "data khatam",
        "recharge", "fiber", "dsl", "انٹرنیٹ",
    ],
    "banking": [
        "bank", "account", "atm", "transaction", "debit", "credit card",
        "hbl", "ubl", "mcb", "meezan", "allied", "faysal", "askari",
        "bank alfalah", "habib", "easypaisa", "jazzcash", "raast",
        "ibft", "cheque", "loan", "markup", "deduction", "kat gaye", "بینک", "ٹرانزیکشن",
        "paisay kat", "amount deducted",
    ],
}

COMPANY_HINTS: Dict[str, List[str]] = {
    "electricity": ["K-Electric", "LESCO", "IESCO", "MEPCO", "HESCO",
                    "PESCO", "FESCO", "GEPCO", "SEPCO", "QESCO"],
    "telecom": ["Jazz", "Zong", "Ufone", "Telenor", "PTCL", "Nayatel",
                "StormFiber", "Transworld"],
    "banking": ["HBL", "UBL", "MCB", "Meezan Bank", "Allied Bank",
                "Faysal Bank", "Askari Bank", "Bank Alfalah", "Easypaisa",
                "JazzCash"],
}

OUT_OF_SCOPE = {
    "criminal / police matter": ["chori", "theft", "robbery", "dakaiti",
                                 "murder", "qatal", "fir darj"],
    "harassment / personal safety": ["harass", "blackmail", "dhamki de raha"],
    "property dispute": ["zameen", "plot ka qabza", "property dispute",
                         "kirayedar nahi nikal"],
    "court case": ["court case", "adalat mein case", "wakeel karna hai"],
    "gas complaint (not in this version)": ["sui gas", "gas ka bill",
                                            "ssgc", "sngpl", "gas cylinder",
                                            "gas ka meter", "chulhay", "chulha"],
    "online shopping / courier (not in this version)": [
        "daraz", "courier", "parcel", "seller ne", "online kapray",
        "refund nahi aya"],
    "medical complaint": ["hospital", "doctor ke khilaf", "injection laga"],
    "politics / general question": ["pti", "pmln", "kon behtar hai"],
    "not a complaint (sales / new connection)": ["naya number lena", "kaise milega"],
    "criminal / police matter (FIR)": ["fir karni", "fir kaise", "hack kar ke"],
}

THREAT_WORDS = ["maar dunga", "maar dungi", "jaan se", "bomb", "aag laga",
                "dekh lunga", "dekh lungi", "badla lunga"]

REQUIRED_FIELDS: Dict[str, List[str]] = {
    "electricity": ["company", "when_started", "prior_attempt_known"],
    "telecom": ["company", "when_started", "prior_attempt_known"],
    "banking": ["company", "when_started", "prior_attempt_known"],
}

FIELD_QUESTIONS = {
    "company": "Company/operator/bank ka naam kya hai?",
    "when_started": "Ye masla kab se hai ya kis date ko hua?",
    "prior_attempt_known": "Kya aap pehle company ko complaint kar chuke hain? Agar haan, to complaint number aur jawab kya mila?",
}


def _trace(node: str, decision: str, started: float,
           input_summary: str = "", output_summary: str = "",
           edge: str = "") -> Dict[str, Any]:
    return {"node": node, "decision": decision,
            "input_summary": input_summary,
            "output_summary": output_summary or decision,
            "edge": edge,
            "latency_ms": round((time.time() - started) * 1000, 1)}


TRACKED_FIELDS = ["issue_summary", "company", "when_started",
                  "prior_attempt_known", "amount_pkr", "reference_number"]


def completeness_for(facts: Dict[str, Any]) -> Dict[str, Any]:
    """Deterministic field-count meter. This is not AI confidence."""
    present = [f for f in TRACKED_FIELDS if facts.get(f) not in (None, "", False)]
    # prior_attempt_known=False is still an answered field when explicitly known.
    if facts.get("prior_attempt_known") is False and "prior_attempt_known" not in present:
        present.append("prior_attempt_known")
    missing = [f for f in TRACKED_FIELDS if f not in present]
    return {"present": present, "missing": missing,
            "present_count": len(present), "total_count": len(TRACKED_FIELDS),
            "ratio": round(len(present) / len(TRACKED_FIELDS), 3)}


def _contains(text: str, phrases: List[str]) -> bool:
    return any(p in text for p in phrases)


# ---------------------------------------------------------------- Safety
def safety_router(state: ComplaintState) -> Dict[str, Any]:
    started = time.time()
    text = state["raw_text"].lower()
    if _contains(text, THREAT_WORDS):
        return {"in_scope": False,
                "refer_out_reason": "Message mein dhamki wali language hai. "
                "Agar koi khatra hai to foran local police/emergency se rabta karein.",
                "trace": [_trace("Safety Router", "out of scope: threat language", started, "User complaint text", "Refer out for safety", "safety_router -> refer_out")]}
    for reason, phrases in OUT_OF_SCOPE.items():
        if _contains(text, phrases):
            return {"in_scope": False,
                    "refer_out_reason": f"Ye {reason} lagta hai, jo is assistant ke scope "
                    "(bijli, telecom/internet, banking) se bahar hai. Mutaliqa idaray, "
                    "police, ya wakeel se rabta karein.",
                    "trace": [_trace("Safety Router", f"out of scope: {reason}", started, "User complaint text", "Refer out", "safety_router -> refer_out")]}
    has_signal = any(kw in text for kws in CATEGORY_KEYWORDS.values() for kw in kws)
    if not has_signal:
        return {"in_scope": False,
                "refer_out_reason": "Shikayat mein bijli, telecom/internet ya banking "
                "ka wazeh signal nahi mila. Thodi tafseel likhein: kis company se, "
                "kya masla hai, kab se hai.",
                "trace": [_trace("Safety Router", "out of scope: no category signal", started, "User complaint text", "Refer out / ask for detail", "safety_router -> refer_out")]}
    return {"in_scope": True, "refer_out_reason": None,
            "trace": [_trace("Safety Router", "in scope, aage barho", started, "User complaint text", "In scope", "safety_router -> intake")]}


def refer_out(state: ComplaintState) -> Dict[str, Any]:
    started = time.time()
    return {"trace": [_trace("Refer Out", state.get("refer_out_reason") or "referred out", started)]}


# ---------------------------------------------------------------- Intake
def _extract_facts(text: str, extra: str = "") -> Dict[str, Any]:
    full = f"{text} {extra}".strip()
    low = full.lower()
    facts: Dict[str, Any] = {"issue_summary": text.strip()}

    amounts = re.findall(r"(?:rs\.?|pkr|rupees?)\s*([\d,]+)|([\d,]+)\s*(?:rs|rupees|rupay)", low)
    flat = [a or b for a, b in amounts if (a or b)]
    if flat:
        facts["amount_pkr"] = flat[0].replace(",", "")

    units = re.search(r"(\d+)\s*units?", low)
    if units:
        facts["units"] = units.group(1)

    when = re.search(
        r"(\d+\s*(?:din|days?|hafte|weeks?|mahine|months?)\s*(?:se|pehle)?|"
        r"(?:january|february|march|april|may|june|july|august|september|"
        r"october|november|december)\s*\d{0,4}|\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|"
        r"kal|aaj|parson|last week|last month|pichle mahine)",
        low)
    if when:
        facts["when_started"] = when.group(1).strip()

    ref = re.search(r"(?:complaint|reference|ref|ticket)\s*(?:number|no\.?|#)?\s*[:#]?\s*([A-Za-z0-9-]{4,})", low)
    if ref:
        facts["reference_number"] = ref.group(1)

    acct = re.search(r"(?:account|consumer|meter)\s*(?:number|no\.?)?\s*[:#]?\s*(\d[\d\s-]{6,}\d)", low)
    if acct:
        digits = re.sub(r"\D", "", acct.group(1))
        facts["account_ref_masked"] = ("*" * max(0, len(digits) - 4)) + digits[-4:]

    prior_yes = _contains(low, ["complaint ki thi", "complaint kar chuka",
                                 "complaint kar chuki", "helpline par call",
                                 "call ki thi", "call ki", "customer care",
                                 "customer service", "written complaint",
                                 "complaint number", "bataya", "bata chuka",
                                 "msg kia", "likh kar de", "jawab nahi",
                                 "reply nahi", "reply nai", "no reply",
                                 "no response", "already complained",
                                 "pehle bhi complaint", "تحریری شکایت"])
    prior_no = _contains(low, ["pehli baar", "pehli dafa", "abhi tak complaint nahi",
                                "complaint nahi ki", "first time"])
    if prior_yes:
        facts["prior_attempt_known"] = True
        facts["prior_attempt"] = True
    elif prior_no:
        facts["prior_attempt_known"] = True
        facts["prior_attempt"] = False
    return facts


def intake(state: ComplaintState) -> Dict[str, Any]:
    started = time.time()
    answers = " ".join(state.get("clarification_answers", []))
    facts = _extract_facts(state["raw_text"], answers)
    # Keep a company found in an earlier round.
    old = state.get("facts", {})
    for key in ("company",):
        if old.get(key) and not facts.get(key):
            facts[key] = old[key]
    roman = _contains(state["raw_text"].lower(),
                      [" hai", " nahi", " mera", " mujhe", " kar", " se "])
    sources = dict(state.get("fact_sources", {}))
    for key in facts:
        if key == "issue_summary":
            sources[key] = "User ne bataya"
        elif answers and str(facts[key]).lower() in answers.lower():
            sources[key] = "Clarification se aya"
        elif sources.get(key) != "User ne edit kiya":
            sources[key] = "System ne text se nikala"
    return {"facts": facts, "fact_sources": sources,
            "completeness": completeness_for(facts),
            "language": "roman_urdu" if roman else "english",
            "trace": [_trace("Intake", f"facts nikale: {sorted(facts.keys())}", started,
                             "Complaint text + clarification answers",
                             ", ".join(sorted(facts.keys())), "intake -> triage")]}


# ---------------------------------------------------------------- Triage
def triage(state: ComplaintState) -> Dict[str, Any]:
    started = time.time()
    text = (state["raw_text"] + " " + " ".join(state.get("clarification_answers", []))).lower()
    scores = {cat: sum(1 for kw in kws if kw in text)
              for cat, kws in CATEGORY_KEYWORDS.items()}
    category = max(scores, key=lambda c: scores[c])
    if scores[category] == 0:
        category = state.get("category") or "electricity"
    total = sum(scores.values()) or 1
    confidence = round(scores[category] / total, 2)

    facts = dict(state.get("facts", {}))
    if not facts.get("company"):
        for name in COMPANY_HINTS[category]:
            if name.lower() in text:
                facts["company"] = name
                break

    amount = int(facts.get("amount_pkr", 0) or 0)
    high = _contains(text, ["bijli kat", "connection kat", "disconnected",
                            "fraud", "account block", "paisay gayab"]) or amount >= 50000
    medium = amount >= 5000 or _contains(text, ["2 mahine", "3 mahine", "bar bar", "repeated"])
    severity = "high" if high else ("medium" if medium else "low")
    if high:
        severity_reason = "High: disconnection/fraud/account-block jaisi urgent nishani ya Rs 50,000 ya zyada amount mila."
    elif medium:
        severity_reason = "Medium: Rs 5,000 ya zyada amount, ya masla repeated/lamba arsa se hai."
    else:
        severity_reason = "Low: urgent nishani ya bari rakam nahi mili; phir bhi letter aur follow-up zaroori hai."
    sources = dict(state.get("fact_sources", {}))
    if facts.get("company") and not sources.get("company"):
        sources["company"] = "System ne text se nikala"
    return {"category": category, "confidence": confidence, "severity": severity,
            "severity_reason": severity_reason, "facts": facts,
            "fact_sources": sources, "completeness": completeness_for(facts),
            "trace": [_trace("Triage", f"category={category} severity={severity} confidence={confidence}", started,
                             "Extracted facts", f"{category}, {facts.get('company') or 'company missing'}, {severity}",
                             "triage -> completeness_check")]}


# ------------------------------------------------------- Completeness
def completeness_check(state: ComplaintState) -> Dict[str, Any]:
    started = time.time()
    facts = state.get("facts", {})
    required = REQUIRED_FIELDS.get(state.get("category") or "electricity", [])
    missing = [f for f in required if not facts.get(f)]
    meter = completeness_for(facts)
    edge = ("completeness_check -> clarifier (conditional edge)" if missing
            else "completeness_check -> authority_router (conditional edge)")
    return {"missing_fields": missing, "completeness": meter,
            "trace": [_trace("Completeness Checker",
                             f"missing={missing}" if missing else "info complete", started,
                             f"Required fields: {required}",
                             f"{meter['present_count']}/{meter['total_count']} tracked fields present", edge)]}


def clarifier(state: ComplaintState) -> Dict[str, Any]:
    """Human-in-the-loop: pause the graph and ask the user."""
    started = time.time()
    missing = state.get("missing_fields", [])
    question = " ".join(FIELD_QUESTIONS[f] for f in missing if f in FIELD_QUESTIONS)
    answer = interrupt({"question": question, "missing_fields": missing})
    rounds = state.get("clarification_rounds", 0) + 1
    answers = list(state.get("clarification_answers", [])) + [str(answer)]
    return {"clarification_rounds": rounds,
            "clarification_answers": answers,
            "pending_question": question,
            "trace": [_trace("Clarifier", f"user se poocha (round {rounds}): {missing}", started, question, "User answer received; graph resumed", "clarifier -> intake (human-in-the-loop loop)")]}


# ------------------------------------------------------- Authority Router
def authority_router(state: ComplaintState) -> Dict[str, Any]:
    started = time.time()
    category = state.get("category") or "electricity"
    facts = state.get("facts", {})
    prior = bool(facts.get("prior_attempt"))
    text = state["raw_text"].lower()
    unresolved = _contains(text, ["jawab nahi", "reply nahi", "reply nai",
                                  "no reply", "no response", "kuch nahi hua",
                                  "nahi aya", "nahi aaya", "nai ayaa",
                                  "hal nahi", "resolve nahi", "unsatisfied",
                                  "mutmain nahi", "جواب نہیں", "nahi aata", "kat rahe"])
    level = 2 if (prior and unresolved) else 1
    # An explicit escalation from My Cases raises the level.
    level = max(level, int(state.get("escalation_level", 1)))
    ladder = ladder_for(category)
    authority = authority_for(category, level)
    if level >= 2:
        reason = ("Aap pehle company ko complaint kar chuke hain aur masla hal nahi hua, "
                  "is liye ab regulator/ombudsman level select hua.")
    elif prior:
        reason = ("Pehli complaint ka zikr hai, lekin unresolved honay ki wazeh nishani nahi mili, "
                  "is liye pehle company level par formal letter bhejna hai.")
    else:
        reason = ("Ye pehli formal complaint hai, is liye pehle company ko mauqa dena hai; "
                  "jawab na aye to agla level regulator/ombudsman hoga.")
    return {"prior_attempt": prior, "escalation_level": level,
            "authority": authority, "authority_reason": reason,
            "escalation_ladder": ladder,
            "trace": [_trace("Authority Router",
                             f"level {level}: {authority['name'] if authority else 'n/a'}", started,
                             f"Category={category}, prior_attempt={prior}, unresolved={unresolved}",
                             reason, "authority_router -> drafter")]}


# ---------------------------------------------------------------- Drafter
def _letter(state: ComplaintState) -> str:
    facts = state.get("facts", {})
    category = state.get("category") or "electricity"
    company = facts.get("company") or "the concerned company"
    authority = state.get("authority") or {}
    level = state.get("escalation_level", 1)
    firm = state.get("tone") == "firm"
    issues = state.get("critic_issues", [])

    lines = ["Subject: Formal complaint regarding "
             f"{category} service issue", ""]
    if level >= 2:
        lines.append(f"To: {authority.get('name', 'the regulator')}")
        lines.append(f"Complaint against: {company}")
    else:
        lines.append(f"To: Customer Complaints Department, {company}")
    lines.append("")
    lines.append("Respected Sir/Madam,")
    lines.append("")
    lines.append(f"I am writing to formally complain about the following issue: "
                 f"{facts.get('issue_summary', '').strip()}")
    details = []
    if facts.get("when_started"):
        details.append(f"This issue started / occurred: {facts['when_started']}.")
    if facts.get("amount_pkr"):
        details.append(f"The amount involved is Rs {facts['amount_pkr']}.")
    if facts.get("units"):
        details.append(f"The meter reading mentioned is {facts['units']} units.")
    if facts.get("reference_number"):
        details.append(f"My previous complaint/reference number is {facts['reference_number']}.")
    if facts.get("account_ref_masked"):
        details.append(f"My account/consumer reference ends with {facts['account_ref_masked']}.")
    if level >= 2:
        details.append("I already complained to the company, but the issue remains unresolved, "
                       "which is why I am escalating this complaint.")
    if details:
        lines.append("")
        lines.extend(details)
    lines.append("")
    if firm:
        lines.append("I request that this matter be investigated on priority, the error be "
                     "corrected, and a written response be shared with me. Please also "
                     "confirm the complaint number for future reference.")
    else:
        lines.append("I respectfully request you to please look into this matter, correct "
                     "the issue, and share a written response. Please also confirm the "
                     "complaint number for future reference.")
    lines.append("")
    lines.append("Thank you for your time and attention.")
    lines.append("")
    lines.append("Yours faithfully,")
    lines.append("[Your full name]")
    lines.append("[Your phone number]")
    lines.append("[Your city]")
    letter = "\n".join(lines)
    # Revision pass: remove anything the Critic flagged.
    if issues:
        for word in THREAT_WORDS:
            letter = re.sub(re.escape(word), "", letter, flags=re.IGNORECASE)
    return letter


def _letter_urdu(state: ComplaintState) -> str:
    facts = state.get("facts", {})
    company = facts.get("company") or "متعلقہ ادارہ"
    authority = state.get("authority") or {}
    level = state.get("escalation_level", 1)
    category_urdu = {"electricity": "بجلی", "telecom": "ٹیلی کام / انٹرنیٹ",
                     "banking": "بینکنگ"}.get(state.get("category") or "", "سروس")
    lines = [f"موضوع: {category_urdu} سروس کے مسئلے کے بارے میں باضابطہ شکایت", ""]
    if level >= 2:
        lines.append(f"بخدمت: {authority.get('name', 'متعلقہ ریگولیٹر')}")
        lines.append(f"شکایت برخلاف: {company}")
    else:
        lines.append(f"بخدمت: کسٹمر شکایات विभाग، {company}".replace("विभाग", "شعبہ"))
    lines += ["", "محترم جناب / محترمہ،", "",
              f"میں درج ذیل مسئلے کے بارے میں باضابطہ شکایت درج کروانا چاہتا/چاہتی ہوں: {facts.get('issue_summary', '').strip()}"]
    details = []
    if facts.get("when_started"):
        details.append(f"یہ مسئلہ اس وقت سے ہے / اس تاریخ کو ہوا: {facts['when_started']}۔")
    if facts.get("amount_pkr"):
        details.append(f"متعلقہ رقم Rs {facts['amount_pkr']} ہے۔")
    if facts.get("units"):
        details.append(f"میٹر ریڈنگ {facts['units']} یونٹس بتائی گئی ہے۔")
    if facts.get("reference_number"):
        details.append(f"میری پچھلی شکایت / حوالہ نمبر {facts['reference_number']} ہے۔")
    if level >= 2:
        details.append("میں پہلے کمپنی کو شکایت کر چکا/چکی ہوں، لیکن مسئلہ حل نہیں ہوا، اس لیے یہ شکایت اگلے درجے پر بھیج رہا/رہی ہوں۔")
    if details:
        lines += [""] + details
    lines += ["", "براہ کرم اس معاملے کی جانچ کر کے مسئلہ درست کریں اور تحریری جواب فراہم کریں۔ مستقبل کے حوالے کے لیے شکایت نمبر بھی فراہم کریں۔", "", "شکریہ۔", "", "مخلص،", "[آپ کا مکمل نام]", "[آپ کا فون نمبر]", "[آپ کا شہر]"]
    return "\n".join(lines)


def drafter(state: ComplaintState) -> Dict[str, Any]:
    started = time.time()
    letter = _letter(state)
    method = "template"
    # LLM polish runs only when a key is present; PII is masked inside
    # polish_letter_detailed before anything is sent to the API.
    polish = polish_letter_detailed(letter, state.get("facts", {}))
    if polish["text"]:
        letter, method = polish["text"], "groq-llm-polished"
    facts = state.get("facts", {})
    summary = (f"Ye {state.get('category')} ki complaint hai"
               + (f" {facts['company']} ke khilaf" if facts.get("company") else "")
               + f". Level {state.get('escalation_level', 1)} par bhejni hai: "
               + f"{(state.get('authority') or {}).get('name', '')}. "
               "Letter tayyar hai, evidence checklist aur action plan bhi sath hai.")
    versions = list(state.get("draft_versions", [])) + [{
        "version": len(state.get("draft_versions", [])) + 1,
        "method": method, "text": letter,
    }]
    return {"draft": letter, "draft_urdu": _letter_urdu(state),
            "draft_method": method,
            "llm_mode": "llm" if method == "groq-llm-polished" else "fallback",
            "llm_fallback_reason": polish["error"],
            "pii_masked_count": polish["masked_count"],
            "pii_missing_tokens": polish["missing_tokens"],
            "draft_versions": versions,
            "summary_roman_urdu": summary,
            "trace": [_trace("Drafter", f"letter likha ({method})", started,
                             "Facts + authority + tone", "English letter + Urdu letter",
                             "drafter -> critic")]}


# ---------------------------------------------------------------- Critic
def critic(state: ComplaintState) -> Dict[str, Any]:
    started = time.time()
    letter = (state.get("draft") or "")
    low = letter.lower()
    facts = state.get("facts", {})
    issues: List[str] = []
    if "subject:" not in low:
        issues.append("Subject line missing hai")
    if facts.get("company") and facts["company"].lower() not in low:
        issues.append("Company ka naam letter mein nahi hai")
    if facts.get("amount_pkr") and str(facts["amount_pkr"]) not in letter.replace(",", ""):
        issues.append("Amount letter mein missing ya badla hua hai")
    invented = set(re.findall(r"Rs\s*([\d,]+)", letter)) - {str(facts.get("amount_pkr", ""))}
    invented.discard("")
    if invented:
        issues.append(f"Letter mein aisi rakam hai jo facts mein nahi: {sorted(invented)}")
    if _contains(low, THREAT_WORDS):
        issues.append("Dhamki wali language hai, hatani hai")
    if "request" not in low:
        issues.append("Clear request (kya chahiye) missing hai")
    passed = not issues
    revisions = state.get("revision_count", 0) + (0 if passed else 1)
    history = list(state.get("critic_history", [])) + [{
        "round": len(state.get("critic_history", [])) + 1,
        "passed": passed, "issues": list(issues),
    }]
    return {"critic_passed": passed, "critic_issues": issues,
            "critic_history": history,
            "revision_count": revisions,
            "needs_review": (not passed and revisions >= MAX_REVISIONS),
            "trace": [_trace("Critic", "pass" if passed else f"issues: {issues}", started, "Draft letter + facts", "Pass" if passed else f"Revision needed: {issues}", "critic -> action_planner" if passed else "critic -> drafter (revision loop)")]}


# ---------------------------------------------------------- Action Planner
CHECKLISTS: Dict[str, List[str]] = {
    "electricity": ["Latest bijli bill ki copy", "Meter reading ki photo (date ke sath)",
                    "Pichli complaint ka number/screenshot (agar hai)",
                    "CNIC ki copy (sirf official portal/office ke liye)"],
    "telecom": ["Operator complaint/reference number", "Bill ya package deduction ka screenshot",
                "Speed test / signal issue ke screenshots (date/time ke sath)",
                "SIM/number ki details (OTP kisi ko na dein)"],
    "banking": ["Bank statement / transaction screenshot", "Bank complaint number aur correspondence ki copies",
                "CNIC ki copy (sirf official portal/office ke liye)",
                "ATM slip ya reference number (agar hai)"],
}


def action_planner(state: ComplaintState) -> Dict[str, Any]:
    started = time.time()
    category = state.get("category") or "electricity"
    level = state.get("escalation_level", 1)
    authority = state.get("authority") or {}
    ladder = state.get("escalation_ladder", [])
    plan = [
        {"step": "1", "action": f"Letter review karke apna naam, phone aur city likhein, phir {authority.get('name', 'mutaliqa idaray')} ko bhejein.",
         "channel": authority.get("channel", ""), "source_url": authority.get("source_url", "")},
        {"step": "2", "action": "Complaint number aur date note karke evidence checklist ki copies sambhal kar rakhein.",
         "channel": "", "source_url": ""},
        {"step": "3", "action": "Follow-up ke liye official channel par complaint number se status check karein.",
         "channel": "", "source_url": authority.get("source_url", "")},
    ]
    if level < len(ladder):
        nxt = ladder[level]  # next level entry (0-based)
        extra = ""
        if category == "banking":
            extra = " SBP Sunwai guidance ke mutabiq bank ka jawab 45 din mein na aye ya jawab se mutmain na hon to Banking Mohtasib se rabta kiya ja sakta hai."
        plan.append({"step": "4",
                     "action": f"Agar masla hal na ho to escalate karein: {nxt['name']}.{extra}",
                     "channel": nxt.get("channel", ""), "source_url": nxt.get("source_url", "")})
    today = date.today()
    followups = [
        {"label": "Pehla follow-up", "date": (today + timedelta(days=7)).isoformat(),
         "note": "Complaint number se status check karein."},
        {"label": "Doosra follow-up", "date": (today + timedelta(days=15)).isoformat(),
         "note": "Jawab na aye to escalation par ghaur karein."},
    ]
    return {"action_plan": plan, "followup_dates": followups,
            "evidence_checklist": CHECKLISTS.get(category, []),
            "trace": [_trace("Action Planner", f"{len(plan)} steps ka plan banaya", started,
                             "Authority + category + level", "Action plan, evidence checklist, follow-up dates",
                             "action_planner -> END")]}

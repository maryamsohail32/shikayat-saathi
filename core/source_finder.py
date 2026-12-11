"""Official source finder for the result page.

Safety rule: verified authority data comes first from the curated KB.
Search buttons are only links the user may open; this module never scrapes
the web, never invents a contact/deadline, and never claims that a
complaint has been submitted.
"""
from __future__ import annotations

from typing import Any, Dict, List
from urllib.parse import quote_plus

# Curated official domains only. Search links are query links, not contacts.
_OFFICIAL_DOMAINS: Dict[str, List[Dict[str, str]]] = {
    "electricity": [
        {"label": "NEPRA official complaint search", "domain": "nepra.org.pk",
         "query": "complaint distribution company"},
        {"label": "K-Electric official complaint search", "domain": "ke.com.pk",
         "query": "complaint customer care"},
    ],
    "gas": [
        {"label": "SSGC official complaint search", "domain": "ssgc.com.pk",
         "query": "public complaints"},
        {"label": "SNGPL official complaint search", "domain": "sngpl.com.pk",
         "query": "lodge complaint"},
        {"label": "OGRA official complaint search", "domain": "ogra.org.pk",
         "query": "consumer complaint"},
    ],
    "telecom": [
        {"label": "PTA official complaint search", "domain": "pta.gov.pk",
         "query": "register complaint operator"},
    ],
    "banking": [
        {"label": "SBP Sunwai official search", "domain": "sunwai.sbp.org.pk",
         "query": "bank complaint 45 days"},
        {"label": "Banking Mohtasib official search",
         "domain": "bankingmohtasib.gov.pk", "query": "complaint procedure"},
    ],
    "ecommerce": [
        {"label": "Punjab Consumer Protection official search",
         "domain": "cpd.gop.pk", "query": "consumer complaint court"},
    ],
}

_COMPANY_SEARCH_LABEL = {
    "roman": "Company ki official complaint page search karein",
    "en": "Search for the company's official complaint page",
    "ur": "کمپنی کا سرکاری شکایت صفحہ تلاش کریں",
}

_STEPS = {
    "roman": [
        "Official source khol kar channel aur details confirm karein.",
        "Letter copy/download karein aur evidence checklist ready karein.",
        "Official channel par complaint khud bhejein aur complaint/reference number save karein.",
        "Follow-up reminder lagayein. Jawab na aye to escalation ladder ka agla level use karein.",
    ],
    "en": [
        "Open the official source and confirm the channel and details.",
        "Copy or download the letter and prepare the evidence checklist.",
        "Send the complaint yourself through the official channel and save the complaint/reference number.",
        "Set a follow-up reminder. If there is no reply, use the next escalation level.",
    ],
    "ur": [
        "سرکاری ماخذ کھول کر چینل اور تفصیلات کی تصدیق کریں۔",
        "خط کاپی یا ڈاؤن لوڈ کریں اور شواہد کی فہرست تیار کریں۔",
        "سرکاری چینل پر شکایت خود بھیجیں اور شکایت یا حوالہ نمبر محفوظ کریں۔",
        "فالو اپ یاد دہانی لگائیں۔ جواب نہ آئے تو اگلا اسکیلیشن لیول استعمال کریں۔",
    ],
}

_UNVERIFIED_NOTE = {
    "roman": ("Ye guidance unverified hai. Seller, platform, courier ya apne "
              "province ka official channel order/app ya official website se "
              "confirm kiye baghair complaint na bhejein."),
    "en": ("This guidance is unverified. Confirm the seller, platform, courier, "
           "or your province's official channel from the order/app or official "
           "website before sending."),
    "ur": ("یہ رہنمائی غیر تصدیق شدہ ہے۔ بیچنے والے، پلیٹ فارم، کوریئر یا اپنے "
           "صوبے کا سرکاری چینل آرڈر/ایپ یا سرکاری ویب سائٹ سے تصدیق کیے بغیر شکایت نہ بھیجیں۔"),
}

_VERIFIED_NOTE = {
    "roman": ("Ye authority verified KB se ayi hai. Phir bhi bhejne se pehle "
              "official source par current channel confirm kar lein."),
    "en": ("This authority comes from the verified KB. Still confirm the "
           "current channel on the official source before sending."),
    "ur": ("یہ اتھارٹی تصدیق شدہ KB سے آئی ہے۔ پھر بھی بھیجنے سے پہلے سرکاری "
           "ماخذ پر موجودہ چینل کی تصدیق کر لیں۔"),
}

_NO_SUBMISSION = {
    "roman": "Shikayat Saathi complaint submit nahi karta. Ye sirf sahi jagah, letter aur plan tayyar karta hai.",
    "en": "Shikayat Saathi does not submit the complaint. It prepares the right destination, letter, and plan.",
    "ur": "شکایت ساتھی شکایت جمع نہیں کرتا۔ یہ صرف صحیح جگہ، خط اور منصوبہ تیار کرتا ہے۔",
}


def _search_url(query: str) -> str:
    return "https://www.google.com/search?q=" + quote_plus(query)


def official_search_links(category: str, company: str = "",
                          language: str = "roman") -> List[Dict[str, str]]:
    """Curated official-domain search links plus a company search link.

    These are links for the user to open and verify. They are not presented
    as verified contacts.
    """
    links: List[Dict[str, str]] = []
    for item in _OFFICIAL_DOMAINS.get(category, []):
        links.append({
            "label": item["label"],
            "url": _search_url(f"site:{item['domain']} {item['query']}"),
            "kind": "official_domain_search",
            "domain": item["domain"],
        })
    company = (company or "").strip()
    if company:
        links.append({
            "label": _COMPANY_SEARCH_LABEL.get(language, _COMPANY_SEARCH_LABEL["roman"]),
            "url": _search_url(f"{company} official complaint Pakistan"),
            "kind": "company_official_search",
            "domain": "",
        })
    elif category == "ecommerce":
        links.append({
            "label": _COMPANY_SEARCH_LABEL.get(language, _COMPANY_SEARCH_LABEL["roman"]),
            "url": _search_url("Pakistan online seller courier official complaint support"),
            "kind": "company_official_search",
            "domain": "",
        })
    return links


def is_verified_authority(authority: Dict[str, Any]) -> bool:
    status = str(authority.get("verification_status") or "").lower()
    return bool(authority.get("source_url") and authority.get("verified_on")
                and not status.startswith("unverified"))


def build_source_panel(result: Dict[str, Any],
                       language: str = "roman") -> Dict[str, Any]:
    """Build display-ready, honest source-finder data from a case result."""
    language = language if language in _STEPS else "roman"
    authority = dict(result.get("authority") or {})
    facts = result.get("facts") or {}
    category = str(result.get("category") or "")
    company = str(facts.get("company") or "")
    verified = is_verified_authority(authority)
    return {
        "category": category,
        "company": company,
        "company_missing": not bool(company),
        "authority_name": authority.get("name", ""),
        "level": result.get("escalation_level", authority.get("level", 1)),
        "why": result.get("authority_reason") or "",
        "channel": authority.get("channel", ""),
        "source_url": authority.get("source_url") or "",
        "verified_on": authority.get("verified_on") or "",
        "verification_status": authority.get("verification_status", ""),
        "verified": verified,
        "verification_label": "Verified official source" if verified else "Unverified guidance",
        "note": (_VERIFIED_NOTE if verified else _UNVERIFIED_NOTE)[language],
        "steps": list(_STEPS[language]),
        "search_links": official_search_links(category, company, language),
        "no_submission_note": _NO_SUBMISSION[language],
    }


def email_draft_url(letter: str, subject: str = "Formal Complaint") -> str:
    """Mailto draft with no invented recipient."""
    return ("mailto:?subject=" + quote_plus(subject)
            + "&body=" + quote_plus(letter or ""))

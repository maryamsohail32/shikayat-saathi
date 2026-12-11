"""Optional Groq LLM letter polish with PII masking.

Credibility rules (v3):
- The deterministic template letter is always built first.
- If GROQ_API_KEY is present, the Drafter asks the LLM to polish it.
  Before anything leaves the machine, core.privacy.mask_pii replaces
  CNIC/phone/card/IBAN/email with placeholders and permanently removes
  OTP/PIN/CVV/password values. The mapping is held only in memory for
  the duration of this call: it is never saved to the database, logs,
  or the LangGraph checkpointer, and only the masked *count* is
  returned for the UI badge.
- If no key is present, or the API call fails for any reason, the
  template letter is kept and the caller labels it honestly as
  fallback template mode. The key is never logged or shown.
"""
from __future__ import annotations

import json
import os
from typing import Any, Dict, Optional

from core.privacy import mask_pii, unmask


def llm_available() -> bool:
    return bool(os.getenv("GROQ_API_KEY", "").strip())


def polish_letter_detailed(letter: str, facts: dict) -> Dict[str, Any]:
    """Polish `letter` with the LLM, masking PII first.

    Returns a dict:
      text: polished letter, or None to keep the template version
      masked_count: sensitive items masked/removed before the API call
      missing_tokens: placeholders the LLM dropped (tokens only, no values)
      error: short reason when text is None ("no_key", "api_error", ...)
    """
    if not llm_available():
        return {"text": None, "masked_count": 0, "missing_tokens": [],
                "error": "no_key"}
    masked_letter = mask_pii(letter)
    masked_facts = mask_pii(json.dumps(facts, ensure_ascii=False, default=str))
    masked_count = masked_letter.total_masked + masked_facts.total_masked
    try:
        from groq import Groq

        client = Groq(api_key=os.environ["GROQ_API_KEY"], timeout=20.0)
        model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
        prompt = (
            "You are editing a consumer complaint letter. Improve clarity and "
            "politeness only. Do NOT add, remove, or change any fact, number, "
            "date, name, or amount. Keep every [[PLACEHOLDER]] token exactly "
            "as written. Do NOT add legal claims or threats. "
            "Return only the letter text.\n\nFacts that must stay exact: "
            f"{masked_facts.text}\n\nLetter:\n{masked_letter.text}"
        )
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
        )
        text = (response.choices[0].message.content or "").strip()
        if len(text) <= 100:
            return {"text": None, "masked_count": masked_count,
                    "missing_tokens": [], "error": "empty_response"}
        restored, missing = unmask(text, masked_letter.mapping)
        return {"text": restored, "masked_count": masked_count,
                "missing_tokens": missing, "error": None}
    except Exception:
        # Never surface the exception text: it could echo request data.
        return {"text": None, "masked_count": masked_count,
                "missing_tokens": [], "error": "api_error"}


def polish_letter(letter: str, facts: dict) -> Optional[str]:
    """Backwards-compatible wrapper returning only the polished text."""
    return polish_letter_detailed(letter, facts)["text"]


def guide_answer_llm(question: str, language: str = "roman") -> Optional[str]:
    """Answer an unmatched Saathi Guide question with Groq, safely.

    The question is PII-masked before the call. The system prompt limits
    the guide to app usage and forbids inventing authority contacts,
    deadlines, or legal advice. Returns None on no key / API failure so
    the deterministic fallback can answer instead.
    """
    if not llm_available() or not (question or "").strip():
        return None
    masked = mask_pii(question.strip()[:1000])
    lang_name = {"en": "English", "ur": "Urdu script"}.get(language, "Roman Urdu")
    system = (
        "You are Saathi Guide inside Shikayat Saathi, a LangGraph consumer "
        "complaint escalation assistant for Pakistan. Categories: electricity, "
        "gas, telecom/internet, banking, online shopping/courier. Escalation: "
        "Level 1 helpline/support, Level 2 formal written company complaint, "
        "Level 3 regulator/consumer body. Run command: python -m streamlit "
        "run app.py --server.port 8502, then http://localhost:8502. API key "
        "is optional in .env as GROQ_API_KEY; without it fallback template "
        "mode works. Answer only about using this app, complaints workflow, "
        "privacy, voice complaint input (mic record or audio upload, Groq Whisper transcription into the textbox for review; needs GROQ_API_KEY and internet), demo, or troubleshooting. Never invent authority phone "
        "numbers, emails, deadlines, or legal advice. Never ask for CNIC, "
        "OTP, PIN, CVV, or card numbers. Keep it short, friendly, step by "
        f"step, in {lang_name}. If asked something unrelated, politely "
        "redirect to app help and suggest a relevant question."
    )
    try:
        from groq import Groq
        client = Groq(api_key=os.environ["GROQ_API_KEY"], timeout=20.0)
        model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "system", "content": system},
                      {"role": "user", "content": masked.text}],
            temperature=0.3,
        )
        text = (response.choices[0].message.content or "").strip()
        if len(text) < 20:
            return None
        restored, _missing = unmask(text, masked.mapping)
        return restored
    except Exception:
        return None

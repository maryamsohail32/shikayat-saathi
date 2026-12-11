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

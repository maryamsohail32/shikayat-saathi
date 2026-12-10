"""Optional Groq LLM enhancement.

The app works fully without a key: the Drafter uses a deterministic template.
If GROQ_API_KEY is present in the environment (.env), the template letter is
polished by the LLM under strict instructions to keep every fact unchanged.
Any LLM failure falls back to the template. The key is never logged or shown.
"""
from __future__ import annotations

import os


def llm_available() -> bool:
    return bool(os.getenv("GROQ_API_KEY", "").strip())


def polish_letter(letter: str, facts: dict) -> str | None:
    """Return a polished letter, or None to keep the template version."""
    if not llm_available():
        return None
    try:
        from groq import Groq

        client = Groq(api_key=os.environ["GROQ_API_KEY"], timeout=20.0)
        model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
        prompt = (
            "You are editing a consumer complaint letter. Improve clarity and "
            "politeness only. Do NOT add, remove, or change any fact, number, "
            "date, name, or amount. Do NOT add legal claims or threats. "
            "Return only the letter text.\n\nFacts that must stay exact: "
            f"{facts}\n\nLetter:\n{letter}"
        )
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
        )
        text = (response.choices[0].message.content or "").strip()
        return text if len(text) > 100 else None
    except Exception:
        return None

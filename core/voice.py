"""Voice complaint transcription with Groq Whisper.

Audio is sent only when the user explicitly records/uploads audio and
clicks the transcribe button in the UI. The transcript is returned to
the complaint textbox for review/editing; this module never submits a
complaint and never logs or exposes the API key.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict

SUPPORTED_AUDIO_EXTENSIONS = {"wav", "mp3", "m4a", "ogg", "webm"}
MAX_AUDIO_BYTES = 25 * 1024 * 1024
DEFAULT_WHISPER_MODEL = "whisper-large-v3"


def _language_hint(language: str) -> str:
    """Map UI language to a Whisper language hint.

    Roman Urdu speakers usually speak Urdu, so both Roman Urdu and Urdu
    UI modes use the Urdu hint. The returned transcript may therefore
    be Urdu script even in Roman Urdu mode; the user reviews it in the
    textbox before running the agents.
    """
    return "en" if language == "en" else "ur"


def transcribe_audio(audio_bytes: bytes, filename: str,
                     language: str = "roman") -> Dict[str, Any]:
    """Transcribe recorded/uploaded audio.

    Returns a dict with:
      text: transcript, or None when transcription did not happen
      error: None, "no_key", "empty_audio", "unsupported_format",
             "too_large", "empty_transcript", or "api_error"
      model: Whisper model name used/requested
    """
    model = os.getenv("GROQ_WHISPER_MODEL", DEFAULT_WHISPER_MODEL).strip() \
        or DEFAULT_WHISPER_MODEL
    if not audio_bytes:
        return {"text": None, "error": "empty_audio", "model": model}
    extension = Path(filename or "").suffix.lower().lstrip(".")
    if extension not in SUPPORTED_AUDIO_EXTENSIONS:
        return {"text": None, "error": "unsupported_format", "model": model}
    if len(audio_bytes) > MAX_AUDIO_BYTES:
        return {"text": None, "error": "too_large", "model": model}
    if not os.getenv("GROQ_API_KEY", "").strip():
        return {"text": None, "error": "no_key", "model": model}

    safe_name = f"complaint.{extension}"
    prompt = (
        "Consumer complaint in Pakistan about electricity, gas, telecom, "
        "banking, or online shopping. Preserve company names, amounts, "
        "dates, and whether a previous complaint was made."
    )
    try:
        from groq import Groq

        client = Groq(api_key=os.environ["GROQ_API_KEY"], timeout=60.0)
        response = client.audio.transcriptions.create(
            file=(safe_name, audio_bytes),
            model=model,
            language=_language_hint(language),
            prompt=prompt,
            response_format="json",
            temperature=0.0,
        )
        if isinstance(response, dict):
            text = str(response.get("text") or "").strip()
        else:
            text = str(getattr(response, "text", "") or "").strip()
        if not text:
            return {"text": None, "error": "empty_transcript", "model": model}
        return {"text": text, "error": None, "model": model}
    except Exception:
        # Do not surface exception text; it may echo request metadata.
        return {"text": None, "error": "api_error", "model": model}

"""
privacy.py - LLM ko text bhejne se PEHLE sensitive details chhupata hai.

Design (viva ke liye):
  1. Reversible masking: CNIC/phone/card/IBAN/email ko placeholder (jaise [[CNIC_1]])
     se badal diya jata hai. LLM sirf placeholder dekhta hai. Letter ban jaye to
     unmask() asli values wapas daal deta hai, isliye final letter mein sahi
     consumer/CNIC number aata hai.
  2. Secrets (OTP, PIN, CVV, password) permanently hata diye jate hain. Inki letter
     mein kabhi zarurat nahi hoti, to wapas nahi daale jate.
  3. False positive safe hai: agar koi 13-digit consumer number galti se "CNIC"
     samjha gaya, to bhi unmask ke baad letter mein sahi number aata hai.

Limitations (honestly):
  - Regex based hai, har format nahi pakarta (naam, ghar ka pata, landline numbers nahi).
  - mapping mein asli values hoti hain; isko kahin save karo to uski hifazat tumhari zimmedari hai.
  - "pin 54000" jaisi postal-code line bhi secret samajh kar hat sakti hai (conservative choice).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable, Optional

# ---- regex patterns ------------------------------------------------------
# Secrets: "OTP 123456", "otp: 4455", "PIN hai 1234", "cvv is 123"
SECRET_RE = re.compile(
    r"\b(otp|pin|cvv|cvc|password|passcode)\b(?:\s*(?:is|hai|ha|code|:|=))*\s*(\d{3,8})\b",
    re.IGNORECASE,
)
# Pakistani IBAN: PK + 2 digits + 4 letters + 16 digits (spaces allowed)
IBAN_RE = re.compile(r"\bPK\d{2}\s?[A-Z]{4}(?:\s?\d{4}){4}\b", re.IGNORECASE)
# Card: 15-19 digits (space/dash allowed), phir Luhn check
CARD_RE = re.compile(r"(?<!\d)(?:\d[ -]?){14,18}\d(?!\d)")
CNIC_DASHED_RE = re.compile(r"(?<!\d)\d{5}-\d{7}-\d(?!\d)")
CNIC_BARE_RE = re.compile(r"(?<!\d)\d{13}(?!\d)")
# Pakistani mobile: 0300-1234567, 03001234567, +92 300 1234567, 923001234567
PHONE_RE = re.compile(r"(?<!\d)(?:\+?92|0)[\s-]?3\d{2}[\s-]?\d{7}(?!\d)")
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")


def luhn_valid(number: str) -> bool:
    """Card number sahi hai ya nahi (Luhn checksum).
    number: card string (spaces/dashes ho sakte hain, sirf digits gine jate hain).
    Return: True agar checksum pass ho.
    """
    digits = [int(ch) for ch in re.sub(r"\D", "", number)]
    if not 13 <= len(digits) <= 19:
        return False
    total = 0
    # right se left, har doosra digit double karo; agar 9 se bara ho to 9 ghatao
    for index, digit in enumerate(reversed(digits)):
        if index % 2 == 1:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return total % 10 == 0


@dataclass
class MaskResult:
    """mask_pii ka natija.
    text: masked text (LLM ko ye bhejo).
    mapping: {"[[CNIC_1]]": "42101-1234567-1"} (unmask ke liye).
    counts: har type kitni baar mila, jaise {"CNIC": 1, "PHONE": 1}.
    removed_secrets: kitne OTP/PIN/CVV hamesha ke liye hata diye gaye.
    """

    text: str
    mapping: dict[str, str] = field(default_factory=dict)
    counts: dict[str, int] = field(default_factory=dict)
    removed_secrets: int = 0

    @property
    def total_masked(self) -> int:
        """UI badge ke liye total (masked + removed)."""
        return sum(self.counts.values()) + self.removed_secrets


def mask_pii(text: str) -> MaskResult:
    """Text mein sensitive details dhoond kar placeholder se badalta hai.
    text: user ka original text.
    Return: MaskResult (masked text + mapping + counts).
    """
    result = MaskResult(text=text)
    reverse: dict[str, str] = {}  # same value dobara aaye to same placeholder

    def make_replacer(label: str, validator: Optional[Callable[[str], bool]] = None):
        def _replace(match: re.Match) -> str:
            original = match.group(0)
            if validator is not None and not validator(original):
                return original  # validator fail (jaise galat Luhn) to chhor do
            if original in reverse:
                return reverse[original]
            count = result.counts.get(label, 0) + 1
            result.counts[label] = count
            token = f"[[{label}_{count}]]"
            result.mapping[token] = original
            reverse[original] = token
            return token

        return _replace

    # 1) Secrets pehle (taake un ke digits baad mein kisi aur rule mein na phanse)
    current, removed = SECRET_RE.subn(lambda m: f"{m.group(1)} [REMOVED]", text)
    result.removed_secrets = removed

    # 2) Order matter karta hai: lambay/specific patterns pehle
    rules: list[tuple[str, re.Pattern, Optional[Callable[[str], bool]]]] = [
        ("IBAN", IBAN_RE, None),
        ("CARD", CARD_RE, luhn_valid),
        ("CNIC", CNIC_DASHED_RE, None),
        ("CNIC", CNIC_BARE_RE, None),
        ("PHONE", PHONE_RE, None),
        ("EMAIL", EMAIL_RE, None),
    ]
    for label, pattern, validator in rules:
        current = pattern.sub(make_replacer(label, validator), current)

    result.text = current
    return result


def unmask(text: str, mapping: dict[str, str]) -> tuple[str, list[str]]:
    """LLM ke output mein placeholders ki jagah asli values wapas daalta hai.
    text: LLM ka output (letter). mapping: MaskResult.mapping.
    Return: (unmasked text, missing_tokens). missing_tokens wo placeholders hain jo
    LLM ne output mein likhe hi nahi (ya badal diye); UI mein warning dikhao.
    """
    missing: list[str] = []
    for token, original in mapping.items():
        if token in text:
            text = text.replace(token, original)
        else:
            missing.append(token)
    return text, missing

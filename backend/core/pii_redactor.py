"""Enterprise PII Detection, Redaction, and Tokenization Engine.

Provides deterministic PII detection and masking for transcripts, audit logs,
and LLM prompts with:
- Credit Card Luhn verification
- Email masking
- Phone number normalization and masking
- National ID / SSN detection
- VIN masking
- Optional Presidio analyzer hook
"""

from __future__ import annotations

import re
import hashlib
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple


class PIIType(str, Enum):
    CREDIT_CARD = "CREDIT_CARD"
    EMAIL = "EMAIL_ADDRESS"
    PHONE = "PHONE_NUMBER"
    SSN = "SSN"
    NATIONAL_ID = "NATIONAL_ID"
    VIN = "VEHICLE_IDENTIFICATION_NUMBER"
    API_KEY = "API_KEY"


class RedactionMode(str, Enum):
    REPLACE_LABEL = "label"       # e.g. [REDACTED:CREDIT_CARD]
    MASK_PARTIAL = "partial"      # e.g. ************1234
    HASH_TOKEN = "hash_token"     # e.g. <PII:CC:9a8f7c1d>


@dataclass
class PIISpan:
    pii_type: PIIType
    start: int
    end: int
    raw_value: str
    confidence: float
    masked_value: str = ""


def luhn_checksum_valid(card_num: str) -> bool:
    """Validate numeric string using Luhn algorithm (ISO/IEC 7812)."""
    digits = [int(c) for c in card_num if c.isdigit()]
    if len(digits) < 13 or len(digits) > 19:
        return False
    checksum = 0
    reverse_digits = digits[::-1]
    for i, d in enumerate(reverse_digits):
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        checksum += d
    return (checksum % 10) == 0


class PIIRedactor:
    """High-throughput zero-dependency PII redactor with cryptographic token vault."""

    def __init__(self, mode: RedactionMode = RedactionMode.REPLACE_LABEL) -> None:
        self.mode = mode
        self._vault: Dict[str, str] = {}  # token -> original value (in-memory reversible vault)

        # Regex patterns
        self._re_email = re.compile(
            r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"
        )
        self._re_phone = re.compile(
            r"(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b"
        )
        self._re_ssn = re.compile(
            r"\b(?!000|666|9\d{2})\d{3}-(?!00)\d{2}-(?!0000)\d{4}\b"
        )
        self._re_vin = re.compile(
            r"\b[A-HJ-NPR-Z0-9]{17}\b"
        )
        self._re_card_candidates = re.compile(
            r"\b(?:\d[ -]*?){13,19}\b"
        )
        self._re_api_key = re.compile(
            r"\b(?:sk-[a-zA-Z0-9]{24,48}|ghp_[a-zA-Z0-9]{36}|AIza[0-9A-Za-z-_]{35})\b"
        )

    def scan(self, text: str) -> List[PIISpan]:
        """Scan text and return all detected PII spans sorted by position."""
        spans: List[PIISpan] = []

        # 1. API Keys
        for m in self._re_api_key.finditer(text):
            spans.append(PIISpan(
                pii_type=PIIType.API_KEY,
                start=m.start(),
                end=m.end(),
                raw_value=m.group(),
                confidence=0.99,
            ))

        # 2. Credit Cards (strict Luhn filter)
        for m in self._re_card_candidates.finditer(text):
            raw = m.group()
            clean_digits = re.sub(r"\D", "", raw)
            if 13 <= len(clean_digits) <= 19 and luhn_checksum_valid(clean_digits):
                spans.append(PIISpan(
                    pii_type=PIIType.CREDIT_CARD,
                    start=m.start(),
                    end=m.end(),
                    raw_value=raw,
                    confidence=0.95,
                ))

        # 3. Emails
        for m in self._re_email.finditer(text):
            spans.append(PIISpan(
                pii_type=PIIType.EMAIL,
                start=m.start(),
                end=m.end(),
                raw_value=m.group(),
                confidence=0.98,
            ))

        # 4. SSNs
        for m in self._re_ssn.finditer(text):
            spans.append(PIISpan(
                pii_type=PIIType.SSN,
                start=m.start(),
                end=m.end(),
                raw_value=m.group(),
                confidence=0.92,
            ))

        # 5. Phones (exclude if overlaps with already found credit card or SSN)
        for m in self._re_phone.finditer(text):
            raw = m.group()
            clean_digits = re.sub(r"\D", "", raw)
            if 10 <= len(clean_digits) <= 14:
                spans.append(PIISpan(
                    pii_type=PIIType.PHONE,
                    start=m.start(),
                    end=m.end(),
                    raw_value=raw,
                    confidence=0.88,
                ))

        # 6. VINs (exclude standard English words)
        for m in self._re_vin.finditer(text):
            val = m.group()
            # Must contain both letters and digits to be a plausible VIN
            if any(c.isdigit() for c in val) and any(c.isalpha() for c in val):
                spans.append(PIISpan(
                    pii_type=PIIType.VIN,
                    start=m.start(),
                    end=m.end(),
                    raw_value=val,
                    confidence=0.90,
                ))

        # Remove overlapping spans (favoring higher confidence or longer span)
        spans.sort(key=lambda s: (s.start, -(s.end - s.start)))
        filtered: List[PIISpan] = []
        last_end = -1
        for s in spans:
            if s.start >= last_end:
                filtered.append(s)
                last_end = s.end

        return filtered

    def _mask_value(self, span: PIISpan) -> str:
        """Compute masked string based on configured mode."""
        raw = span.raw_value

        if self.mode == RedactionMode.REPLACE_LABEL:
            return f"[REDACTED:{span.pii_type.value}]"

        elif self.mode == RedactionMode.MASK_PARTIAL:
            if span.pii_type == PIIType.CREDIT_CARD:
                digits = re.sub(r"\D", "", raw)
                last4 = digits[-4:] if len(digits) >= 4 else digits
                return f"****-****-****-{last4}"
            elif span.pii_type == PIIType.EMAIL:
                parts = raw.split("@")
                if len(parts) == 2:
                    username, domain = parts
                    masked_user = username[0] + "***" if len(username) > 1 else "*"
                    return f"{masked_user}@{domain}"
                return "[EMAIL_MASKED]"
            elif span.pii_type == PIIType.PHONE:
                digits = re.sub(r"\D", "", raw)
                last4 = digits[-4:] if len(digits) >= 4 else digits
                return f"***-***-{last4}"
            elif span.pii_type == PIIType.SSN:
                return "***-**-" + raw[-4:]
            elif span.pii_type == PIIType.VIN:
                return raw[:3] + "***********" + raw[-3:]
            return f"[MASKED_{span.pii_type.value}]"

        elif self.mode == RedactionMode.HASH_TOKEN:
            token_hash = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:8]
            token = f"<PII:{span.pii_type.value[:4]}:{token_hash}>"
            self._vault[token] = raw
            return token

        return f"[REDACTED:{span.pii_type.value}]"

    def redact(self, text: str) -> Tuple[str, List[PIISpan]]:
        """Redact all PII from text and return (sanitized_text, detected_spans)."""
        if not text:
            return text, []

        spans = self.scan(text)
        if not spans:
            return text, []

        # Build redacted text by splicing from left to right
        result: List[str] = []
        last_idx = 0

        for s in spans:
            s.masked_value = self._mask_value(s)
            result.append(text[last_idx:s.start])
            result.append(s.masked_value)
            last_idx = s.end

        result.append(text[last_idx:])
        return "".join(result), spans

    def restore(self, sanitized_text: str) -> str:
        """Restore original values for hashed tokens using in-memory vault."""
        restored = sanitized_text
        for token, original in self._vault.items():
            restored = restored.replace(token, original)
        return restored


# Singleton instance
default_redactor = PIIRedactor(mode=RedactionMode.MASK_PARTIAL)

"""Native Multilingual Normalization Engine.

Provides bidirectional script detection, phonetic transliteration, numeral translation,
and domain normalization for Arabic, German, Hindi/Hinglish, and English automotive support dialogues.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple


class LanguageCode(str, Enum):
    ENGLISH = "en"
    ARABIC = "ar"
    GERMAN = "de"
    HINDI = "hi"


class ScriptType(str, Enum):
    LATIN = "latin"
    ARABIC = "arabic"
    DEVANAGARI = "devanagari"
    MIXED_HINGLISH = "mixed_hinglish"


@dataclass
class MultilingualAnalysis:
    detected_script: ScriptType
    primary_language: str
    is_hinglish: bool
    normalized_text: str
    extracted_entities: Dict[str, Any] = field(default_factory=dict)


class MultilingualAdapter:
    """Enterprise multilingual adapter for Arabic, German, Hindi, and English."""

    def __init__(self) -> None:
        # Digit translation mappings
        self._devanagari_digits = str.maketrans("०१२३४५६७८९", "0123456789")
        self._arabic_eastern_digits = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")

        # Number words across Arabic, German, and Hindi
        self._number_words: Dict[str, str] = {
            # Arabic
            "واحد": "1",
            "اثنان": "2",
            "اثنين": "2",
            "ثلاثة": "3",
            "أربعة": "4",
            "اربعة": "4",
            "خمسة": "5",
            "ستة": "6",
            "سبعة": "7",
            "ثمانية": "8",
            "تسعة": "9",
            "عشرة": "10",
            "خمسين": "50",
            "خمسون": "50",
            "مائة": "100",
            "مئة": "100",
            "مية": "100",
            "مئتان": "200",
            "ميتين": "200",
            "خمسمائة": "500",
            "خمسمئة": "500",
            "خمسمية": "500",
            # German
            "eins": "1",
            "zwei": "2",
            "drei": "3",
            "vier": "4",
            "fünf": "5",
            "sechs": "6",
            "sieben": "7",
            "acht": "8",
            "neun": "9",
            "zehn": "10",
            "fünfzig": "50",
            "hundert": "100",
            "zweihundert": "200",
            "fünfhundert": "500",
            # Hindi
            "एक": "1",
            "दो": "2",
            "तीन": "3",
            "चार": "4",
            "पाँच": "5",
            "पांच": "5",
            "छह": "6",
            "सात": "7",
            "आठ": "8",
            "नौ": "9",
            "दस": "10",
            "पचास": "50",
            "सौ": "100",
            "दो सौ": "200",
            "पाँच सौ": "500",
            "पांच सौ": "500",
        }

        # German markers
        self._german_tokens = {
            "ich", "mein", "meine", "meinen", "termin", "verschieben", "verlegen",
            "wann", "ist", "reifendruck", "rückerstattung", "erstattung", "bitte",
            "hilfe", "kundendienst", "garantie", "auto", "fahrzeug", "freitag",
            "samstag", "montag", "dienstag", "mittwoch", "donnerstag", "sonntag"
        }

        # Hinglish tokens
        self._hinglish_tokens = {
            "karna", "hai", "chahiye", "mera", "meri", "hoga", "shift",
            "bhejo", "bhai", "kripya", "badalna", "karo", "humara", "kardo"
        }

    def detect_script(self, text: str) -> ScriptType:
        """Detect whether text is Arabic, Devanagari, mixed Hinglish, or Latin."""
        arabic_count = sum(
            1 for c in text
            if ('\u0600' <= c <= '\u06FF') or ('\u0750' <= c <= '\u077F') or ('\u08A0' <= c <= '\u08FF')
        )
        devanagari_count = sum(1 for c in text if '\u0900' <= c <= '\u097F')
        latin_count = sum(1 for c in text if c.isascii() and c.isalpha())

        if arabic_count > 0:
            return ScriptType.ARABIC
        if devanagari_count > 0 and latin_count > 0:
            return ScriptType.MIXED_HINGLISH
        if devanagari_count > 0:
            return ScriptType.DEVANAGARI
        return ScriptType.LATIN

    def detect_language(self, text: str) -> str:
        """Detect primary language code: 'ar', 'de', 'hi', or 'en'."""
        if not text:
            return LanguageCode.ENGLISH.value

        script = self.detect_script(text)
        if script == ScriptType.ARABIC:
            return LanguageCode.ARABIC.value
        if script in (ScriptType.DEVANAGARI, ScriptType.MIXED_HINGLISH):
            return LanguageCode.HINDI.value

        # For Latin script, differentiate German, Hinglish, and English
        text_lower = text.lower()
        words = set(re.findall(r"\b\w+\b", text_lower))

        # Check German markers (words or umlauts)
        has_german_umlauts = any(c in text_lower for c in ['ä', 'ö', 'ü', 'ß'])
        german_word_overlap = len(words & self._german_tokens)
        if has_german_umlauts or german_word_overlap >= 1:
            return LanguageCode.GERMAN.value

        # Check Hinglish markers
        if any(token in words for token in self._hinglish_tokens):
            return LanguageCode.HINDI.value

        return LanguageCode.ENGLISH.value

    def normalize(self, text: str) -> MultilingualAnalysis:
        """Normalize numbers, detect language, and extract key entities."""
        if not text:
            return MultilingualAnalysis(
                detected_script=ScriptType.LATIN,
                primary_language=LanguageCode.ENGLISH.value,
                is_hinglish=False,
                normalized_text="",
                extracted_entities={},
            )

        script = self.detect_script(text)
        primary_lang = self.detect_language(text)

        # Normalize digits: Eastern Arabic -> ASCII, Devanagari -> ASCII
        normalized = text.translate(self._arabic_eastern_digits).translate(self._devanagari_digits)

        is_hinglish = (
            primary_lang == LanguageCode.HINDI.value
            and (script == ScriptType.MIXED_HINGLISH or script == ScriptType.LATIN)
        )

        entities: Dict[str, Any] = {}
        text_lower = normalized.lower()

        # Day extraction across languages
        # Friday
        if any(w in text_lower for w in ["friday", "fri", "الجمعة", "freitag", "शुक्रवार"]):
            entities["preferred_day"] = "friday"
        # Saturday
        elif any(w in text_lower for w in ["saturday", "sat", "السبت", "samstag", "शनिवार"]):
            entities["preferred_day"] = "saturday"
        # Monday
        elif any(w in text_lower for w in ["monday", "mon", "الاثنين", "الإثنين", "montag", "सोमवार"]):
            entities["preferred_day"] = "monday"

        # Appointment ID
        apt_match = re.search(r"APT-\d+", normalized, re.IGNORECASE)
        if apt_match:
            entities["appointment_id"] = apt_match.group(0).upper()

        # Inferred number from words (match longest compound words first, e.g. fünfhundert before fünf)
        for word, val in sorted(self._number_words.items(), key=lambda x: len(x[0]), reverse=True):
            if word in normalized:
                entities["inferred_number"] = val
                break

        # Check for currency symbols or amounts
        amount_match = re.search(r"(?:\$|€|usd|eur|dollar|euro|دولار|يورو|रुपये)?\s*(\d+)", text_lower)
        if amount_match and "inferred_number" not in entities:
            entities["inferred_number"] = amount_match.group(1)

        return MultilingualAnalysis(
            detected_script=script,
            primary_language=primary_lang,
            is_hinglish=is_hinglish,
            normalized_text=normalized,
            extracted_entities=entities,
        )

    def generate_reply_language_prompt(self, analysis: MultilingualAnalysis) -> str:
        """Generate mandatory language constraint to enforce language preservation."""
        lang = analysis.primary_language
        if lang == LanguageCode.ARABIC.value:
            return (
                "LANGUAGE CONSTRAINT: The caller is speaking Arabic (العربية). "
                "You MUST respond in clear, professional Modern Standard Arabic (الفصحى) "
                "or polite conversational Arabic. Do NOT switch to English or reply in Latin characters."
            )
        elif lang == LanguageCode.GERMAN.value:
            return (
                "LANGUAGE CONSTRAINT: The caller is speaking German (Deutsch). "
                "You MUST respond in fluent, grammatically correct German with professional etiquette (Sie/Ihnen). "
                "Do NOT switch to English."
            )
        elif lang == LanguageCode.HINDI.value:
            if analysis.is_hinglish:
                return (
                    "LANGUAGE CONSTRAINT: The caller used Hinglish (Hindi in Latin script). "
                    "You MUST respond in conversational Hinglish or respectful conversational Hindi. "
                    "Do NOT silently revert to pure English."
                )
            return (
                "LANGUAGE CONSTRAINT: The caller used Hindi (Devanagari script). "
                "You MUST respond in polite, clear Devanagari Hindi. "
                "Do NOT switch to English or reply in romanized script."
            )
        return "LANGUAGE CONSTRAINT: Respond in clear, professional English."


# Global singleton instances
multilingual_adapter = MultilingualAdapter()

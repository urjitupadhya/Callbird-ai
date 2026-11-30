"""Speech Sanitizer & Conversational Delivery Engine for Human-Sounding TTS.

Transforms raw LLM text into ear-optimized conversational speech:
1. Strips internal citation tokens (e.g. [KB-WARRANTY-002], [DOC-404], [APPT-8801]).
2. Normalizes numbers, currency, dates, and Devanagari numerals into natural spoken prose.
3. Applies domain pronunciation lexicons (e.g. Apollo-99, Callbird, ABS, TPMS).
4. Inserts conversational micro-acknowledgments (backchannels like 'ji bilkul', 'haanji')
   to reduce perceived latency during knowledge lookups.
5. Formats cadence for phone audio with short, digestible breath groups.
"""

from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple


class SpeechSanitizer:
    """Pre-processes text before delivery to TTS engines (Sarvam, ElevenLabs, Cartesia)."""

    def __init__(self) -> None:
        # Regex to strip citation badges and internal audit keys (e.g. [KB-...], [DISPATCH-...], [POLICY:...])
        self._citation_pattern = re.compile(r"\[[A-Za-z0-9_\-]+(?::|\-)[^\]]+\]")
        self._markdown_link_pattern = re.compile(r"\[([^\]]+)\]\([^\)]+\)")
        self._markdown_decor_pattern = re.compile(r"[*_~`#>]")
        self._devanagari_digits = str.maketrans("०१२३४५६७८९", "0123456789")

        # Pronunciation lexicon for automotive terms & brand codes
        self._lexicon_en: Dict[str, str] = {
            r"\bApollo-99\b": "Apollo ninety nine",
            r"\bCallbird\b": "Call-bird",
            r"\bABS\b": "A B S",
            r"\bTPMS\b": "T P M S",
            r"\bECU\b": "E C U",
            r"\bKYC\b": "K Y C",
            r"\bBHP\b": "B H P",
            r"\bPSI\b": "P S I",
            r"\bVIN\b": "V I N",
            r"\biDrive\b": "eye-Drive",
            r"\bLL-01\b": "Long-life zero one",
            r"\b0W-20\b": "zero W twenty",
            r"\b5W-30\b": "five W thirty",
            r"\bZF 8HP\b": "Z F eight H P",
            r"\b320i\b": "three twenty eye",
            r"\bG20\b": "G twenty",
            r"\bG80\b": "G eighty",
            r"\bG05\b": "G zero five",
            r"\bDOT 4\b": "D O T four",
            r"\bAPT-(\d+)\b": lambda m: f"appointment {' '.join(m.group(1))}",
        }

        self._lexicon_hi: Dict[str, str] = {
            r"\bApollo-99\b": "अपोलो निन्यानवे",
            r"\bCallbird\b": "कॉल-बर्ड",
            r"\bABS\b": "ए बी एस",
            r"\bTPMS\b": "टी पी एम एस",
            r"\bECU\b": "ई सी यू",
            r"\bKYC\b": "के वाई सी",
            r"\bPSI\b": "पी एस आई",
            r"\biDrive\b": "आई-ड्राइव",
            r"\b320i\b": "तीन सौ बीस आई",
            r"\bAPT-(\d+)\b": lambda m: f"अपॉइंटमेंट {' '.join(m.group(1))}",
        }

        # Number-to-words for common currencies
        self._currency_en = [
            (re.compile(r"\$(\d+(?:\.\d{2})?)"), r"\1 dollars"),
            (re.compile(r"₹(\d+)"), r"\1 rupees"),
            (re.compile(r"(\d+)\s*USD", re.IGNORECASE), r"\1 dollars"),
            (re.compile(r"(\d+)\s*INR", re.IGNORECASE), r"\1 rupees"),
        ]

        self._currency_hi = [
            (re.compile(r"\$(\d+)"), r"\1 डॉलर"),
            (re.compile(r"₹(\d+)"), r"\1 रुपये"),
            (re.compile(r"(\d+)\s*USD", re.IGNORECASE), r"\1 डॉलर"),
            (re.compile(r"(\d+)\s*INR", re.IGNORECASE), r"\1 रुपये"),
        ]

        # Hindi numeral words for 0-1000
        self._hindi_numbers: Dict[str, str] = {
            "500": "पांच सौ",
            "100": "सौ",
            "200": "दो सौ",
            "300": "तीन सौ",
            "400": "चार सौ",
            "1000": "एक हज़ार",
            "50": "पचास",
            "32": "बत्तीस",
        }

    def strip_citations(self, text: str) -> str:
        """Completely eliminate metadata citations like [KB-WARRANTY-002]."""
        # 1. Strip markdown links [text](url) -> text
        text = self._markdown_link_pattern.sub(r"\1", text)
        # 2. Strip bracketed citation tags [KB-...]
        text = self._citation_pattern.sub("", text)
        # 3. Strip bold/italic/backtick syntax
        text = self._markdown_decor_pattern.sub("", text)
        # 4. Clean extra whitespace and space preceding punctuation
        text = re.sub(r"\s+", " ", text).strip()
        text = re.sub(r"\s+([.,!?;:।])", r"\1", text)
        return text.strip()

    def normalize_numerals(self, text: str, language: str = "en") -> str:
        """Convert Devanagari numerals and currencies into spoken language."""
        # Translate Devanagari numerals to standard digits first
        text = text.translate(self._devanagari_digits)

        # Normalize currency tokens
        if language.startswith("hi"):
            for pattern, repl in self._currency_hi:
                text = pattern.sub(repl, text)
            # Expand common numbers to Hindi spoken words
            for num_str, word in self._hindi_numbers.items():
                text = re.sub(rf"\b{num_str}\b", word, text)
        else:
            for pattern, repl in self._currency_en:
                text = pattern.sub(repl, text)

        return text

    def apply_lexicon(self, text: str, language: str = "en") -> str:
        """Apply pronunciation overrides for brand names and domain acronyms."""
        lexicon = self._lexicon_hi if language.startswith("hi") else self._lexicon_en
        for pattern, replacement in lexicon.items():
            if callable(replacement):
                text = re.sub(pattern, replacement, text)
            else:
                text = re.sub(pattern, replacement, text)
        return text

    def add_backchannel_acknowledgment(self, text: str, language: str = "en") -> str:
        """Prefix long lookups with natural conversational acknowledgments."""
        if language.startswith("hi"):
            prefix = "जी बिल्कुल, "
        elif language.startswith("ar"):
            prefix = "حسناً بكل تأكيد، "
        elif language.startswith("de"):
            prefix = "Ja, natürlich, "
        else:
            prefix = "Sure thing, "

        # Only prepend if text doesn't already start with an acknowledgment
        lower = text.lower().strip()
        if not any(lower.startswith(w) for w in ["sure", "yes", "ji", "haan", "greetings", "hello", "namaste"]):
            return prefix + text
        return text

    def split_into_spoken_cadence(self, text: str, max_words_per_group: int = 18) -> List[str]:
        """Split complex text into ear-friendly sentence groups for telephony delivery."""
        # Split on sentence boundaries
        sentences = re.split(r"(?<=[.!?।])\s+", text)
        result = []
        for s in sentences:
            s = s.strip()
            if not s:
                continue
            words = s.split()
            if len(words) <= max_words_per_group:
                result.append(s)
            else:
                # Break on commas or conjunctions
                sub_parts = re.split(r"(?<=[,;—])\s+", s)
                current = ""
                for part in sub_parts:
                    if len((current + " " + part).split()) <= max_words_per_group:
                        current = (current + " " + part).strip()
                    else:
                        if current:
                            result.append(current)
                        current = part
                if current:
                    result.append(current)
        return result or [text]

    def sanitize_for_tts(
        self,
        text: str,
        language: str = "en",
        add_backchannel: bool = False,
    ) -> str:
        """Master pipeline: clean citations, normalize numbers, and apply lexicon."""
        # 1. Strip citations and technical tags
        cleaned = self.strip_citations(text)
        # 2. Translate numerals and currency
        cleaned = self.normalize_numerals(cleaned, language=language)
        # 3. Apply pronunciation lexicon
        cleaned = self.apply_lexicon(cleaned, language=language)
        # 4. Optional conversational backchannel
        if add_backchannel:
            cleaned = self.add_backchannel_acknowledgment(cleaned, language=language)
        return cleaned


# Global singleton instance
speech_sanitizer = SpeechSanitizer()

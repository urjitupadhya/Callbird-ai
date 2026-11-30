"""Voice Registry & Provider Catalog for Callbird AI.

Manages dynamic voice configuration, provider mappings (Sarvam Bulbul V3, ElevenLabs, Cartesia),
telephony output format negotiation (8kHz μ-law / 24kHz HD PCM), compliance consent references,
and automatic fallback chains during provider outages.
"""

from __future__ import annotations

import json
import logging
import os
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

REGISTRY_DEFAULT_PATH = Path(__file__).parent / "voices.json"


@dataclass
class VoiceRecord:
    id: str
    name: str
    provider: str  # "sarvam", "elevenlabs", "cartesia", "mock"
    provider_voice_id: str
    languages: List[str]
    primary_language: str
    gender: str
    role: str
    sample_rate: int = 8000
    telephony_format: str = "mulaw_8000"
    studio_format: str = "pcm_24000"
    consent_ref: str = "UNVERIFIED"
    status: str = "active"
    fallback_voice_id: str = "rachel"
    traits: List[str] = field(default_factory=list)
    badge: str = "★ 5.0"
    speed: float = 1.0
    stability: float = 0.8
    similarity_boost: float = 0.85
    pitch: float = 1.0
    rate: float = 1.0
    avatar_emoji: str = "🎙️"
    theme_color: str = "#10b981"
    theme_bg: str = "rgba(16, 185, 129, 0.12)"
    theme_border: str = "rgba(16, 185, 129, 0.3)"
    avatar_bg: str = "linear-gradient(135deg, #047857 0%, #10b981 100%)"
    category: str = "Customer Support"
    category_icon: str = "🎧"
    recommended: str = "General Assistance"
    sample_text: str = "Hello! Welcome to Callbird AI."
    sample_hinglish: str = "Hello! Welcome to Callbird AI."

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class VoiceRegistry:
    """Registry maintaining dynamic voice assets, licenses, and telephony presets."""

    def __init__(self, json_path: Optional[Path] = None) -> None:
        self._path = json_path or REGISTRY_DEFAULT_PATH
        self._voices: Dict[str, VoiceRecord] = {}
        self._language_defaults: Dict[str, str] = {
            "hi": "priya",
            "hi-IN": "priya",
            "ta": "kavya",
            "ta-IN": "kavya",
            "en": "rachel",
            "en-US": "rachel",
            "en-IN": "maya",
            "ar": "tariq",
            "ar-SA": "tariq",
            "de": "hans",
            "de-DE": "hans",
            "es": "mateo",
            "es-ES": "mateo",
        }
        self.reload()

    def reload(self) -> None:
        """Load or reload voices from registry JSON."""
        if not self._path.exists():
            logger.warning("Voice registry file %s not found. Using empty registry.", self._path)
            return

        try:
            with open(self._path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self._voices.clear()
            valid_fields = {f.name for f in fields(VoiceRecord)}
            for item in data:
                filtered = {k: v for k, v in item.items() if k in valid_fields}
                record = VoiceRecord(**filtered)
                self._voices[record.id] = record
            logger.info("Loaded %d voices into VoiceRegistry from %s", len(self._voices), self._path)
        except Exception as e:
            logger.error("Failed to load voice registry: %s", e)

    def get_voice(self, voice_id: str) -> Optional[VoiceRecord]:
        """Fetch voice record by ID with fallback support."""
        return self._voices.get(voice_id)

    def get_fallback_voice(self, voice_id: str) -> VoiceRecord:
        """Get fallback voice for a given voice ID if primary provider fails."""
        primary = self._voices.get(voice_id)
        if primary and primary.fallback_voice_id in self._voices:
            fallback = self._voices[primary.fallback_voice_id]
            if fallback.status == "active":
                return fallback
        # Global failsafe fallback
        return self._voices.get("rachel") or next(iter(self._voices.values()))

    def get_default_voice_for_language(self, language_code: str) -> VoiceRecord:
        """Find the default active voice for a given ISO language/locale code."""
        code = language_code.lower().replace("_", "-")
        # 1. Exact match
        if code in self._language_defaults and self._language_defaults[code] in self._voices:
            return self._voices[self._language_defaults[code]]
        # 2. Prefix match (e.g. "hi" from "hi-IN")
        prefix = code.split("-")[0]
        if prefix in self._language_defaults and self._language_defaults[prefix] in self._voices:
            return self._voices[self._language_defaults[prefix]]
        # 3. Search languages list
        for v in self._voices.values():
            if v.status == "active" and any(l.lower().startswith(prefix) for l in v.languages):
                return v
        return self.get_voice("rachel") or next(iter(self._voices.values()))

    def list_voices(
        self,
        provider: Optional[str] = None,
        language: Optional[str] = None,
        role: Optional[str] = None,
        status: str = "active",
    ) -> List[VoiceRecord]:
        """Query voices filtered by provider, language, role, and active status."""
        results = []
        for v in self._voices.values():
            if status and v.status != status:
                continue
            if provider and v.provider.lower() != provider.lower():
                continue
            if role and role != "all" and v.role.lower() != role.lower() and v.category.lower() != role.lower():
                continue
            if language and language != "all":
                lang_clean = language.lower()
                matches_lang = (
                    any(lang_clean in l.lower() for l in v.languages)
                    or lang_clean in v.primary_language.lower()
                )
                if not matches_lang:
                    continue
            results.append(v)
        return results

    def to_catalog_dicts(self) -> List[Dict[str, Any]]:
        """Export registry records formatted for UI consumption and Studio API."""
        catalog = []
        for v in self._voices.values():
            d = v.to_dict()
            # Compatibility aliases for UI cards and studio endpoints
            d["language"] = "Hindi" if "hi-IN" in v.languages else (
                "Tamil" if "ta-IN" in v.languages else (
                    "Arabic" if "ar-SA" in v.languages else (
                        "German" if "de-DE" in v.languages else (
                            "Spanish" if "es-ES" in v.languages else "English"
                        )
                    )
                )
            )
            d["lang_code"] = v.primary_language
            d["flag"] = "🇮🇳" if ("hi-IN" in v.languages or "ta-IN" in v.languages or v.id in ("priya", "aarav", "ananya", "vikram", "kavya", "rohan", "maya")) else (
                "🇦🇪" if v.id == "fatima" or "ar-AE" in v.languages else (
                    "🇸🇦" if "ar-SA" in v.languages or v.id == "tariq" else (
                        "🇩🇪" if "de-DE" in v.languages else (
                            "🇪🇸" if "es-ES" in v.languages else "🇺🇸"
                        )
                    )
                )
            )
            d["accent"] = "Indian / Delhi" if v.id == "priya" else (
                "Indian / Mumbai" if v.id == "aarav" else (
                    "Indian / Bengaluru" if v.id == "ananya" else (
                        "Indian / Delhi Baritone" if v.id == "vikram" else (
                            "Indian / Chennai Tamil" if v.id == "kavya" else (
                                "Indian / Gurgaon Sales" if v.id == "rohan" else (
                                    "Indian English" if v.id == "maya" else (
                                        "Gulf Arabic (Saudi)" if v.id == "tariq" else (
                                            "Gulf & Emirati Arabic" if v.id == "fatima" else (
                                                "German" if v.id == "hans" else (
                                                    "Castilian Spanish" if v.id == "mateo" else "American English"
                                                )
                                            )
                                        )
                                    )
                                )
                            )
                        )
                    )
                )
            )
            d["elevenlabs_id"] = v.provider_voice_id
            d["sample"] = v.sample_text
            catalog.append(d)
        return catalog


# Singleton instance
default_voice_registry = VoiceRegistry()

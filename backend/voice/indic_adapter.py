"""Indic & Multilingual Adapter Compatibility Bridge.

Maintains backward-compatibility with IndicAdapter callers while integrating with
the unified MultilingualAdapter for Arabic, German, Hindi, and English.
"""

from __future__ import annotations

from typing import Any, Dict
from voice.multilingual_adapter import (
    ScriptType,
    MultilingualAnalysis as IndicAnalysis,
    MultilingualAdapter,
    multilingual_adapter,
)


class IndicAdapter(MultilingualAdapter):
    """Subclass of MultilingualAdapter for backward compatibility."""
    pass


# Global singleton instances
indic_adapter = multilingual_adapter

__all__ = [
    "ScriptType",
    "IndicAnalysis",
    "IndicAdapter",
    "indic_adapter",
]

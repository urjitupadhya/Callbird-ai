"""Unit tests for Indic & Multilingual normalization adapter."""

import pytest
from voice.indic_adapter import (
    IndicAdapter,
    ScriptType,
)


def test_devanagari_script_detection():
    adapter = IndicAdapter()
    text = "कृपया मुझे अपोलो-99 के टायर प्रेशर के बारे में बताएं।"
    analysis = adapter.normalize(text)

    assert analysis.detected_script == ScriptType.DEVANAGARI
    assert analysis.primary_language == "hi"
    assert analysis.is_hinglish is False


def test_hinglish_code_switching_detection():
    adapter = IndicAdapter()
    text = "My appointment ko Friday afternoon shift karna hai please. APT-8801 hai number."
    analysis = adapter.normalize(text)

    assert analysis.primary_language == "hi"
    assert analysis.is_hinglish is True
    assert analysis.extracted_entities.get("appointment_id") == "APT-8801"
    assert analysis.extracted_entities.get("preferred_day") == "friday"


def test_devanagari_number_normalization():
    adapter = IndicAdapter()
    text = "गाड़ी का बिल ५०० डॉलर आया है"  # Devanagari numerals ५००
    analysis = adapter.normalize(text)

    assert "500" in analysis.normalized_text


def test_language_constraint_generation():
    adapter = IndicAdapter()
    hindi_analysis = adapter.normalize("नमस्ते, मुझे अपॉइंटमेंट बदलना है")
    prompt = adapter.generate_reply_language_prompt(hindi_analysis)

    assert "Devanagari Hindi" in prompt
    assert "Do NOT switch to English" in prompt

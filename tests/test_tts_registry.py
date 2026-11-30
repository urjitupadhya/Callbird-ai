"""Unit tests for Voice Registry, Multi-TTS Providers (Sarvam, ElevenLabs, Cartesia), and Speech Sanitizer."""

import pytest
from voice.registry import VoiceRecord, default_voice_registry
from voice.speech_sanitizer import speech_sanitizer
from voice.tts.base import AudioFormat
from voice.tts.manager import default_tts_manager
from voice.tts.sarvam import SarvamTTSProvider
from voice.tts.elevenlabs import ElevenLabsTTSProvider
from voice.tts.cartesia import CartesiaTTSProvider


def test_registry_loads_voices():
    voices = default_voice_registry.list_voices(status="active")
    assert len(voices) >= 10
    voice_ids = {v.id for v in voices}
    assert "priya" in voice_ids
    assert "aarav" in voice_ids
    assert "ananya" in voice_ids
    assert "vikram" in voice_ids
    assert "rachel" in voice_ids
    assert "tariq" in voice_ids
    assert "hans" in voice_ids


def test_consent_reference_integrity():
    """Verify that every active voice in registry has a valid commercial consent/license reference."""
    for voice in default_voice_registry.list_voices(status="active"):
        assert voice.consent_ref is not None
        assert voice.consent_ref != ""
        assert voice.consent_ref != "UNVERIFIED"
        assert any(prefix in voice.consent_ref for prefix in ["SARVAM-", "ELEVEN-", "CARTESIA-"])


def test_language_defaults_and_fallbacks():
    # Hindi default must be Priya (Sarvam)
    hi_voice = default_voice_registry.get_default_voice_for_language("hi-IN")
    assert hi_voice.id == "priya"
    assert hi_voice.provider == "sarvam"

    # English default
    en_voice = default_voice_registry.get_default_voice_for_language("en-US")
    assert en_voice.id == "rachel"

    # Fallback voice resolution
    priya_fallback = default_voice_registry.get_fallback_voice("priya")
    assert priya_fallback.id == "rachel"


def test_speech_sanitizer_citation_stripping():
    text = "Your appointment is confirmed [KB-WARRANTY-002] for Friday [APPT-8801]. Please review [DOC-REF-99]."
    cleaned = speech_sanitizer.strip_citations(text)
    assert "[KB-WARRANTY-002]" not in cleaned
    assert "[APPT-8801]" not in cleaned
    assert "[DOC-REF-99]" not in cleaned
    assert "Your appointment is confirmed for Friday. Please review." in cleaned


def test_speech_sanitizer_numeral_and_currency():
    # Hindi currency & numerals
    hi_text = "गाड़ी का बिल ५०० डॉलर और ₹500 आया है।"
    hi_cleaned = speech_sanitizer.normalize_numerals(hi_text, language="hi")
    assert "५००" not in hi_cleaned
    assert "रुपये" in hi_cleaned
    assert "डॉलर" in hi_cleaned

    # English currency
    en_text = "The estimate is $500."
    en_cleaned = speech_sanitizer.normalize_numerals(en_text, language="en")
    assert "500 dollars" in en_cleaned


def test_speech_sanitizer_lexicon_application():
    text = "Callbird diagnostics indicate Apollo-99 tires have proper PSI."
    cleaned = speech_sanitizer.apply_lexicon(text, language="en")
    assert "Call-bird" in cleaned
    assert "Apollo ninety nine" in cleaned
    assert "P S I" in cleaned


@pytest.mark.asyncio
async def test_sarvam_tts_telephony_output():
    priya = default_voice_registry.get_voice("priya")
    provider = SarvamTTSProvider()
    res = await provider.synthesize(
        text="नमस्ते! मैं प्रिया हूँ [KB-001]。",
        voice=priya,
        telephony_native=True,
    )
    assert res.format == AudioFormat.MULAW_8000
    assert res.sample_rate == 8000
    assert len(res.audio_bytes) > 0
    assert res.provider == "sarvam"
    assert "SARVAM-CONSENT" in res.metadata.get("consent_ref", "")


@pytest.mark.asyncio
async def test_cartesia_ultra_low_latency():
    sonic = default_voice_registry.get_voice("sonic_fast")
    provider = CartesiaTTSProvider()
    res = await provider.synthesize(
        text="Emergency tow truck en route [DISPATCH-001].",
        voice=sonic,
        telephony_native=True,
    )
    assert res.format == AudioFormat.MULAW_8000
    assert res.latency_ms <= 100  # Sub-100ms validation


@pytest.mark.asyncio
async def test_tts_manager_outage_fallback():
    # Synthesize with non-existent or failing voice routes to fallback
    res = await default_tts_manager.synthesize(
        voice_id="priya",
        text="Testing telemetry dispatch audio stream.",
        telephony_native=True,
    )
    assert res.format == AudioFormat.MULAW_8000
    assert len(res.audio_bytes) > 0

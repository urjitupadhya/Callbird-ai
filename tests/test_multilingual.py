"""Unit tests for Multilingual Engine: Arabic, German, and Hindi."""

import pytest
from voice.multilingual_adapter import (
    MultilingualAdapter,
    ScriptType,
    LanguageCode,
    multilingual_adapter,
)
from agent.nodes.triage import triage_node
from agent.state import WorkflowState


class TestArabicSupport:
    """Test suite for Arabic language detection, numeral normalization, and entities."""

    def test_arabic_script_detection(self):
        adapter = MultilingualAdapter()
        text = "السلام عليكم، أريد الاستفسار عن ضغط إطارات سيارتي"
        analysis = adapter.normalize(text)

        assert analysis.detected_script == ScriptType.ARABIC
        assert analysis.primary_language == "ar"
        assert analysis.is_hinglish is False

    def test_eastern_arabic_numeral_normalization(self):
        adapter = MultilingualAdapter()
        # Eastern Arabic digits: ٥٠٠ = 500
        text = "أريد استرداد مبلغ ٥٠٠ دولار لحسابي"
        analysis = adapter.normalize(text)

        assert "500" in analysis.normalized_text
        assert analysis.primary_language == "ar"

    def test_arabic_number_word_and_entity_extraction(self):
        adapter = MultilingualAdapter()
        text = "يرجى تحويل موعدي رقم APT-8801 إلى يوم الجمعة واسترداد خمسمائة دولار"
        analysis = adapter.normalize(text)

        assert analysis.primary_language == "ar"
        assert analysis.extracted_entities.get("appointment_id") == "APT-8801"
        assert analysis.extracted_entities.get("preferred_day") == "friday"
        assert analysis.extracted_entities.get("inferred_number") == "500"

    def test_arabic_language_constraint_prompt(self):
        adapter = MultilingualAdapter()
        analysis = adapter.normalize("أحتاج المساعدة في تغيير الموعد")
        prompt = adapter.generate_reply_language_prompt(analysis)

        assert "Arabic" in prompt
        assert "Do NOT switch to English" in prompt

    def test_arabic_triage_node_classification(self):
        state = WorkflowState(
            ticket_id="TKT-AR-001",
            customer_id="C-1042",
            channel="voice",
            input_text="أريد استرداد مبلغ 500 دولار من فضلك",
        )
        result = triage_node(state)
        assert result["language"] == "ar"
        assert result["intent"] == "refund_request"
        assert result["escalated"] is False


class TestGermanSupport:
    """Test suite for German language detection and entities."""

    def test_german_language_detection(self):
        adapter = MultilingualAdapter()
        text = "Ich möchte meinen Termin auf Freitag verschieben."
        analysis = adapter.normalize(text)

        assert analysis.primary_language == "de"
        assert analysis.detected_script == ScriptType.LATIN

    def test_german_entity_extraction(self):
        adapter = MultilingualAdapter()
        text = "Bitte erstatten Sie mir fünfhundert Euro für Termin APT-8801 am Freitag."
        analysis = adapter.normalize(text)

        assert analysis.primary_language == "de"
        assert analysis.extracted_entities.get("appointment_id") == "APT-8801"
        assert analysis.extracted_entities.get("preferred_day") == "friday"
        assert analysis.extracted_entities.get("inferred_number") == "500"

    def test_german_language_constraint_prompt(self):
        adapter = MultilingualAdapter()
        analysis = adapter.normalize("Guten Tag, wie ist der Reifendruck?")
        prompt = adapter.generate_reply_language_prompt(analysis)

        assert "German" in prompt
        assert "Sie/Ihnen" in prompt

    def test_german_triage_node_classification(self):
        state = WorkflowState(
            ticket_id="TKT-DE-001",
            customer_id="C-1042",
            channel="text",
            input_text="Was ist der korrekte Reifendruck für mein Auto?",
        )
        result = triage_node(state)
        assert result["language"] == "de"
        assert result["intent"] == "knowledge_lookup"


class TestHindiSupport:
    """Test suite for Hindi and Hinglish support."""

    def test_hindi_devanagari_flow(self):
        adapter = MultilingualAdapter()
        text = "नमस्ते, मेरा अपॉइंटमेंट APT-8801 शुक्रवार को शिफ्ट कर दो और पाँच सौ डॉलर का रिफंड दे दो।"
        analysis = adapter.normalize(text)

        assert analysis.primary_language == "hi"
        assert analysis.detected_script in (ScriptType.DEVANAGARI, ScriptType.MIXED_HINGLISH)
        assert analysis.extracted_entities.get("appointment_id") == "APT-8801"
        assert analysis.extracted_entities.get("preferred_day") == "friday"
        assert analysis.extracted_entities.get("inferred_number") == "500"

    def test_hinglish_code_switching_flow(self):
        adapter = MultilingualAdapter()
        text = "Bhai mera appointment Friday ko shift karna hai and 500 refund kardo"
        analysis = adapter.normalize(text)

        assert analysis.primary_language == "hi"
        assert analysis.is_hinglish is True
        assert analysis.extracted_entities.get("preferred_day") == "friday"

    def test_hindi_triage_node_classification(self):
        state = WorkflowState(
            ticket_id="TKT-HI-001",
            customer_id="C-1042",
            channel="voice",
            input_text="गाड़ी का 500 डॉलर का रिफंड चाहिए",
        )
        result = triage_node(state)
        assert result["language"] == "hi"
        assert result["intent"] == "refund_request"

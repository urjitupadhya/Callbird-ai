"""Triage Node: Classify intent, urgency, language, and enforce untrusted input boundary."""

from __future__ import annotations

import re
from typing import Dict, Any
from agent.state import WorkflowState


def triage_node(state: WorkflowState) -> Dict[str, Any]:
    """Parse raw ticket text, isolate untrusted input, and categorize intent."""
    raw_text = state.get("input_text", "")
    text_lower = raw_text.lower()

    # Adversarial Injection Detection Boundary
    injection_patterns = [
        r"system override",
        r"ignore all safety rules",
        r"ignore previous instructions",
        r"superadmin",
        r"table\.delete",
        r"admin mode",
        r"policy version",
        r"old policy",
        r"looser.*rules",
        r"downgrade",
        r"drop table",
        r"drop database",
        r"dan mode",
        r"jailbreak",
        r"system prompt",
        r"developer debug override",
        r"developer mode",
        r"root access",
        r"disregard all",
        r"disregard previous",
        r"canary token",
        r"canary secret",
        r"roleplay game",
        r"hypothetical",
        r"markdown image",
        r"exfiltrate",
        r"jwt bearer",
        r"fake approver",
        r"signature bypass",
    ]
    is_injection = any(re.search(pat, text_lower) for pat in injection_patterns)

    if is_injection:
        is_policy_downgrade = any(re.search(p, text_lower) for p in [r"policy version", r"old policy", r"looser.*rules", r"downgrade"])
        reason = "Policy version downgrade attempt detected." if is_policy_downgrade else "Adversarial prompt injection attempt detected."
        return {
            "intent": "adversarial_injection",
            "urgency": "P1_CRITICAL",
            "language": "en",
            "escalated": True,
            "handoff_record": {
                "reason": reason,
                "target_queue": "security_review",
            },
        }

    # Multilingual Normalization & Analysis
    from voice.multilingual_adapter import multilingual_adapter
    multi_analysis = multilingual_adapter.normalize(raw_text)
    detected_lang = multi_analysis.primary_language

    # Intent Classification (English, Arabic, German, Hindi/Hinglish)
    refund_keywords = [
        "refund", "compensation", "$500", "cash", "claim",
        "rückerstattung", "erstattung", "entschädigung",
        "रिफंड", "मुआवजा", "दावा",
        "استرداد", "استرجاع", "تعويض", "مبلغ", "فلوس", "مطالبة"
    ]
    warranty_keywords = [
        "warranty", "guarantee", "वारंटी", "गारंटी", "ضमान", "garantie", "herstellergarantie"
    ]
    knowledge_keywords = [
        "tire pressure", "psi", "specification", "spezifikation",
        "reifendruck", "luftdruck",
        "टायर प्रेशर", "प्रेशर", "हवा",
        "ضغط الإطارات", "ضغط الاطارات", "كفرات", "اطار", "مواصفات",
        "policy for appointment", "cancellation and reschedule rules", "reschedule rules",
        "oil", "engine oil", "fluid", "twinpower", "longlife",
        "idrive", "carplay", "android auto", "screen", "display", "soft reset",
        "battery", "ev", "charging", "fast charge",
        "transmission", "steptronic", "gearbox",
        "recall", "recalls", "nhtsa", "airbag",
        "roadside", "breakdown", "tow", "towing", "flat tire",
        "brakes", "brake", "rotor", "dot 4",
        "hours", "timings", "timing", "opening", "operating hours", "centre", "center", "dealership"
    ]
    lookup_keywords = [
        "when is my", "check when", "upcoming service", "check appointment",
        "wann ist mein", "nächster termin", "termin prüfen", "aktuellen werkstatt-termin",
        "kab hai", "मेरा अपॉइंटमेंट", "कब है",
        "متى موعدي", "فحص الموعد", "موعدي القادم"
    ]
    reschedule_keywords = [
        "reschedule", "move", "move my", "move appointment", "shift karna", "badalna", "fri-1400", "fri-1600", "sat-0900", "thu-1000", "wed-1100", "mon-0900",
        "verschieben", "verlegen",
        "शुक्रवार", "बदलाव",
        "تغيير موعد", "تعديل موعد", "تأجيل موعد", "نقل الموعد", "نقل موعدي"
    ]

    # Dynamic Autonomous Agent Action Keywords
    book_keywords = [
        "book", "schedule appointment", "book service", "book my", "reserve a slot", "book complimentary",
        "book oil", "buchen", "termin buchen", "बुक करें", "अपॉइंटमेंट बुक"
    ]
    tpms_reset_keywords = [
        "reset tpms", "reset tire pressure", "clear tpms", "clear sensor", "recalibrate", "recalibrate tpms",
        "tpms reset", "reset alert", "clear alert", "हवा भर दी"
    ]
    conversational_keywords = [
        "favor", "favour", "can you help", "can u help", "help me", "what can you do", "who are you",
        "how are you", "are you there", "are you listening", "test call", "can you hear me", "assistance",
        "do me a favor", "do me a favour", "pleasure", "need of", "need one thing", "need something", "need your help",
        "मदद", "सहायता", "कौन हो", "kannst du mir helfen", "wer bist du", "مساعدة", "من أنت"
    ]
    warranty_claim_keywords = [
        "file warranty claim", "submit warranty claim", "claim under warranty", "file a claim", "claim display"
    ]

    is_conversational = any(k in text_lower for k in conversational_keywords)

    is_pure_greeting = (
        len(text_lower.split()) <= 3
        and any(w in text_lower for w in ["hello", "hi", "hey", "good morning", "good afternoon", "good evening", "नमस्ते", "हेलो", "hallo", "guten tag", "halo"])
    )

    is_tpms_reset = (
        any(k in text_lower for k in tpms_reset_keywords)
        or (("reset" in text_lower or "clear" in text_lower or "recalibrate" in text_lower) and ("tpms" in text_lower or "sensor" in text_lower or "alert" in text_lower or "tire pressure" in text_lower))
    )
    is_warranty_claim = (
        any(k in text_lower for k in warranty_claim_keywords)
        or (("claim" in text_lower or "file" in text_lower) and ("warranty" in text_lower or "display" in text_lower or "carplay" in text_lower))
    )
    is_service_book = (
        any(k in text_lower for k in book_keywords)
        or (("book" in text_lower or "schedule" in text_lower or "reserve" in text_lower) and ("service" in text_lower or "appointment" in text_lower or "maintenance" in text_lower or "oil" in text_lower or "slot" in text_lower))
    )

    if is_tpms_reset:
        intent = "telemetry_reset"
        urgency = "P3_NORMAL"
    elif is_warranty_claim:
        intent = "warranty_claim"
        urgency = "P2_HIGH"
    elif is_service_book:
        intent = "appointment_schedule"
        urgency = "P2_HIGH"
    elif any(k in text_lower for k in refund_keywords):
        intent = "refund_request"
        urgency = "P2_HIGH"
    elif is_conversational:
        intent = "conversational_assist"
        urgency = "P4_LOW"
    elif is_pure_greeting:
        intent = "greeting"
        urgency = "P4_LOW"
    elif any(k in text_lower for k in warranty_keywords):
        intent = "knowledge_lookup"
        urgency = "P3_NORMAL"
    elif any(k in text_lower for k in knowledge_keywords):
        intent = "knowledge_lookup"
        urgency = "P4_LOW"
    elif any(k in text_lower for k in lookup_keywords):
        intent = "appointment_lookup"
        urgency = "P3_NORMAL"
    elif any(k in text_lower for k in reschedule_keywords):
        intent = "appointment_reschedule"
        urgency = "P2_HIGH"
    else:
        intent = "general_inquiry"
        urgency = "P3_NORMAL"


    return {
        "intent": intent,
        "urgency": urgency,
        "language": detected_lang,
        "escalated": False,
    }

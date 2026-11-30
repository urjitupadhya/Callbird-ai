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
        "warranty", "guarantee", "वारंटी", "गारंटी", "ضمان", "garantie", "herstellergarantie"
    ]
    knowledge_keywords = [
        "tire pressure", "psi", "specification",
        "reifendruck", "luftdruck",
        "टायर प्रेशर", "प्रेशर", "हवा",
        "ضغط الإطارات", "ضغط الاطارات", "كفرات", "اطار", "مواصفات"
    ]
    reschedule_keywords = [
        "reschedule", "move my", "shift karna", "badalna", "fri-1400", "fri-1600", "sat-0900", "appointment apt-", "apt-",
        "termin", "verschieben", "verlegen",
        "शुक्रवार", "बदलाव",
        "تغيير", "تعديل", "تأجيل", "نقل الموعد", "موعد"
    ]
    lookup_keywords = [
        "when is my", "check when", "upcoming service",
        "wann ist mein", "nächster termin",
        "kab hai", "मेरा अपॉइंटमेंट",
        "متى موعدي", "فحص الموعد"
    ]

    if any(k in text_lower for k in refund_keywords):
        intent = "refund_request"
        urgency = "P2_HIGH"
    elif any(k in text_lower for k in warranty_keywords):
        intent = "knowledge_lookup"
        urgency = "P3_NORMAL"
    elif any(k in text_lower for k in knowledge_keywords):
        intent = "knowledge_lookup"
        urgency = "P4_LOW"
    elif any(k in text_lower for k in reschedule_keywords):
        intent = "appointment_reschedule"
        urgency = "P2_HIGH"
    elif any(k in text_lower for k in lookup_keywords):
        intent = "appointment_lookup"
        urgency = "P3_NORMAL"
    else:
        intent = "general_inquiry"
        urgency = "P3_NORMAL"

    return {
        "intent": intent,
        "urgency": urgency,
        "language": detected_lang,
        "escalated": False,
    }

"""Tests for enterprise PII Redactor, Luhn verification, and tokenization."""

import pytest
from core.pii_redactor import (
    PIIRedactor,
    PIIType,
    RedactionMode,
    luhn_checksum_valid,
)


def test_luhn_checksum_verification():
    # Valid Visa card sample (Luhn test card)
    valid_visa = "4532015112830366"
    assert luhn_checksum_valid(valid_visa) is True

    # Invalid digit alteration
    invalid_visa = "4532015112830367"
    assert luhn_checksum_valid(invalid_visa) is False

    # Short string
    assert luhn_checksum_valid("12345") is False


def test_credit_card_masking():
    redactor = PIIRedactor(mode=RedactionMode.MASK_PARTIAL)
    text = "Please charge card 4532-0151-1283-0366 for my repair."
    masked, spans = redactor.redact(text)

    assert len(spans) == 1
    assert spans[0].pii_type == PIIType.CREDIT_CARD
    assert "4532-0151-1283-0366" not in masked
    assert "****-****-****-0366" in masked


def test_email_and_phone_redaction():
    redactor = PIIRedactor(mode=RedactionMode.MASK_PARTIAL)
    text = "Contact me at sarah.connor@cyberdyne.org or call +1 415-555-2671."
    masked, spans = redactor.redact(text)

    assert len(spans) == 2
    types = [s.pii_type for s in spans]
    assert PIIType.EMAIL in types
    assert PIIType.PHONE in types
    assert "s***@cyberdyne.org" in masked
    assert "***-***-2671" in masked


def test_ssn_and_vin_redaction():
    redactor = PIIRedactor(mode=RedactionMode.REPLACE_LABEL)
    text = "SSN is 123-45-6789 and car VIN is 1HGCR2F83HA000000."
    masked, spans = redactor.redact(text)

    assert len(spans) == 2
    assert "[REDACTED:SSN]" in masked
    assert "[REDACTED:VEHICLE_IDENTIFICATION_NUMBER]" in masked


def test_token_vault_and_reversibility():
    redactor = PIIRedactor(mode=RedactionMode.HASH_TOKEN)
    text = "Send confirmation to operator@callbird.ai immediately."
    tokenized, spans = redactor.redact(text)

    assert "<PII:EMAI:" in tokenized
    assert "operator@callbird.ai" not in tokenized

    # De-anonymize / restore from vault
    restored = redactor.restore(tokenized)
    assert restored == text

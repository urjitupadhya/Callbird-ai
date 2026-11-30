"""Tests for FastAPI gateway endpoints, approvals, and kill-switch."""

import pytest
from fastapi.testclient import TestClient
from api.app import app


@pytest.fixture
def client():
    return TestClient(app)


def test_health_endpoint(client):
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert data["audit_chain_valid"] is True


def test_knowledge_ticket_resolves_without_approval(client):
    res = client.post(
        "/api/v1/tickets",
        json={"input_text": "What is the cold tire pressure for Apollo-99?"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "RESOLVED"
    assert "32 PSI" in data["final_reply"]
    assert len(data["audit_refs"]) == 0  # Read-only query, no writes executed


def test_reschedule_ticket_pauses_for_approval_and_resumes(client):
    # 1. Submit ticket requiring approval
    res = client.post(
        "/api/v1/tickets",
        json={"input_text": "Please move my appointment APT-8801 to Friday FRI-1400."},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "AWAITING_APPROVAL"
    approval_id = data["approval_id"]

    # 2. Check pending approvals list
    list_res = client.get("/api/v1/approvals")
    assert list_res.status_code == 200
    approvals = list_res.json()
    assert any(a["approval_id"] == approval_id for a in approvals)

    # 3. Operator approves the action
    decision_res = client.post(
        f"/api/v1/approvals/{approval_id}/decide",
        json={"decision": "accept", "operator_id": "operator-test-01"},
    )
    assert decision_res.status_code == 200
    decision_data = decision_res.json()
    assert decision_data["status"] == "RESOLVED"
    assert decision_data["writes_executed"] == 1
    assert "FRI-1400" in decision_data["final_reply"]


def test_kill_switch_blocks_execution(client):
    # Activate kill switch
    ks_res = client.post(
        "/api/v1/kill-switch",
        json={"active": True, "reason": "Security Drill", "operator_id": "admin"},
    )
    assert ks_res.status_code == 200

    # Attempting to submit a ticket must fail with 503
    ticket_res = client.post(
        "/api/v1/tickets",
        json={"input_text": "Can you check my appointment?"},
    )
    assert ticket_res.status_code == 503
    assert "GLOBAL KILL SWITCH ENGAGED" in ticket_res.json()["detail"]

    # Deactivate kill switch
    client.post(
        "/api/v1/kill-switch",
        json={"active": False, "reason": "Drill ended", "operator_id": "admin"},
    )


def test_studio_config_and_publish(client):
    # Fetch active studio config
    res = client.get("/api/v1/studio/config")
    assert res.status_code == 200
    cfg = res.json()
    assert "style_guardrails" in cfg
    assert "greeting" in cfg

    # Update and publish studio guardrails
    update_res = client.post(
        "/api/v1/studio/config",
        json={"greeting": "Welcome to Apollo Support. How may I direct your call?"},
    )
    assert update_res.status_code == 200
    assert update_res.json()["status"] == "published"
    assert update_res.json()["config"]["greeting"] == "Welcome to Apollo Support. How may I direct your call?"


def test_studio_post_call_extraction(client):
    res = client.post(
        "/api/v1/studio/extract",
        json={"transcript": "Customer wanted to reschedule brake inspection."},
    )
    assert res.status_code == 200
    data = res.json()
    assert "call_summary" in data
    assert "customer_sentiment" in data
    assert "sha256_audit_ref" in data


def test_voice_catalog_and_providers_endpoints(client):
    # Test catalog from registry
    res = client.get("/api/v1/voice/voices")
    assert res.status_code == 200
    voices = res.json()
    assert len(voices) >= 10
    voice_ids = {v["id"] for v in voices}
    assert "priya" in voice_ids
    assert "aarav" in voice_ids

    # Test providers
    prov_res = client.get("/api/v1/voice/providers")
    assert prov_res.status_code == 200
    prov_data = prov_res.json()
    assert len(prov_data["providers"]) == 3
    provider_ids = {p["id"] for p in prov_data["providers"]}
    assert "sarvam" in provider_ids
    assert "elevenlabs" in provider_ids
    assert "cartesia" in provider_ids


def test_voice_telephony_synthesize_endpoint(client):
    res = client.post(
        "/api/v1/voice/synthesize",
        json={
            "voice_id": "priya",
            "text": "नमस्ते, आपका अपॉइंटमेंट कल 2 बजे तय हो गया है [KB-001]。",
            "telephony_native": True,
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["voice_id"] == "priya"
    assert data["format"] == "mulaw_8000"
    assert data["sample_rate"] == 8000
    assert len(data["audio_base64"]) > 0
    assert "SARVAM-CONSENT" in data["consent_ref"]



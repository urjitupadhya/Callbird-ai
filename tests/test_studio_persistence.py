"""Tests for durable Studio persistence, hardened auth, Contacts, Call Logs, and Dashboard stats."""

import os
import tempfile
import pytest
from fastapi.testclient import TestClient

# Isolate SQLite test DB before importing app/store
os.environ["CALLBIRD_STUDIO_DB"] = os.path.join(tempfile.gettempdir(), "pytest_callbird_studio.db")
if os.path.exists(os.environ["CALLBIRD_STUDIO_DB"]):
    os.remove(os.environ["CALLBIRD_STUDIO_DB"])

from api.app import app


@pytest.fixture
def client():
    return TestClient(app)


def test_otp_auth_flow_rejects_invalid_and_issues_session(client):
    send_res = client.post("/api/v1/auth/send_otp", json={"phone_number": "+91 98765 43210"})
    assert send_res.status_code == 200
    otp = send_res.json()["debug_otp"]

    # Wrong OTP must return 401
    bad_res = client.post("/api/v1/auth/verify_otp", json={"phone_number": "+91 98765 43210", "otp": "000000"})
    assert bad_res.status_code == 401

    # Valid OTP returns token and user session
    good_res = client.post("/api/v1/auth/verify_otp", json={"phone_number": "+91 98765 43210", "otp": otp})
    assert good_res.status_code == 200
    token = good_res.json()["token"]
    assert token.startswith("cb_sess_")

    # /auth/me succeeds with token and fails after logout
    me_res = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_res.status_code == 200
    assert me_res.json()["authenticated"] is True

    client.post("/api/v1/auth/logout", headers={"Authorization": f"Bearer {token}"})
    me_after = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_after.status_code == 401


def test_contacts_crud_and_csv_export(client):
    initial = client.get("/api/v1/contacts").json()
    assert initial["total"] >= 3

    created = client.post(
        "/api/v1/contacts",
        json={"name": "Priya Nair", "phone": "+91 98111 22222", "company": "Tata Fleet", "voice_id": "priya"},
    )
    assert created.status_code == 200
    cid = created.json()["contact"]["id"]

    filtered = client.get("/api/v1/contacts?q=Priya%20Nair").json()
    assert any(c["id"] == cid for c in filtered["contacts"])

    csv_res = client.get("/api/v1/contacts/export")
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]
    assert "Priya Nair" in csv_res.text

    del_res = client.delete(f"/api/v1/contacts/{cid}")
    assert del_res.status_code == 200


def test_call_logs_persistence_export_and_dashboard_stats(client):
    created = client.post(
        "/api/v1/call-logs",
        json={
            "caller_name": "Vikram Singh",
            "phone": "+91 99000 11111",
            "status": "Connected",
            "voice_id": "priya",
            "voice_name": "Priya",
            "user_msg": "Check my battery warranty",
            "agent_reply": "Active through 2026 [KB-104]",
        },
    )
    assert created.status_code == 200

    logs_res = client.get("/api/v1/call-logs?status=Connected").json()
    assert any(r["caller_name"] == "Vikram Singh" for r in logs_res["logs"])

    csv_res = client.get("/api/v1/call-logs/export")
    assert csv_res.status_code == 200
    assert "Vikram Singh" in csv_res.text

    stats = client.get("/api/v1/dashboard/stats")
    assert stats.status_code == 200
    data = stats.json()
    assert data["total_calls"] >= 5
    assert len(data["departments"]) == 4


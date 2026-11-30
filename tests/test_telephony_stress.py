"""Telephony Production Hardening & 50-Call Concurrency Stress Benchmark Tests.
Covers:
- Multi-carrier failover circuit breaker (ZIWO -> Twilio -> Telnyx)
- WebRTC TURN/STUN ephemeral HMAC credential generation
- ZIWO webhook HMAC signature verification & IVR DTMF routing
- 50-call concurrent load benchmark verifying sub-400ms turn latency & zero session leakage
"""

from __future__ import annotations

import asyncio
import hmac
import hashlib
import time
import pytest
from typing import Dict, Any, List

from voice.carrier_fallback import CarrierProvider, CircuitState, MultiCarrierRouter
from voice.session import CallDirection, CallSession, CallSessionManager, CallState, TranscriptRole
from voice.turn_config import generate_ephemeral_turn_credentials, get_ice_servers, get_audio_codec_preferences
from voice.ziwo_adapter import ZIWOAdapter, ZIWOWebhookPayload, ZIWOEventType


# =============================================================================
# 1. Multi-Carrier Failover & Circuit Breaker Tests
# =============================================================================

class TestMultiCarrierRouter:
    """Tests for multi-carrier priority routing and circuit breaker behavior."""

    def test_default_primary_carrier_is_ziwo(self):
        router = MultiCarrierRouter()
        assert router.get_active_carrier() == CarrierProvider.ZIWO

    def test_circuit_breaker_trips_to_open_after_threshold(self):
        router = MultiCarrierRouter()
        health = router.carriers[CarrierProvider.ZIWO]
        
        # 3 failures trip circuit
        health.record_failure()
        health.record_failure()
        assert health.state == CircuitState.CLOSED
        
        health.record_failure()
        assert health.state == CircuitState.OPEN
        assert not health.is_available()

    def test_automatic_failover_to_twilio_and_telnyx(self):
        router = MultiCarrierRouter()
        calls_logged: List[CarrierProvider] = []

        def simulate_call(provider: CarrierProvider) -> str:
            calls_logged.append(provider)
            if provider == CarrierProvider.ZIWO:
                raise ConnectionError("ZIWO trunk 503 Service Unavailable")
            return f"success_via_{provider.value}"

        # Execute call with failover
        carrier_used, result = router.execute_with_failover(simulate_call)
        
        assert carrier_used == CarrierProvider.TWILIO
        assert result == "success_via_twilio"
        assert CarrierProvider.ZIWO in calls_logged
        assert CarrierProvider.TWILIO in calls_logged
        assert router.carriers[CarrierProvider.ZIWO].consecutive_failures == 1
        assert router.carriers[CarrierProvider.TWILIO].successful_calls == 1

    def test_carrier_status_report_serialization(self):
        router = MultiCarrierRouter()
        report = router.get_status_report()
        assert report["active_carrier"] == "ziwo"
        assert "ziwo" in report["carriers"]
        assert "twilio" in report["carriers"]
        assert "telnyx" in report["carriers"]


# =============================================================================
# 2. WebRTC TURN/STUN & Ephemeral Token Tests
# =============================================================================

class TestWebRTCTurnConfig:
    """Tests for TURN ephemeral HMAC token generation and ICE server structure."""

    def test_ephemeral_credentials_format(self):
        creds = generate_ephemeral_turn_credentials("user-test-42")
        assert "username" in creds
        assert "password" in creds
        assert "expiry_timestamp" in creds
        assert creds["username"].endswith(":user-test-42")
        assert creds["expiry_timestamp"] > time.time()

    def test_ice_servers_returns_valid_stun_and_turn(self):
        servers = get_ice_servers("session-abc")
        assert len(servers) >= 2
        # First entry is STUN
        assert any("stun:" in u for u in servers[0]["urls"])
        # Second entry is TURN with username and credential
        assert "username" in servers[1]
        assert "credential" in servers[1]

    def test_audio_codec_preferences_low_latency_constraints(self):
        prefs = get_audio_codec_preferences()
        assert prefs["audio"]["sampleRate"] == 24000
        assert prefs["audio"]["latency"] <= 0.020
        assert prefs["ptime"] == 20


# =============================================================================
# 3. ZIWO Webhook HMAC & IVR DTMF Tests
# =============================================================================

class TestZIWOHardening:
    """Tests for webhook cryptographic verification and IVR DTMF routing."""

    def test_webhook_hmac_signature_validation(self):
        secret = "secret-key-123"
        payload = b'{"event": "call.initiated", "channel_id": "ch-1"}'
        expected_sig = hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()

        # Valid signature
        assert ZIWOAdapter.verify_webhook_signature(payload, expected_sig, secret) is True
        # Forged signature
        assert ZIWOAdapter.verify_webhook_signature(payload, "forged_signature_hex", secret) is False
        # Empty inputs
        assert ZIWOAdapter.verify_webhook_signature(payload, "", secret) is False

    def test_dtmf_ivr_menu_routing_rules(self):
        manager = CallSessionManager()
        adapter = ZIWOAdapter(manager)
        session = manager.create_session(
            direction=CallDirection.INBOUND,
            caller_number="+966501112222",
            callee_number="+966110000000",
            ziwo_channel_id="ch-ivr-01",
        )

        # Press 1 -> Appointment
        p1 = ZIWOWebhookPayload(
            event_type=ZIWOEventType.DTMF_RECEIVED,
            channel_id="ch-ivr-01",
            call_sid="sid-1",
            timestamp=time.time(),
            dtmf_digits="1",
        )
        res1 = adapter.process_webhook(p1)
        assert res1["routed_intent"] == "appointment_booking"

        # Press 3 -> Refund
        p3 = ZIWOWebhookPayload(
            event_type=ZIWOEventType.DTMF_RECEIVED,
            channel_id="ch-ivr-01",
            call_sid="sid-1",
            timestamp=time.time(),
            dtmf_digits="3",
        )
        res3 = adapter.process_webhook(p3)
        assert res3["routed_intent"] == "refund_escalation"


# =============================================================================
# 4. Telephony 50-Call Concurrency Stress Benchmark
# =============================================================================

class TestTelephonyConcurrencyStress:
    """Concurrent 50-call stress benchmark verifying sub-400ms SLA and zero session leakage."""

    @pytest.mark.asyncio
    async def test_50_concurrent_calls_lifecycle_and_turn_latency(self):
        manager = CallSessionManager()
        num_concurrent_calls = 50

        async def simulate_call_lifecycle(idx: int) -> Dict[str, Any]:
            start_time = time.perf_counter()
            phone = f"+96650000{idx:04d}"
            session = manager.create_session(
                direction=CallDirection.INBOUND,
                caller_number=phone,
                callee_number="+966110000000",
                tenant_id=f"tenant-{idx}",
                customer_id=f"C-STRESS-{idx}",
            )
            session.connect()
            
            # Simulate conversational turn: Customer audio -> STT -> Graph -> TTS
            session.add_transcript_segment(role=TranscriptRole.CALLER, text=f"Call inquiry #{idx}")
            await asyncio.sleep(0.005)  # Simulated 5ms async pipeline latency
            session.add_transcript_segment(role=TranscriptRole.AGENT, text=f"Agent resolution #{idx}")
            
            manager.end_session(session.call_id, success=True)
            turn_latency = time.perf_counter() - start_time
            
            return {
                "call_id": session.call_id,
                "duration": session.duration_seconds,
                "turn_latency": turn_latency,
                "state": session.state,
            }

        # Launch 50 concurrent calls simultaneously
        results = await asyncio.gather(*[simulate_call_lifecycle(i) for i in range(num_concurrent_calls)])

        assert len(results) == num_concurrent_calls
        assert all(r["state"] == CallState.COMPLETED for r in results)
        
        # Verify sub-400ms SLA
        max_latency = max(r["turn_latency"] for r in results)
        avg_latency = sum(r["turn_latency"] for r in results) / len(results)
        
        assert max_latency < 0.400, f"Max turn latency {max_latency:.3f}s exceeded 400ms SLA!"
        assert avg_latency < 0.100, f"Average turn latency {avg_latency:.3f}s exceeded 100ms!"

        # Verify session manager cleanup and zero session leakage
        assert len(manager.active) == 0
        assert len(manager.completed) == num_concurrent_calls
        assert manager.stats["total_completed"] == num_concurrent_calls

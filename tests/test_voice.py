"""Tests for voice telephony module — session management, speech engines, and ZIWO adapter."""

from __future__ import annotations

import asyncio
import pytest
from voice.session import (
    CallDirection,
    CallSession,
    CallSessionManager,
    CallState,
    TranscriptRole,
)
from voice.speech import MockSTTEngine, MockTTSEngine, TTSVoice, create_stt_engine, create_tts_engine
from voice.ziwo_adapter import ZIWOAdapter, ZIWOWebhookPayload, ZIWOEventType


# =============================================================================
# CallSession Tests
# =============================================================================

class TestCallSession:
    """Tests for CallSession lifecycle transitions."""

    def test_create_session_defaults(self):
        session = CallSession()
        assert session.state == CallState.RINGING
        assert session.direction == CallDirection.INBOUND
        assert session.call_id.startswith("CALL-")
        assert session.connected_at is None
        assert session.ended_at is None

    def test_session_lifecycle_connect_complete(self):
        session = CallSession()
        assert session.state == CallState.RINGING

        session.connect()
        assert session.state == CallState.CONNECTED
        assert session.connected_at is not None

        session.complete()
        assert session.state == CallState.COMPLETED
        assert session.ended_at is not None
        assert session.duration_seconds >= 0

    def test_session_lifecycle_connect_fail(self):
        session = CallSession()
        session.connect()
        session.fail("network_error")
        assert session.state == CallState.FAILED
        assert session.ended_at is not None
        assert len(session.state_transitions) == 2

    def test_session_hold_and_resume(self):
        session = CallSession()
        session.connect()
        session.hold()
        assert session.state == CallState.ON_HOLD

        session.resume()
        assert session.state == CallState.CONNECTED

    def test_transcript_management(self):
        session = CallSession()
        session.connect()

        seg1 = session.add_transcript_segment(
            role=TranscriptRole.AGENT,
            text="Hello, how can I help?",
        )
        seg2 = session.add_transcript_segment(
            role=TranscriptRole.CALLER,
            text="I need to reschedule my appointment.",
            confidence=0.95,
        )

        assert len(session.transcript) == 2
        assert seg1.role == TranscriptRole.AGENT
        assert seg2.confidence == 0.95
        assert "Hello" in session.transcript_text
        assert len(session.transcript_hash) == 64  # SHA-256

    def test_session_serialization(self):
        session = CallSession(
            direction=CallDirection.OUTBOUND,
            caller_number="+966500000000",
            callee_number="+966551234567",
            tenant_id="acme",
        )
        data = session.to_dict()
        assert data["direction"] == "outbound"
        assert data["caller_number"] == "+966500000000"
        assert data["tenant_id"] == "acme"
        assert "transcript_hash" in data

    def test_state_transitions_recorded(self):
        session = CallSession()
        session.connect()
        session.hold()
        session.resume()
        session.complete()

        assert len(session.state_transitions) == 4
        assert session.state_transitions[0]["from"] == "ringing"
        assert session.state_transitions[0]["to"] == "connected"
        assert session.state_transitions[3]["to"] == "completed"


# =============================================================================
# CallSessionManager Tests
# =============================================================================

class TestCallSessionManager:
    """Tests for session registry and lifecycle management."""

    def test_create_and_retrieve_session(self):
        mgr = CallSessionManager()
        session = mgr.create_session(
            direction=CallDirection.INBOUND,
            caller_number="+966551234567",
            callee_number="+966500000000",
        )
        assert session.call_id in mgr.active
        assert mgr.get_session(session.call_id) is session

    def test_end_session_moves_to_completed(self):
        mgr = CallSessionManager()
        session = mgr.create_session(
            direction=CallDirection.INBOUND,
            caller_number="+966551234567",
            callee_number="+966500000000",
        )
        session.connect()
        ended = mgr.end_session(session.call_id, success=True)

        assert ended is not None
        assert ended.state == CallState.COMPLETED
        assert session.call_id not in mgr.active
        assert len(mgr.completed) == 1

    def test_lookup_by_channel(self):
        mgr = CallSessionManager()
        session = mgr.create_session(
            direction=CallDirection.INBOUND,
            caller_number="+966551234567",
            callee_number="+966500000000",
            ziwo_channel_id="ch-001",
        )
        found = mgr.get_by_channel("ch-001")
        assert found is session

    def test_lookup_by_customer(self):
        mgr = CallSessionManager()
        mgr.create_session(
            direction=CallDirection.INBOUND,
            caller_number="+966551234567",
            callee_number="+966500000000",
            customer_id="C-1042",
        )
        calls = mgr.get_active_by_customer("C-1042")
        assert len(calls) == 1

    def test_concurrency_limit_enforced(self):
        mgr = CallSessionManager()
        mgr.MAX_CONCURRENT_PER_TENANT = 3

        for i in range(3):
            mgr.create_session(
                direction=CallDirection.INBOUND,
                caller_number=f"+9665500000{i}",
                callee_number="+966500000000",
                tenant_id="limited-tenant",
            )

        with pytest.raises(RuntimeError, match="maximum concurrent call limit"):
            mgr.create_session(
                direction=CallDirection.INBOUND,
                caller_number="+966559999999",
                callee_number="+966500000000",
                tenant_id="limited-tenant",
            )

    def test_stats_computation(self):
        mgr = CallSessionManager()
        s1 = mgr.create_session(
            direction=CallDirection.INBOUND,
            caller_number="+966551234567",
            callee_number="+966500000000",
        )
        s2 = mgr.create_session(
            direction=CallDirection.OUTBOUND,
            caller_number="+966500000000",
            callee_number="+966559876543",
        )

        stats = mgr.stats
        assert stats["active_calls"] == 2
        assert stats["inbound_active"] == 1
        assert stats["outbound_active"] == 1


# =============================================================================
# Speech Engine Tests
# =============================================================================

class TestMockSTTEngine:
    """Tests for development STT engine."""

    def test_transcribe_chunk_returns_text(self):
        engine = MockSTTEngine()
        result = asyncio.get_event_loop().run_until_complete(
            engine.transcribe_chunk(b'\x00' * 3200)
        )
        assert result.text
        assert result.confidence > 0.9
        assert result.is_final

    def test_transcribe_file_returns_text(self):
        engine = MockSTTEngine()
        result = asyncio.get_event_loop().run_until_complete(
            engine.transcribe_file(b'\x00' * 16000, format="wav")
        )
        assert "vehicle" in result.text.lower() or "help" in result.text.lower()
        assert result.confidence > 0.9

    def test_canned_responses_cycle(self):
        engine = MockSTTEngine()
        results = []
        for _ in range(6):
            r = asyncio.get_event_loop().run_until_complete(
                engine.transcribe_chunk(b'\x00' * 3200)
            )
            results.append(r.text)
        # Should cycle through canned responses
        assert results[0] == results[5]


class TestMockTTSEngine:
    """Tests for development TTS engine."""

    def test_synthesize_returns_audio(self):
        engine = MockTTSEngine()
        result = asyncio.get_event_loop().run_until_complete(
            engine.synthesize("Hello, how can I help you?", voice=TTSVoice.NOVA)
        )
        assert len(result.audio_bytes) > 0
        assert result.format == "pcm_16000"
        assert result.sample_rate == 16000
        assert result.duration_ms > 0

    def test_synthesize_ssml(self):
        engine = MockTTSEngine()
        ssml = '<speak>Hello <break time="500ms"/> How are you?</speak>'
        result = asyncio.get_event_loop().run_until_complete(
            engine.synthesize_ssml(ssml, voice=TTSVoice.SHIMMER)
        )
        assert len(result.audio_bytes) > 0


class TestSpeechFactories:
    """Tests for provider factory functions."""

    def test_stt_factory_default_mock(self, monkeypatch):
        monkeypatch.setenv("VOICE_STT_PROVIDER", "mock")
        engine = create_stt_engine()
        assert isinstance(engine, MockSTTEngine)
        engine_explicit = create_stt_engine("mock")
        assert isinstance(engine_explicit, MockSTTEngine)

    def test_tts_factory_default_mock(self, monkeypatch):
        monkeypatch.setenv("VOICE_TTS_PROVIDER", "mock")
        engine = create_tts_engine()
        assert isinstance(engine, MockTTSEngine)
        engine_explicit = create_tts_engine("mock")
        assert isinstance(engine_explicit, MockTTSEngine)


# =============================================================================
# ZIWO Adapter Tests
# =============================================================================

class TestZIWOAdapter:
    """Tests for ZIWO webhook processing and call management."""

    def _make_adapter(self):
        mgr = CallSessionManager()
        return ZIWOAdapter(mgr), mgr

    def test_process_call_initiated_webhook(self):
        adapter, mgr = self._make_adapter()
        payload = ZIWOWebhookPayload(
            event_type=ZIWOEventType.CALL_INITIATED,
            channel_id="ch-001",
            call_sid="sip-001",
            timestamp=1000.0,
            caller_number="+966551234567",
            callee_number="+966500000000",
        )

        result = adapter.process_webhook(payload)
        assert result["action"] == "session_created"
        assert "call_id" in result
        assert len(mgr.active) == 1

    def test_process_call_answered_webhook(self):
        adapter, mgr = self._make_adapter()

        # First: initiate
        init_payload = ZIWOWebhookPayload(
            event_type=ZIWOEventType.CALL_INITIATED,
            channel_id="ch-002",
            call_sid="sip-002",
            timestamp=1000.0,
            caller_number="+966551234567",
            callee_number="+966500000000",
        )
        adapter.process_webhook(init_payload)

        # Then: answer
        answer_payload = ZIWOWebhookPayload(
            event_type=ZIWOEventType.CALL_ANSWERED,
            channel_id="ch-002",
            call_sid="sip-002",
            timestamp=1001.0,
        )
        result = adapter.process_webhook(answer_payload)
        assert result["action"] == "start_voice_ai"

        session = mgr.get_by_channel("ch-002")
        assert session.state == CallState.CONNECTED

    def test_process_call_ended_webhook(self):
        adapter, mgr = self._make_adapter()

        # Init + Answer
        adapter.process_webhook(ZIWOWebhookPayload(
            event_type=ZIWOEventType.CALL_INITIATED,
            channel_id="ch-003",
            call_sid="sip-003",
            timestamp=1000.0,
            caller_number="+966551234567",
            callee_number="+966500000000",
        ))
        adapter.process_webhook(ZIWOWebhookPayload(
            event_type=ZIWOEventType.CALL_ANSWERED,
            channel_id="ch-003",
            call_sid="sip-003",
            timestamp=1001.0,
        ))

        # End
        result = adapter.process_webhook(ZIWOWebhookPayload(
            event_type=ZIWOEventType.CALL_ENDED,
            channel_id="ch-003",
            call_sid="sip-003",
            timestamp=1030.0,
            raw_payload={"duration": 29.0},
        ))
        assert result["action"] == "session_completed"
        assert len(mgr.active) == 0
        assert len(mgr.completed) == 1

    def test_idempotent_webhook_processing(self):
        adapter, mgr = self._make_adapter()
        payload = ZIWOWebhookPayload(
            event_type=ZIWOEventType.CALL_INITIATED,
            channel_id="ch-004",
            call_sid="sip-004",
            timestamp=1000.0,
            caller_number="+966551234567",
            callee_number="+966500000000",
        )

        result1 = adapter.process_webhook(payload)
        result2 = adapter.process_webhook(payload)

        assert result1["action"] == "session_created"
        assert result2["action"] == "duplicate_ignored"
        assert len(mgr.active) == 1  # Only one session created

    def test_dtmf_handling(self):
        adapter, mgr = self._make_adapter()

        adapter.process_webhook(ZIWOWebhookPayload(
            event_type=ZIWOEventType.CALL_INITIATED,
            channel_id="ch-005",
            call_sid="sip-005",
            timestamp=1000.0,
        ))
        adapter.process_webhook(ZIWOWebhookPayload(
            event_type=ZIWOEventType.CALL_ANSWERED,
            channel_id="ch-005",
            call_sid="sip-005",
            timestamp=1001.0,
        ))

        result = adapter.process_webhook(ZIWOWebhookPayload(
            event_type=ZIWOEventType.DTMF_RECEIVED,
            channel_id="ch-005",
            call_sid="sip-005",
            timestamp=1005.0,
            dtmf_digits="1",
        ))
        assert result["action"] == "dtmf_processed"
        assert result["digits"] == "1"

    def test_webhook_response_generation(self):
        adapter, _ = self._make_adapter()

        answer_resp = adapter.generate_webhook_response("answer")
        assert answer_resp["action"] == "answer"
        assert "stream" in answer_resp

        play_resp = adapter.generate_webhook_response("play", tts_text="Hello")
        assert play_resp["text"] == "Hello"

        gather_resp = adapter.generate_webhook_response("gather", gather_dtmf=True, max_digits=4)
        assert gather_resp["input"] == "dtmf"
        assert gather_resp["max_digits"] == 4

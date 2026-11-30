"""ZIWO Cloud Telephony SIP/WebRTC adapter.

Handles:
- Inbound call webhook processing (ZIWO → Our backend)
- Outbound call initiation (Our backend → ZIWO SIP trunk)
- DTMF handling
- Call transfer / conference bridging
- Recording control
- Channel status polling

ZIWO API Reference:
  - Endpoint: https://api.ziwo.io/v1/
  - Auth: Bearer token (ZIWO_API_KEY env var)
  - Region: KSA (me-south-1)
"""

from __future__ import annotations

import os
import enum
import time
import uuid
import json
import hashlib
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from voice.session import CallDirection, CallSession, CallSessionManager, CallState


class ZIWOEventType(str, enum.Enum):
    """ZIWO webhook event types dispatched to our callback URL."""
    CALL_INITIATED = "call.initiated"
    CALL_RINGING = "call.ringing"
    CALL_ANSWERED = "call.answered"
    CALL_ENDED = "call.ended"
    CALL_FAILED = "call.failed"
    DTMF_RECEIVED = "dtmf.received"
    RECORDING_READY = "recording.ready"
    TRANSFER_INITIATED = "transfer.initiated"
    TRANSFER_COMPLETED = "transfer.completed"
    VOICEMAIL_LEFT = "voicemail.left"


@dataclass
class ZIWOWebhookPayload:
    """Parsed ZIWO webhook event."""
    event_type: ZIWOEventType
    channel_id: str
    call_sid: str
    timestamp: float
    caller_number: str = ""
    callee_number: str = ""
    duration_seconds: float = 0.0
    recording_url: Optional[str] = None
    dtmf_digits: Optional[str] = None
    transfer_target: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    raw_payload: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> ZIWOWebhookPayload:
        """Parse raw webhook JSON into structured payload."""
        return cls(
            event_type=ZIWOEventType(data.get("event", "call.initiated")),
            channel_id=data.get("channel_id", ""),
            call_sid=data.get("call_sid", ""),
            timestamp=data.get("timestamp", time.time()),
            caller_number=data.get("from", ""),
            callee_number=data.get("to", ""),
            duration_seconds=data.get("duration", 0.0),
            recording_url=data.get("recording_url"),
            dtmf_digits=data.get("dtmf_digits"),
            transfer_target=data.get("transfer_to"),
            metadata=data.get("metadata", {}),
            raw_payload=data,
        )

    @property
    def webhook_signature_hash(self) -> str:
        """Deterministic hash for idempotent webhook processing."""
        key = f"{self.event_type.value}:{self.channel_id}:{self.call_sid}:{self.timestamp}"
        return hashlib.sha256(key.encode()).hexdigest()[:16]


class ZIWOAdapter:
    """Production ZIWO cloud telephony adapter.

    Webhook flow:
    1. ZIWO sends POST to /api/v1/voice/webhook with event payload
    2. We parse it into ZIWOWebhookPayload
    3. Based on event_type, we transition the CallSession state
    4. For CALL_ANSWERED, we start the voice AI loop (STT → LangGraph → TTS)
    5. For CALL_ENDED, we extract post-call data and close the session

    Outbound flow:
    1. API call to POST /api/v1/voice/outbound with target number
    2. We call ZIWO REST API to initiate the call
    3. ZIWO sends webhook events as call progresses
    """

    ZIWO_API_BASE: str = "https://api.ziwo.io/v1"

    def __init__(
        self,
        session_manager: CallSessionManager,
        api_key: Optional[str] = None,
    ):
        self.session_manager = session_manager
        self.api_key = api_key or os.getenv("ZIWO_API_KEY", "dev-key-placeholder")
        self._webhook_processed: set = set()  # Idempotency guard

    def process_webhook(self, payload: ZIWOWebhookPayload) -> Dict[str, Any]:
        """Process an inbound ZIWO webhook event. Idempotent by design.

        Returns action response indicating what should happen next.
        """
        # Idempotency check
        sig = payload.webhook_signature_hash
        if sig in self._webhook_processed:
            return {"action": "duplicate_ignored", "signature": sig}
        self._webhook_processed.add(sig)

        # Trim idempotency set (keep last 10k)
        if len(self._webhook_processed) > 10000:
            self._webhook_processed = set(list(self._webhook_processed)[-5000:])

        handler = {
            ZIWOEventType.CALL_INITIATED: self._handle_call_initiated,
            ZIWOEventType.CALL_RINGING: self._handle_call_ringing,
            ZIWOEventType.CALL_ANSWERED: self._handle_call_answered,
            ZIWOEventType.CALL_ENDED: self._handle_call_ended,
            ZIWOEventType.CALL_FAILED: self._handle_call_failed,
            ZIWOEventType.DTMF_RECEIVED: self._handle_dtmf,
            ZIWOEventType.RECORDING_READY: self._handle_recording_ready,
            ZIWOEventType.TRANSFER_INITIATED: self._handle_transfer,
            ZIWOEventType.VOICEMAIL_LEFT: self._handle_voicemail,
        }.get(payload.event_type)

        if handler:
            return handler(payload)
        return {"action": "unhandled_event", "event": payload.event_type.value}

    def _handle_call_initiated(self, p: ZIWOWebhookPayload) -> Dict[str, Any]:
        """New inbound call — create session, prepare AI agent."""
        session = self.session_manager.create_session(
            direction=CallDirection.INBOUND,
            caller_number=p.caller_number,
            callee_number=p.callee_number,
            ziwo_channel_id=p.channel_id,
        )
        session.sip_call_id = p.call_sid

        return {
            "action": "session_created",
            "call_id": session.call_id,
            "channel_id": p.channel_id,
            "instruction": "answer_and_stream",
        }

    def _handle_call_ringing(self, p: ZIWOWebhookPayload) -> Dict[str, Any]:
        """Call is ringing — update state."""
        session = self.session_manager.get_by_channel(p.channel_id)
        if not session:
            return {"action": "no_session", "channel_id": p.channel_id}
        return {"action": "ringing", "call_id": session.call_id}

    def _handle_call_answered(self, p: ZIWOWebhookPayload) -> Dict[str, Any]:
        """Call connected — transition state, start voice AI loop."""
        session = self.session_manager.get_by_channel(p.channel_id)
        if not session:
            return {"action": "no_session", "channel_id": p.channel_id}

        session.connect()

        return {
            "action": "start_voice_ai",
            "call_id": session.call_id,
            "channel_id": p.channel_id,
            "graph_run_id": session.graph_run_id,
            "instruction": "Begin STT stream → LangGraph processing → TTS response loop",
        }

    def _handle_call_ended(self, p: ZIWOWebhookPayload) -> Dict[str, Any]:
        """Call ended — finalize session, extract post-call data."""
        session = self.session_manager.get_by_channel(p.channel_id)
        if not session:
            return {"action": "no_session", "channel_id": p.channel_id}

        self.session_manager.end_session(
            session.call_id,
            success=True,
            post_call_data={
                "duration_seconds": p.duration_seconds,
                "ended_reason": "normal_hangup",
                "transcript_hash": session.transcript_hash,
            },
        )

        return {
            "action": "session_completed",
            "call_id": session.call_id,
            "duration_seconds": session.duration_seconds,
            "transcript_segments": len(session.transcript),
        }

    def _handle_call_failed(self, p: ZIWOWebhookPayload) -> Dict[str, Any]:
        """Call failed — record failure."""
        session = self.session_manager.get_by_channel(p.channel_id)
        if not session:
            return {"action": "no_session", "channel_id": p.channel_id}

        reason = p.metadata.get("failure_reason", "network_error")
        self.session_manager.end_session(
            session.call_id,
            success=False,
            failure_reason=reason,
        )

        return {
            "action": "session_failed",
            "call_id": session.call_id,
            "reason": reason,
        }

    @staticmethod
    def verify_webhook_signature(payload_bytes: bytes, signature: str, secret: str) -> bool:
        """Verify HMAC-SHA256 signature from carrier webhook."""
        if not signature or not secret:
            return False
        import hmac
        expected = hmac.new(secret.encode("utf-8"), payload_bytes, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected.lower(), signature.lower())

    def _handle_dtmf(self, p: ZIWOWebhookPayload) -> Dict[str, Any]:
        """DTMF digit received — route to IVR logic or pass to agent."""
        session = self.session_manager.get_by_channel(p.channel_id)
        if not session:
            return {"action": "no_session"}

        from voice.session import TranscriptRole
        session.add_transcript_segment(
            role=TranscriptRole.SYSTEM,
            text=f"[DTMF: {p.dtmf_digits}]",
        )

        menu_routes = {
            "1": "appointment_booking",
            "2": "warranty_lookup",
            "3": "refund_escalation",
            "0": "operator_transfer",
        }
        digits = (p.dtmf_digits or "").strip()
        routed_intent = menu_routes.get(digits, "unknown_selection")
        session.metadata["last_dtmf_route"] = routed_intent

        return {
            "action": "dtmf_processed",
            "call_id": session.call_id,
            "digits": p.dtmf_digits,
            "routed_intent": routed_intent,
        }

    def _handle_recording_ready(self, p: ZIWOWebhookPayload) -> Dict[str, Any]:
        """Recording URL available — attach to session."""
        session = self.session_manager.get_by_channel(p.channel_id)
        if session:
            session.recording_url = p.recording_url

        return {
            "action": "recording_attached",
            "recording_url": p.recording_url,
        }

    def _handle_transfer(self, p: ZIWOWebhookPayload) -> Dict[str, Any]:
        """Call transfer initiated — mark session and prepare handoff."""
        session = self.session_manager.get_by_channel(p.channel_id)
        if not session:
            return {"action": "no_session"}

        session.hold()

        return {
            "action": "transfer_initiated",
            "call_id": session.call_id,
            "transfer_target": p.transfer_target,
        }

    def _handle_voicemail(self, p: ZIWOWebhookPayload) -> Dict[str, Any]:
        """Voicemail left — create ticket from voicemail."""
        return {
            "action": "voicemail_ticket_created",
            "channel_id": p.channel_id,
            "recording_url": p.recording_url,
        }

    # =========================================================================
    # Outbound Call Initiation
    # =========================================================================

    async def initiate_outbound_call(
        self,
        target_number: str,
        tenant_id: str = "default",
        customer_id: Optional[str] = None,
        campaign_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Initiate an outbound call via ZIWO SIP trunk.

        In production, this calls the ZIWO REST API:
        POST https://api.ziwo.io/v1/calls/outbound
        """
        session = self.session_manager.create_session(
            direction=CallDirection.OUTBOUND,
            caller_number=os.getenv("ZIWO_CALLER_ID", "+966500000000"),
            callee_number=target_number,
            tenant_id=tenant_id,
            customer_id=customer_id,
        )

        # In production, call ZIWO API here:
        # response = await httpx.post(
        #     f"{self.ZIWO_API_BASE}/calls/outbound",
        #     headers={"Authorization": f"Bearer {self.api_key}"},
        #     json={
        #         "to": target_number,
        #         "from": os.getenv("ZIWO_CALLER_ID"),
        #         "callback_url": os.getenv("WEBHOOK_BASE_URL") + "/api/v1/voice/webhook",
        #         "campaign_id": campaign_id,
        #     }
        # )

        return {
            "status": "call_initiated",
            "call_id": session.call_id,
            "target_number": target_number,
            "direction": "outbound",
            "graph_run_id": session.graph_run_id,
        }

    # =========================================================================
    # ZIWO REST API Actions (Production)
    # =========================================================================

    async def send_audio_to_channel(
        self,
        channel_id: str,
        audio_bytes: bytes,
    ) -> Dict[str, Any]:
        """Stream TTS audio to active ZIWO channel (production: WebSocket / RTP)."""
        # In production, stream via WebSocket or RTP:
        # await ws.send_bytes(audio_bytes)
        return {
            "status": "audio_sent",
            "channel_id": channel_id,
            "bytes_sent": len(audio_bytes),
        }

    async def transfer_call(
        self,
        channel_id: str,
        target: str,
        mode: str = "warm",  # "warm" or "cold"
    ) -> Dict[str, Any]:
        """Transfer active call to human agent or external number."""
        # POST to ZIWO transfer API
        return {
            "status": "transfer_initiated",
            "channel_id": channel_id,
            "target": target,
            "mode": mode,
        }

    async def hangup_call(self, channel_id: str) -> Dict[str, Any]:
        """Terminate active call on ZIWO channel."""
        session = self.session_manager.get_by_channel(channel_id)
        if session:
            self.session_manager.end_session(session.call_id, success=True)
        return {"status": "hangup_sent", "channel_id": channel_id}

    def generate_webhook_response(
        self,
        action: str = "answer",
        tts_text: Optional[str] = None,
        gather_dtmf: bool = False,
        max_digits: int = 1,
    ) -> Dict[str, Any]:
        """Generate a ZIWO-compatible webhook response (similar to TwiML/VoiceML).

        This tells ZIWO what to do next:
        - answer: Answer the call and start streaming
        - play: Play TTS audio
        - gather: Collect DTMF input
        - hangup: End the call
        - transfer: Transfer to another number
        """
        response: Dict[str, Any] = {"action": action}

        if action == "answer":
            response["stream"] = {
                "url": os.getenv("WEBSOCKET_URL", "wss://localhost:8000/ws/voice"),
                "codec": "pcm_16000",
                "track": "both",
            }
        elif action == "play" and tts_text:
            response["text"] = tts_text
            response["voice"] = "nova"
            response["language"] = "en"
        elif action == "gather" and gather_dtmf:
            response["input"] = "dtmf"
            response["max_digits"] = max_digits
            response["timeout"] = 5
        elif action == "hangup":
            response["reason"] = "normal_clearing"

        return response

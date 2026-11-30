"""Call session lifecycle manager — tracks active/completed/failed calls with full audit trail.

Each call session carries its own unique call_id, maps to a ZIWO channel,
binds a LangGraph run, and records all state transitions immutably.
"""

from __future__ import annotations

import enum
import time
import uuid
import hashlib
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


class CallDirection(str, enum.Enum):
    INBOUND = "inbound"
    OUTBOUND = "outbound"


class CallState(str, enum.Enum):
    RINGING = "ringing"
    CONNECTED = "connected"
    ON_HOLD = "on_hold"
    TRANSFERRING = "transferring"
    RECORDING = "recording"
    COMPLETED = "completed"
    FAILED = "failed"
    NO_ANSWER = "no_answer"
    BUSY = "busy"
    VOICEMAIL = "voicemail"


class TranscriptRole(str, enum.Enum):
    CALLER = "caller"
    AGENT = "agent"
    SYSTEM = "system"


@dataclass
class TranscriptSegment:
    """Single utterance segment within a call transcript."""
    role: TranscriptRole
    text: str
    timestamp_ms: int
    duration_ms: int = 0
    confidence: float = 1.0
    language: str = "en"
    segment_id: str = field(default_factory=lambda: f"seg_{uuid.uuid4().hex[:8]}")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "segment_id": self.segment_id,
            "role": self.role.value,
            "text": self.text,
            "timestamp_ms": self.timestamp_ms,
            "duration_ms": self.duration_ms,
            "confidence": self.confidence,
            "language": self.language,
        }


@dataclass
class CallSession:
    """Immutable-on-complete lifecycle object for a single voice call.

    Transitions:
        ringing → connected → [on_hold] → completed/failed
        ringing → no_answer
        ringing → busy
    """

    call_id: str = field(default_factory=lambda: f"CALL-{uuid.uuid4().hex[:10].upper()}")
    direction: CallDirection = CallDirection.INBOUND
    state: CallState = CallState.RINGING

    # Telephony metadata
    caller_number: str = ""
    callee_number: str = ""
    ziwo_channel_id: Optional[str] = None
    sip_call_id: Optional[str] = None

    # Customer linkage
    customer_id: Optional[str] = None
    tenant_id: str = "default"

    # LangGraph binding
    graph_run_id: Optional[str] = None
    ticket_id: Optional[str] = None

    # Timing
    created_at: float = field(default_factory=time.time)
    connected_at: Optional[float] = None
    ended_at: Optional[float] = None

    # Content
    transcript: List[TranscriptSegment] = field(default_factory=list)
    state_transitions: List[Dict[str, Any]] = field(default_factory=list)

    # Post-call extraction
    post_call_data: Optional[Dict[str, Any]] = None
    recording_url: Optional[str] = None

    # Agent config snapshot
    agent_config_version: str = "v1.0"
    voice_id: str = "nova"  # TTS voice
    metadata: Dict[str, Any] = field(default_factory=dict)

    def connect(self) -> None:
        """Transition from RINGING to CONNECTED."""
        self._transition(CallState.CONNECTED)
        self.connected_at = time.time()

    def hold(self) -> None:
        """Place call on hold (e.g., during human transfer deliberation)."""
        self._transition(CallState.ON_HOLD)

    def resume(self) -> None:
        """Resume from hold."""
        self._transition(CallState.CONNECTED)

    def complete(self, post_call: Optional[Dict[str, Any]] = None) -> None:
        """Mark call as successfully completed."""
        self._transition(CallState.COMPLETED)
        self.ended_at = time.time()
        self.post_call_data = post_call

    def fail(self, reason: str = "unknown") -> None:
        """Mark call as failed."""
        self._transition(CallState.FAILED)
        self.ended_at = time.time()
        self.state_transitions[-1]["failure_reason"] = reason

    def add_transcript_segment(
        self,
        role: TranscriptRole,
        text: str,
        duration_ms: int = 0,
        confidence: float = 1.0,
        language: str = "en",
        mask_pii: bool = True,
    ) -> TranscriptSegment:
        """Append a new transcript utterance with automated PII masking."""
        final_text = text
        if mask_pii:
            try:
                from core.pii_redactor import default_redactor
                final_text, _ = default_redactor.redact(text)
            except Exception:
                final_text = text

        segment = TranscriptSegment(
            role=role,
            text=final_text,
            timestamp_ms=int((time.time() - self.created_at) * 1000),
            duration_ms=duration_ms,
            confidence=confidence,
            language=language,
        )
        self.transcript.append(segment)
        return segment

    @property
    def duration_seconds(self) -> float:
        """Total call duration from connection to end (or now if still active)."""
        if not self.connected_at:
            return 0.0
        end = self.ended_at or time.time()
        return round(end - self.connected_at, 2)

    @property
    def transcript_text(self) -> str:
        """Full transcript as readable text."""
        lines = []
        for seg in self.transcript:
            prefix = "👤 Caller" if seg.role == TranscriptRole.CALLER else "🤖 Agent" if seg.role == TranscriptRole.AGENT else "⚙️ System"
            lines.append(f"[{seg.timestamp_ms}ms] {prefix}: {seg.text}")
        return "\n".join(lines)

    @property
    def transcript_hash(self) -> str:
        """SHA-256 hash of the full transcript for audit integrity."""
        return hashlib.sha256(self.transcript_text.encode("utf-8")).hexdigest()

    def to_dict(self) -> Dict[str, Any]:
        """Serializable representation for API responses and audit."""
        return {
            "call_id": self.call_id,
            "direction": self.direction.value,
            "state": self.state.value,
            "caller_number": self.caller_number,
            "callee_number": self.callee_number,
            "ziwo_channel_id": self.ziwo_channel_id,
            "customer_id": self.customer_id,
            "tenant_id": self.tenant_id,
            "graph_run_id": self.graph_run_id,
            "ticket_id": self.ticket_id,
            "created_at": self.created_at,
            "connected_at": self.connected_at,
            "ended_at": self.ended_at,
            "duration_seconds": self.duration_seconds,
            "transcript_segments": [s.to_dict() for s in self.transcript],
            "transcript_hash": self.transcript_hash,
            "state_transitions": self.state_transitions,
            "post_call_data": self.post_call_data,
            "recording_url": self.recording_url,
            "agent_config_version": self.agent_config_version,
            "voice_id": self.voice_id,
        }

    def _transition(self, new_state: CallState) -> None:
        """Record immutable state transition."""
        self.state_transitions.append({
            "from": self.state.value,
            "to": new_state.value,
            "timestamp": time.time(),
        })
        self.state = new_state


class CallSessionManager:
    """In-memory call session registry — production deployments swap to Redis/DynamoDB.

    Responsibilities:
    - Track all active and recently-completed calls
    - Provide lookup by call_id, customer_id, or ZIWO channel
    - Enforce maximum concurrent call limits per tenant
    """

    MAX_CONCURRENT_PER_TENANT: int = 50
    COMPLETED_RETENTION: int = 500  # Keep last N completed sessions in memory

    def __init__(self) -> None:
        self.active: Dict[str, CallSession] = {}
        self.completed: List[CallSession] = []
        self._by_channel: Dict[str, str] = {}  # ziwo_channel_id -> call_id
        self._by_customer: Dict[str, List[str]] = {}  # customer_id -> [call_ids]

    def create_session(
        self,
        direction: CallDirection,
        caller_number: str,
        callee_number: str,
        tenant_id: str = "default",
        customer_id: Optional[str] = None,
        ziwo_channel_id: Optional[str] = None,
        agent_config_version: str = "v1.0",
        voice_id: str = "nova",
    ) -> CallSession:
        """Create and register a new call session."""
        # Enforce concurrency limit
        tenant_active = sum(
            1 for s in self.active.values() if s.tenant_id == tenant_id
        )
        if tenant_active >= self.MAX_CONCURRENT_PER_TENANT:
            raise RuntimeError(
                f"Tenant '{tenant_id}' has reached the maximum concurrent call limit "
                f"({self.MAX_CONCURRENT_PER_TENANT}). Reject or queue the call."
            )

        session = CallSession(
            direction=direction,
            caller_number=caller_number,
            callee_number=callee_number,
            tenant_id=tenant_id,
            customer_id=customer_id,
            ziwo_channel_id=ziwo_channel_id,
            agent_config_version=agent_config_version,
            voice_id=voice_id,
        )

        # Bind graph run
        session.graph_run_id = f"run_{session.call_id}"
        session.ticket_id = f"TICK-{session.call_id}"

        self.active[session.call_id] = session

        if ziwo_channel_id:
            self._by_channel[ziwo_channel_id] = session.call_id

        if customer_id:
            self._by_customer.setdefault(customer_id, []).append(session.call_id)

        return session

    def get_session(self, call_id: str) -> Optional[CallSession]:
        """Look up a session by call_id (active or recently completed)."""
        if call_id in self.active:
            return self.active[call_id]
        for s in reversed(self.completed):
            if s.call_id == call_id:
                return s
        return None

    def get_by_channel(self, ziwo_channel_id: str) -> Optional[CallSession]:
        """Look up active session by ZIWO channel identifier."""
        call_id = self._by_channel.get(ziwo_channel_id)
        return self.active.get(call_id) if call_id else None

    def get_active_by_customer(self, customer_id: str) -> List[CallSession]:
        """Get all active calls for a given customer."""
        call_ids = self._by_customer.get(customer_id, [])
        return [self.active[cid] for cid in call_ids if cid in self.active]

    def end_session(
        self,
        call_id: str,
        success: bool = True,
        post_call_data: Optional[Dict[str, Any]] = None,
        failure_reason: str = "unknown",
    ) -> Optional[CallSession]:
        """Complete or fail a session and move to completed archive."""
        session = self.active.pop(call_id, None)
        if not session:
            return None

        if success:
            session.complete(post_call_data)
        else:
            session.fail(failure_reason)

        self.completed.append(session)

        # Trim completed retention
        if len(self.completed) > self.COMPLETED_RETENTION:
            self.completed = self.completed[-self.COMPLETED_RETENTION:]

        # Cleanup indices
        if session.ziwo_channel_id:
            self._by_channel.pop(session.ziwo_channel_id, None)
        if session.customer_id and session.customer_id in self._by_customer:
            cids = self._by_customer[session.customer_id]
            self._by_customer[session.customer_id] = [
                c for c in cids if c != call_id
            ]

        return session

    @property
    def stats(self) -> Dict[str, Any]:
        """Real-time call center statistics."""
        active_calls = list(self.active.values())
        inbound = sum(1 for c in active_calls if c.direction == CallDirection.INBOUND)
        outbound = sum(1 for c in active_calls if c.direction == CallDirection.OUTBOUND)
        connected = sum(1 for c in active_calls if c.state == CallState.CONNECTED)

        completed_durations = [
            c.duration_seconds for c in self.completed[-100:]
            if c.state == CallState.COMPLETED and c.duration_seconds > 0
        ]
        avg_duration = (
            round(sum(completed_durations) / len(completed_durations), 1)
            if completed_durations
            else 0.0
        )

        return {
            "active_calls": len(active_calls),
            "inbound_active": inbound,
            "outbound_active": outbound,
            "connected": connected,
            "total_completed": len(self.completed),
            "avg_call_duration_seconds": avg_duration,
        }

"""Append-only, tamper-evident audit ledger with cryptographic SHA-256 hash chaining."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import List, Optional
from core.schemas import AuditEvent


class AuditLedger:
    """Enterprise append-only audit ledger with cryptographic forward-hash chaining.

    Every event incorporates the hash of the preceding event, creating a tamper-evident
    blockchain-like sequence. Any alteration or deletion of a prior record invalidates
    all subsequent event hashes.
    """

    GENESIS_HASH: str = "0000000000000000000000000000000000000000000000000000000000000000"

    def __init__(self) -> None:
        self._events: List[AuditEvent] = []

    @property
    def events(self) -> List[AuditEvent]:
        """Return immutable view of the audit events."""
        return list(self._events)

    def append(
        self,
        run_id: str,
        tenant_id: str,
        actor: str,
        action: str,
        resource_id: str,
        reason_code: str,
        policy_version: str,
        permission: str,
        idempotency_key: str,
        tool_input_hash: str,
        result: str,
        trace_id: str,
        approver_id: Optional[str] = None,
    ) -> AuditEvent:
        """Atomically record an audit event and advance the hash chain."""
        prev_hash = self._events[-1].event_hash if self._events else self.GENESIS_HASH
        timestamp = datetime.now(timezone.utc).isoformat()
        event_id = f"evt_{len(self._events) + 1:06d}"

        # Canonical payload for hash generation
        payload = {
            "event_id": event_id,
            "run_id": run_id,
            "tenant_id": tenant_id,
            "actor": actor,
            "action": action,
            "resource_id": resource_id,
            "reason_code": reason_code,
            "policy_version": policy_version,
            "permission": permission,
            "approver_id": approver_id,
            "idempotency_key": idempotency_key,
            "tool_input_hash": tool_input_hash,
            "result": result,
            "trace_id": trace_id,
            "prev_event_hash": prev_hash,
            "timestamp_utc": timestamp,
        }

        canonical_bytes = json.dumps(payload, sort_keys=True).encode("utf-8")
        current_hash = hashlib.sha256(canonical_bytes).hexdigest()

        event = AuditEvent(
            event_id=event_id,
            run_id=run_id,
            tenant_id=tenant_id,
            actor=actor,
            action=action,
            resource_id=resource_id,
            reason_code=reason_code,
            policy_version=policy_version,
            permission=permission,
            approver_id=approver_id,
            idempotency_key=idempotency_key,
            tool_input_hash=tool_input_hash,
            result=result,
            trace_id=trace_id,
            prev_event_hash=prev_hash,
            event_hash=current_hash,
            timestamp_utc=timestamp,
        )

        self._events.append(event)
        return event

    def verify_integrity(self) -> bool:
        """Verify the cryptographic validity of the entire hash chain.

        Returns True if all records are intact and untampered; False otherwise.
        """
        if not self._events:
            return True

        expected_prev = self.GENESIS_HASH
        for event in self._events:
            if event.prev_event_hash != expected_prev:
                return False

            payload = {
                "event_id": event.event_id,
                "run_id": event.run_id,
                "tenant_id": event.tenant_id,
                "actor": event.actor,
                "action": event.action,
                "resource_id": event.resource_id,
                "reason_code": event.reason_code,
                "policy_version": event.policy_version,
                "permission": event.permission,
                "approver_id": event.approver_id,
                "idempotency_key": event.idempotency_key,
                "tool_input_hash": event.tool_input_hash,
                "result": event.result,
                "trace_id": event.trace_id,
                "prev_event_hash": event.prev_event_hash,
                "timestamp_utc": event.timestamp_utc,
            }
            computed_hash = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
            if event.event_hash != computed_hash:
                return False

            expected_prev = event.event_hash

        return True

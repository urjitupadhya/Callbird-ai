"""Append-only, tamper-evident audit ledger with cryptographic SHA-256 hash chaining."""

from __future__ import annotations

import hashlib
import json
import os
import threading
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
        self._lock = threading.RLock()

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
        with self._lock:
            return self._append_locked(
                run_id=run_id, tenant_id=tenant_id, actor=actor, action=action,
                resource_id=resource_id, reason_code=reason_code,
                policy_version=policy_version, permission=permission,
                idempotency_key=idempotency_key, tool_input_hash=tool_input_hash,
                result=result, trace_id=trace_id, approver_id=approver_id,
            )

    def _append_locked(self, **fields) -> AuditEvent:
        run_id = fields["run_id"]
        tenant_id = fields["tenant_id"]
        actor = fields["actor"]
        action = fields["action"]
        resource_id = fields["resource_id"]
        reason_code = fields["reason_code"]
        policy_version = fields["policy_version"]
        permission = fields["permission"]
        idempotency_key = fields["idempotency_key"]
        tool_input_hash = fields["tool_input_hash"]
        result = fields["result"]
        trace_id = fields["trace_id"]
        approver_id = fields["approver_id"]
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
        try:
            self._persist_event(event)
        except Exception:
            self._events.pop()
            raise
        return event

    def _persist_event(self, event: AuditEvent) -> None:
        """Append-only on-disk and relational DB audit trail log."""
        try:
            import os
            path = os.getenv("AUDIT_LEDGER_PATH", "data/audit_ledger.jsonl")
            os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
            payload = event.model_dump() if hasattr(event, "model_dump") else event.__dict__
            with open(path, "a", encoding="utf-8") as f:
                f.write(json.dumps(payload, default=str) + "\n")
        except Exception:
            if os.getenv("ENVIRONMENT", "development").lower() == "production":
                raise RuntimeError("Audit ledger file persistence failed")

        # Also persist to PostgreSQL / SQLite if available
        try:
            from core.database import get_db_manager, AuditEventModel
            if AuditEventModel is None:
                if os.getenv("ENVIRONMENT", "development").lower() == "production":
                    raise RuntimeError("SQLAlchemy audit model is unavailable")
            else:
                db = get_db_manager()
                if db and db.is_available:
                    with db.session_scope() as session:
                        if session:
                            rec = AuditEventModel(
                                event_id=event.event_id,
                                run_id=event.run_id,
                                tenant_id=event.tenant_id,
                                actor=event.actor,
                                action=event.action,
                                resource_id=event.resource_id,
                                reason_code=event.reason_code,
                                policy_version=event.policy_version,
                                permission=event.permission,
                                approver_id=event.approver_id,
                                idempotency_key=event.idempotency_key,
                                tool_input_hash=event.tool_input_hash,
                                result=event.result,
                                trace_id=event.trace_id,
                                prev_event_hash=event.prev_event_hash,
                                event_hash=event.event_hash,
                                timestamp_utc=event.timestamp_utc,
                            )
                            session.add(rec)
                elif os.getenv("ENVIRONMENT", "development").lower() == "production":
                    raise RuntimeError("Audit database is unavailable")
        except Exception:
            if os.getenv("ENVIRONMENT", "development").lower() == "production":
                raise RuntimeError("Audit ledger database persistence failed")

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

    def get_audit_history_by_tenant(self, tenant_id: str) -> List[AuditEvent]:
        """Get audit history filtered by tenant for data isolation.
        
        Args:
            tenant_id: Tenant identifier for filtering
            
        Returns:
            List of audit events for the specified tenant only
        """
        return [event for event in self._events if event.tenant_id == tenant_id]
    
    def get_audit_history_by_resource(
        self,
        tenant_id: str,
        resource_id: str
    ) -> List[AuditEvent]:
        """Get audit history for a specific resource within a tenant.
        
        Args:
            tenant_id: Tenant identifier for isolation
            resource_id: Resource identifier
            
        Returns:
            List of audit events for the resource within tenant scope
        """
        return [
            event for event in self._events
            if event.tenant_id == tenant_id and event.resource_id == resource_id
        ]
    
    def get_tenant_statistics(self, tenant_id: str) -> dict:
        """Get audit statistics for a tenant.
        
        Args:
            tenant_id: Tenant identifier
            
        Returns:
            Dictionary with tenant-specific audit metrics
        """
        tenant_events = self.get_audit_history_by_tenant(tenant_id)
        
        if not tenant_events:
            return {
                "tenant_id": tenant_id,
                "total_events": 0,
                "actions": {},
                "permissions": {},
                "latest_event": None
            }
        
        actions = {}
        permissions = {}
        
        for event in tenant_events:
            actions[event.action] = actions.get(event.action, 0) + 1
            permissions[event.permission] = permissions.get(event.permission, 0) + 1
        
        return {
            "tenant_id": tenant_id,
            "total_events": len(tenant_events),
            "actions": actions,
            "permissions": permissions,
            "latest_event": tenant_events[-1].timestamp_utc if tenant_events else None
        }

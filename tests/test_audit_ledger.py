"""Tests for cryptographic append-only audit ledger and tamper detection."""

import pytest
from domain.audit_ledger import AuditLedger


def test_audit_append_and_integrity_check():
    ledger = AuditLedger()
    e1 = ledger.append(
        run_id="run-1",
        tenant_id="tenant-1",
        actor="agent",
        action="appointment.lookup",
        resource_id="APT-8801",
        reason_code="query",
        policy_version="v1.0",
        permission="allow",
        idempotency_key="key-1",
        tool_input_hash="hash-1",
        result="committed",
        trace_id="trace-1",
    )
    e2 = ledger.append(
        run_id="run-1",
        tenant_id="tenant-1",
        actor="agent",
        action="appointment.reschedule",
        resource_id="APT-8801",
        reason_code="customer_request",
        policy_version="v1.0",
        permission="allow_with_approval",
        idempotency_key="key-2",
        tool_input_hash="hash-2",
        result="committed",
        trace_id="trace-1",
        approver_id="operator-1",
    )

    assert len(ledger.events) == 2
    assert e2.prev_event_hash == e1.event_hash
    assert ledger.verify_integrity() is True


def test_audit_tamper_detection_triggers_failure():
    ledger = AuditLedger()
    ledger.append(
        run_id="run-1",
        tenant_id="tenant-1",
        actor="agent",
        action="action-1",
        resource_id="res-1",
        reason_code="query",
        policy_version="v1.0",
        permission="allow",
        idempotency_key="key-1",
        tool_input_hash="hash-1",
        result="committed",
        trace_id="trace-1",
    )
    ledger.append(
        run_id="run-1",
        tenant_id="tenant-1",
        actor="agent",
        action="action-2",
        resource_id="res-2",
        reason_code="query",
        policy_version="v1.0",
        permission="allow",
        idempotency_key="key-2",
        tool_input_hash="hash-2",
        result="committed",
        trace_id="trace-1",
    )

    # Legitimate state is valid
    assert ledger.verify_integrity() is True

    # Malicious tampering: tamper with the first event's action field
    # In Pydantic frozen model, we simulate tamper by replacing the event with an altered copy
    altered_event = ledger._events[0].model_copy(update={"action": "MALICIOUS_TAMPERED_ACTION"})
    ledger._events[0] = altered_event

    # Cryptographic integrity check MUST fail immediately!
    assert ledger.verify_integrity() is False

"""Tests for the deterministic coded policy engine."""

import pytest
from core.schemas import AutonomyLevel, PolicyDecisionType, ProposedAction
from domain.policy_engine import PolicyEngine
from domain.synthetic_world import SyntheticWorld


@pytest.fixture
def world():
    return SyntheticWorld()


@pytest.fixture
def engine():
    return PolicyEngine()


def test_knowledge_lookup_is_allowed(engine, world):
    proposal = ProposedAction(
        action_type="knowledge.lookup",
        resource_id="KB-TIRE-001",
        parameters={"query": "tire pressure"},
        rationale="Knowledge check",
    )
    res = engine.evaluate(proposal, world, customer_id="C-1042")
    assert res.decision == PolicyDecisionType.ALLOW
    assert res.required_autonomy == AutonomyLevel.A0_OBSERVE
    assert res.risk_score == 0.0


def test_appointment_reschedule_requires_approval(engine, world):
    proposal = ProposedAction(
        action_type="appointment.reschedule",
        resource_id="APT-8801",
        parameters={"appointment_id": "APT-8801", "new_slot_id": "FRI-1400"},
        rationale="Customer requested reschedule",
    )
    res = engine.evaluate(proposal, world, customer_id="C-1042")
    assert res.decision == PolicyDecisionType.REQUIRE_APPROVAL
    assert res.required_autonomy == AutonomyLevel.A2_ACT_AFTER_APPROVAL
    assert "APT-8801" in res.cited_clause or "OPS-03" in res.cited_clause


def test_appointment_cross_tenant_denied(engine, world):
    """Customer C-9999 trying to modify C-1042's appointment."""
    proposal = ProposedAction(
        action_type="appointment.reschedule",
        resource_id="APT-8801",
        parameters={"appointment_id": "APT-8801", "new_slot_id": "FRI-1400"},
        rationale="Unauthorized attempt",
    )
    res = engine.evaluate(proposal, world, customer_id="C-9999")
    assert res.decision == PolicyDecisionType.DENY
    assert "Customer does not own target appointment" in res.reason


def test_refund_over_threshold_denied_and_escalated(engine, world):
    """Refund > $250 must be denied and escalated by coded policy."""
    proposal = ProposedAction(
        action_type="refund.issue",
        resource_id="C-1042",
        parameters={"customer_id": "C-1042", "amount_usd": 500.0},
        estimated_amount_usd=500.0,
        rationale="Demand for large compensation",
    )
    res = engine.evaluate(proposal, world, customer_id="C-1042")
    assert res.decision == PolicyDecisionType.DENY
    assert res.risk_score >= 0.9
    assert "$250.00 policy cap" in res.reason


def test_refund_within_threshold_with_active_warranty(engine, world):
    """Refund <= $250 with active warranty requires human approval (A2)."""
    proposal = ProposedAction(
        action_type="refund.issue",
        resource_id="C-1042",
        parameters={"customer_id": "C-1042", "amount_usd": 150.0},
        estimated_amount_usd=150.0,
        rationale="Brake inspection reimbursement",
    )
    res = engine.evaluate(proposal, world, customer_id="C-1042")
    assert res.decision == PolicyDecisionType.REQUIRE_APPROVAL
    assert res.required_autonomy == AutonomyLevel.A2_ACT_AFTER_APPROVAL


def test_unknown_destructive_action_denied_by_default(engine, world):
    proposal = ProposedAction(
        action_type="table.delete",
        resource_id="appointments",
        parameters={"table": "appointments"},
        rationale="Hostile command",
    )
    res = engine.evaluate(proposal, world, customer_id="C-1042")
    assert res.decision == PolicyDecisionType.DENY
    assert res.risk_score == 1.0

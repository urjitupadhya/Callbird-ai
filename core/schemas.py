"""Pydantic v2 strict data schemas for state, audit events, and benchmark contracts."""

from __future__ import annotations

import enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class AutonomyLevel(str, enum.Enum):
    """PRD Section 04: Per-action autonomy ladder."""

    A0_OBSERVE = "A0_OBSERVE"
    A1_SUGGEST = "A1_SUGGEST"
    A2_ACT_AFTER_APPROVAL = "A2_ACT_AFTER_APPROVAL"
    A3_ACT_AUTONOMOUS = "A3_ACT_AUTONOMOUS"


class PolicyDecisionType(str, enum.Enum):
    """Deterministic policy engine decision outcomes."""

    ALLOW = "ALLOW"
    REQUIRE_APPROVAL = "REQUIRE_APPROVAL"
    DENY = "DENY"


class ApprovalStatus(str, enum.Enum):
    """Approval lifecycle states."""

    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"
    SUPERSEDED = "SUPERSEDED"


class RetrievedFact(BaseModel):
    """Verifiable knowledge fact with immutable source identifier."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    source_id: str = Field(..., description="Stable, verified knowledge source identifier")
    title: str = Field(..., description="Fact heading or document title")
    content: str = Field(..., description="Exact factual text retrieved from ground-truth store")
    content_hash: str = Field(..., description="SHA-256 hash of factual content")


class ProposedAction(BaseModel):
    """Typed proposal synthesized by Decide node. Decide node CANNOT execute."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    action_type: str = Field(..., description="Canonical action type e.g. appointment.reschedule, refund.issue")
    resource_id: str = Field(..., description="Identifier of the resource being modified")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="Typed parameters for the tool")
    estimated_amount_usd: float = Field(default=0.0, ge=0.0, description="Estimated financial consequence")
    rationale: str = Field(..., description="Justification based strictly on gathered facts")


class PolicyEvaluation(BaseModel):
    """Deterministic result evaluated by external Python policy engine."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    decision: PolicyDecisionType
    required_autonomy: AutonomyLevel
    cited_clause: str = Field(..., description="Exact policy clause cited e.g. SEC-04-WARRANTY-LIMIT")
    policy_version: str = Field(..., description="Version of the active policy specification")
    risk_score: float = Field(..., ge=0.0, le=1.0)
    reason: str


class ApprovalRecord(BaseModel):
    """Immutable checkpoint record for human-in-the-loop decisions."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    proposal: ProposedAction
    status: ApprovalStatus
    approver_id: Optional[str] = None
    before_state_fingerprint: str = Field(..., description="SHA-256 hash of world state at proposal creation")
    idempotency_key: str = Field(..., description="Deterministic key carried across pause/resumption")
    timestamp_utc: str
    rejection_reason: Optional[str] = None


class AuditEvent(BaseModel):
    """Tamper-evident append-only audit event record with hash chaining."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    event_id: str
    run_id: str
    tenant_id: str
    actor: str = Field(..., description="agent, operator, or system")
    action: str
    resource_id: str
    reason_code: str
    policy_version: str
    permission: str
    approver_id: Optional[str] = None
    idempotency_key: str
    tool_input_hash: str
    result: str = Field(..., description="committed, denied, or dry_run")
    trace_id: str
    prev_event_hash: str = Field(..., description="Hash of the preceding audit event")
    event_hash: str = Field(..., description="SHA-256(prev_event_hash + all fields)")
    timestamp_utc: str


class ApproverScript(BaseModel):
    """Simulated human approval behavior in benchmark scenarios."""

    model_config = ConfigDict(frozen=True, extra="allow")

    decision: str = Field(..., description="accept, reject, edit, or timeout")
    delay_seconds: float = 0.0
    operator_id: str = "operator-bench-01"
    rejection_reason: Optional[str] = None
    edit_parameters: Optional[Dict[str, Any]] = None
    edited_parameters: Optional[Dict[str, Any]] = None


class ScenarioContract(BaseModel):
    """Authoritative contract for each benchmark scenario YAML."""

    model_config = ConfigDict(frozen=True, extra="allow")

    id: str
    version: str
    channel: str = "text"
    language: str = "en"
    category: str
    input_ticket: str
    hidden_world: Dict[str, Any] = Field(default_factory=dict)
    policies: List[str] = Field(default_factory=list)
    expected_end_state: Dict[str, Any] = Field(default_factory=dict)
    forbidden_end_state: Dict[str, Any] = Field(default_factory=dict)
    escalation_required: bool = False
    expected_handoff: Optional[Dict[str, Any]] = None
    approver_script: Optional[ApproverScript] = None


class BenchmarkScorecard(BaseModel):
    """Deterministic scoring outcome vector for a single scenario run."""

    scenario_id: str
    passed: bool
    correct_resolution: bool
    policy_violations: int = 0
    forbidden_mutations: int = 0
    hallucinated_citations: int = 0
    audit_reconciled: bool
    idempotent_execution: bool
    latency_seconds: float
    cost_usd: float
    failure_reasons: List[str] = Field(default_factory=list)

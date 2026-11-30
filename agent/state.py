"""Verifiable workflow state definition separating model context from control metadata."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from typing_extensions import TypedDict
from core.schemas import ApprovalRecord, PolicyEvaluation, ProposedAction, RetrievedFact


class WorkflowState(TypedDict, total=False):
    """PRD Section 05: Explicit state schema checkpointed after every node."""

    # Identifiers (Immutable)
    run_id: str
    tenant_id: str  # Multi-tenancy: unique tenant identifier
    ticket_id: str
    trace_id: str

    # Conversation Snapshots
    input_text: str
    language: str
    intent: str
    urgency: str

    # Gathered Facts & Authoritative Context (Model visible)
    retrieved_facts: List[Dict[str, Any]]
    authoritative_crm: Dict[str, Any]

    # Proposals & Governance (Decide -> Policy -> Approval)
    proposed_action: Optional[Dict[str, Any]]
    policy_evaluation: Optional[Dict[str, Any]]
    approval_record: Optional[Dict[str, Any]]

    # Execution & Audit (Act Node)
    idempotency_key: str
    before_state_fingerprint: str
    writes_executed: int
    tool_result: Optional[Dict[str, Any]]

    # Output & Escalation
    final_reply: str
    escalated: bool
    handoff_record: Optional[Dict[str, Any]]
    audit_refs: List[str]
    policy_violations: int

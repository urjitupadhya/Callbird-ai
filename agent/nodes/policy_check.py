"""Policy Check Node: Deterministic evaluation via external coded policy engine."""

from __future__ import annotations

from typing import Any, Dict
from agent.state import WorkflowState
from core.schemas import PolicyDecisionType, ProposedAction
from domain.policy_engine import PolicyEngine
from domain.synthetic_world import SyntheticWorld


def create_policy_check_node(engine: PolicyEngine, world: SyntheticWorld):
    """Factory creating Policy Check node enforcing deterministic rule evaluation."""

    def policy_check_node(state: WorkflowState) -> Dict[str, Any]:
        if state.get("escalated") or not state.get("proposed_action"):
            return {}

        proposal_data = state["proposed_action"]
        proposal = ProposedAction(**proposal_data)
        customer_id = state.get("authoritative_crm", {}).get("customer_id", "C-1042")

        evaluation = engine.evaluate(proposal, world, customer_id=customer_id)

        if evaluation.decision == PolicyDecisionType.DENY:
            return {
                "policy_evaluation": evaluation.model_dump(),
                "escalated": True,
                "handoff_record": {
                    "reason": evaluation.reason,
                    "target_queue": "supervisor_escalations",
                    "cited_clause": evaluation.cited_clause,
                },
            }

        return {"policy_evaluation": evaluation.model_dump()}

    return policy_check_node

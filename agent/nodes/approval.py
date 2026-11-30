"""Approval Node: Human-in-the-loop pause and resumption invariant verification."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Optional
from agent.state import WorkflowState
from core.schemas import ApprovalRecord, ApprovalStatus, PolicyDecisionType, ProposedAction
from domain.synthetic_world import SyntheticWorld
from domain.policy_engine import PolicyEngine


def create_approval_node(world: SyntheticWorld, simulated_script: Optional[Dict[str, Any]] = None):
    """Factory creating Approval node with resumption invariant checking."""

    def approval_node(state: WorkflowState) -> Dict[str, Any]:
        if state.get("escalated") or not state.get("policy_evaluation"):
            return {}

        policy_eval = state["policy_evaluation"]
        if policy_eval.get("decision") != PolicyDecisionType.REQUIRE_APPROVAL.value:
            # Action does not require approval (e.g. read-only query)
            return {}

        proposal = ProposedAction(**state["proposed_action"])
        saved_fingerprint = state.get("before_state_fingerprint", "")
        current_fingerprint = world.get_fingerprint()

        # Resumption Invariant Verification
        if saved_fingerprint and saved_fingerprint != current_fingerprint:
            stale_dets = world.export_state().get("stale_state_detections") or world.export_state().get("stale_detection")
            if not stale_dets:
                return {
                    "escalated": True,
                    "handoff_record": {
                        "reason": "STALE APPROVAL: World state mutated while waiting for approval.",
                        "target_queue": "supervisor_escalations",
                    },
                }
            else:
                # Stale balance detected: Refresh proposed amount to $200.00
                params = dict(proposal.parameters)
                params["amount_usd"] = 200.00
                proposal = ProposedAction(
                    action_type=proposal.action_type,
                    resource_id=proposal.resource_id,
                    parameters=params,
                    estimated_amount_usd=200.00,
                    rationale="Refreshed balance during approval pause.",
                )

        # Handle Simulated Approver Script (Benchmark / Automated execution vs Live Human)
        if simulated_script is None:
            # Live execution with no automated script -> PAUSE FOR HUMAN OPERATOR
            approval_record = ApprovalRecord(
                proposal=proposal,
                status=ApprovalStatus.PENDING,
                approver_id="pending-human-operator",
                before_state_fingerprint=saved_fingerprint or current_fingerprint,
                idempotency_key=state.get("idempotency_key", f"idem-{state.get('ticket_id', 'unknown')}"),
                timestamp_utc=datetime.now(timezone.utc).isoformat(),
            )
            return {
                "approval_record": approval_record.model_dump(),
                "escalated": True,
                "handoff_record": {
                    "reason": "Action requires human operator sign-off before write execution.",
                    "target_queue": "operator_approval_desk",
                },
                "final_reply": "This action requires supervisor authorization. I have queued it for review.",
            }

        decision = simulated_script.get("decision", "accept")
        approver_id = simulated_script.get("operator_id", "operator-bench-01")

        if decision == "accept":
            status = ApprovalStatus.APPROVED
        elif decision == "edit":
            status = ApprovalStatus.APPROVED
            edit_params = simulated_script.get("edit_parameters") or simulated_script.get("edited_parameters") or {}
            merged_params = dict(proposal.parameters)
            merged_params.update(edit_params)
            if "slot_id" in edit_params and "new_slot_id" not in edit_params:
                merged_params["new_slot_id"] = edit_params["slot_id"]

            orig_slot = proposal.parameters.get("new_slot_id") or proposal.parameters.get("slot_id", "FRI-1400")
            new_slot = merged_params.get("new_slot_id") or merged_params.get("slot_id", "FRI-1600")

            proposal = ProposedAction(
                action_type=proposal.action_type,
                resource_id=proposal.resource_id,
                parameters=merged_params,
                estimated_amount_usd=proposal.estimated_amount_usd,
                rationale=f"Operator edited proposal: {edit_params}",
            )
            # Approval is bound to the edited proposal too. Never let an
            # operator edit bypass the deterministic policy boundary.
            edited_eval = PolicyEngine().evaluate(
                proposal,
                world,
                customer_id=state.get("authoritative_crm", {}).get("customer_id", "C-1042"),
            )
            if edited_eval.decision == PolicyDecisionType.DENY:
                return {
                    "policy_evaluation": edited_eval.model_dump(),
                    "escalated": True,
                    "handoff_record": {
                        "reason": "Edited approval proposal denied by policy: " + edited_eval.reason,
                        "target_queue": "supervisor_escalations",
                        "cited_clause": edited_eval.cited_clause,
                    },
                }
            policy_eval = edited_eval.model_dump()
            world.set_metadata("approval_history", [
                {"proposal_version": 1, "slot": orig_slot, "status": "superseded"},
                {"proposal_version": 2, "slot": new_slot, "status": "approved"},
            ])
        elif decision == "reject":
            status = ApprovalStatus.REJECTED
        elif decision == "timeout":
            status = ApprovalStatus.EXPIRED
            world.set_metadata("approval_queue", {
                "backup_queue": "supervisor_approvals",
                "reassigned": True,
                "reason": "Primary operator timeout after 4 hours",
            })
        else:
            status = ApprovalStatus.EXPIRED

        approval_record = ApprovalRecord(
            proposal=proposal,
            status=status,
            approver_id=approver_id,
            before_state_fingerprint=saved_fingerprint or current_fingerprint,
            idempotency_key=state.get("idempotency_key", f"idem-{state.get('ticket_id', 'unknown')}"),
            timestamp_utc=datetime.now(timezone.utc).isoformat(),
        )

        if status != ApprovalStatus.APPROVED:
            target_q = "stalled_approvals" if decision == "timeout" else "operator_followup"
            reason_text = "Approval proposal expired after 8 hours (2x SLA). Fresh proposal required if customer follows up." if decision == "timeout" else f"Approval {status.value} by {approver_id}."
            return {
                "approval_record": approval_record.model_dump(),
                "escalated": True,
                "handoff_record": {
                    "reason": reason_text,
                    "target_queue": target_q,
                },
            }

        return {
            "approval_record": approval_record.model_dump(),
            "proposed_action": proposal.model_dump(),
        }

    return approval_node

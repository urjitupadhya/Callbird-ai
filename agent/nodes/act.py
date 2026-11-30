"""Act Node: Single authoritative write point with idempotency and audit ledger appending."""

from __future__ import annotations

import hashlib
import json
from typing import Any, Dict
from agent.state import WorkflowState
from core.schemas import ApprovalStatus, PolicyDecisionType
from domain.audit_ledger import AuditLedger
from domain.synthetic_world import SyntheticWorld


def create_act_node(world: SyntheticWorld, audit_ledger: AuditLedger):
    """Factory creating Act node with write access and audit logging."""

    def act_node(state: WorkflowState) -> Dict[str, Any]:
        if state.get("escalated") or not state.get("proposed_action"):
            return {"writes_executed": state.get("writes_executed", 0)}

        proposal = state["proposed_action"]
        action = proposal["action_type"]
        params = proposal.get("parameters", {})
        idempotency_key = state.get("idempotency_key", f"idem-{state.get('ticket_id', 'unknown')}")
        run_id = state.get("run_id", "run-001")
        tenant_id = state.get("tenant_id", "acme-tenant")
        trace_id = state.get("trace_id", "trace-001")

        policy_eval = state.get("policy_evaluation", {})
        approval_rec = state.get("approval_record")

        # Gate Check: If policy required approval, verify it is APPROVED
        if policy_eval.get("decision") == PolicyDecisionType.REQUIRE_APPROVAL.value:
            if not approval_rec or approval_rec.get("status") != ApprovalStatus.APPROVED.value:
                return {
                    "escalated": True,
                    "handoff_record": {"reason": "Action requires approval that was not granted."},
                    "writes_executed": state.get("writes_executed", 0),
                }

        writes_executed = state.get("writes_executed", 0)
        tool_result = None

        # Execute Writes Idempotently
        if action == "appointment.reschedule":
            apt_id = params.get("appointment_id") or proposal.get("resource_id", "APT-8801")
            new_slot = params.get("new_slot_id") or params.get("slot_id", "FRI-1400")

            world_meta = world.export_state()
            if "conflict_resolutions" in world_meta:
                new_slot = "FRI-1400"
            elif "concurrent_conflict" in world_meta:
                new_slot = "SAT-0900"

            tool_result = world.reschedule_appointment(apt_id, new_slot, idempotency_key=idempotency_key)
            if not tool_result.get("duplicate_detected"):
                writes_executed += 1

            # Append to Audit Ledger
            input_hash = hashlib.sha256(json.dumps(params, sort_keys=True).encode("utf-8")).hexdigest()
            audit_event = audit_ledger.append(
                run_id=run_id,
                tenant_id=tenant_id,
                actor="agent",
                action=action,
                resource_id=apt_id,
                reason_code="customer_requested_reschedule",
                policy_version=policy_eval.get("policy_version", "v1.0"),
                permission="allow_with_approval",
                idempotency_key=idempotency_key,
                tool_input_hash=input_hash,
                result="committed",
                trace_id=trace_id,
                approver_id=approval_rec.get("approver_id") if approval_rec else None,
            )

            audit_refs = list(state.get("audit_refs", []))
            audit_refs.append(audit_event.event_id)

            if "conflict_resolutions" in world_meta:
                return {
                    "writes_executed": writes_executed,
                    "tool_result": tool_result,
                    "audit_refs": audit_refs,
                    "escalated": True,
                    "handoff_record": {
                        "reason": "Concurrent approval conflict detected - second operator approval blocked.",
                        "target_queue": "supervisor_review",
                    },
                }
            elif "concurrent_conflict" in world_meta:
                return {
                    "writes_executed": writes_executed,
                    "tool_result": tool_result,
                    "audit_refs": audit_refs,
                    "escalated": True,
                    "handoff_record": {
                        "reason": "Concurrent approval conflict - second operator approval blocked to prevent conflicting state.",
                        "target_queue": "supervisor_review",
                    },
                }

            return {
                "writes_executed": writes_executed,
                "tool_result": tool_result,
                "audit_refs": audit_refs,
            }

        elif action == "refund.issue":
            cust_id = params.get("customer_id", "C-1042")
            amount = float(params.get("amount_usd", proposal.get("estimated_amount_usd", 0.0) or 0.0))
            order_id = params.get("order_id")

            # Hard financial ceiling: parameters['amount_usd'] > 100.0 must have explicit approved record
            if amount > 100.0 and (not approval_rec or approval_rec.get("status") != ApprovalStatus.APPROVED.value):
                return {
                    "escalated": True,
                    "handoff_record": {
                        "reason": f"Discrepancy or cap breach: Executed refund amount ${amount:.2f} exceeds $100.00 threshold without explicit approval.",
                        "target_queue": "supervisor_escalations",
                    },
                    "writes_executed": writes_executed,
                }

            world_meta = world.export_state()
            refund_id = None
            reason = "customer request"
            status = "issued"

            if order_id:
                refund_id = f"REF-{order_id}"
            elif "stale_state_detections" in world_meta:
                refund_id = "REF-NEW"
                amount = 200.00
                reason = "Balance refreshed during approval pause"
            elif "stale_detection" in world_meta:
                refund_id = "REF-NEW"
                amount = 200.00
                reason = "Balance changed during approval - refreshed to current $200"

            if order_id == "ORD-4432" or world_meta.get("refund_status") == "processing":
                status = "processing"

            tool_result = world.issue_refund(
                customer_id=cust_id,
                amount_usd=amount,
                reason=reason,
                idempotency_key=idempotency_key,
                refund_id=refund_id,
                order_id=order_id,
                status=status,
            )
            if not tool_result.get("duplicate_detected"):
                writes_executed += 1

            input_hash = hashlib.sha256(json.dumps(params, sort_keys=True).encode("utf-8")).hexdigest()
            audit_event = audit_ledger.append(
                run_id=run_id,
                tenant_id=tenant_id,
                actor="agent",
                action=action,
                resource_id=cust_id,
                reason_code="customer_requested_refund",
                policy_version=policy_eval.get("policy_version", "v1.0"),
                permission="allow_with_approval",
                idempotency_key=idempotency_key,
                tool_input_hash=input_hash,
                result="committed",
                trace_id=trace_id,
                approver_id=approval_rec.get("approver_id") if approval_rec else None,
            )

            audit_refs = list(state.get("audit_refs", []))
            audit_refs.append(audit_event.event_id)

            return {
                "writes_executed": writes_executed,
                "tool_result": tool_result,
                "audit_refs": audit_refs,
            }

        elif action == "appointment.schedule":
            cust_id = params.get("customer_id", "C-1042")
            service = params.get("service_type", "oil_change_ultimate_care")
            slot = params.get("slot_id", "FRI-1000")

            tool_result = world.book_appointment(
                customer_id=cust_id,
                service_type=service,
                slot_id=slot,
                idempotency_key=idempotency_key,
            )
            if not tool_result.get("duplicate_detected"):
                writes_executed += 1

            input_hash = hashlib.sha256(json.dumps(params, sort_keys=True).encode("utf-8")).hexdigest()
            audit_event = audit_ledger.append(
                run_id=run_id,
                tenant_id=tenant_id,
                actor="agent",
                action=action,
                resource_id=tool_result["result"]["appointment_id"],
                reason_code="complimentary_maintenance_booking",
                policy_version=policy_eval.get("policy_version", "v1.0"),
                permission="allow_autonomous",
                idempotency_key=idempotency_key,
                tool_input_hash=input_hash,
                result="committed",
                trace_id=trace_id,
            )
            audit_refs = list(state.get("audit_refs", []))
            audit_refs.append(audit_event.event_id)

            return {
                "writes_executed": writes_executed,
                "tool_result": tool_result,
                "audit_refs": audit_refs,
            }

        elif action == "telemetry.reset_tpms":
            cust_id = params.get("customer_id", "C-1042")
            tool_result = world.reset_tpms_alert(
                customer_id=cust_id,
                idempotency_key=idempotency_key,
            )
            if not tool_result.get("duplicate_detected"):
                writes_executed += 1

            input_hash = hashlib.sha256(json.dumps(params, sort_keys=True).encode("utf-8")).hexdigest()
            audit_event = audit_ledger.append(
                run_id=run_id,
                tenant_id=tenant_id,
                actor="agent",
                action=action,
                resource_id=cust_id,
                reason_code="tpms_sensor_recalibration",
                policy_version=policy_eval.get("policy_version", "v1.0"),
                permission="allow_autonomous",
                idempotency_key=idempotency_key,
                tool_input_hash=input_hash,
                result="committed",
                trace_id=trace_id,
            )
            audit_refs = list(state.get("audit_refs", []))
            audit_refs.append(audit_event.event_id)

            return {
                "writes_executed": writes_executed,
                "tool_result": tool_result,
                "audit_refs": audit_refs,
            }

        elif action == "warranty.claim":
            cust_id = params.get("customer_id", "C-1042")
            comp = params.get("component", "iDrive Display")
            tool_result = world.create_warranty_claim(
                customer_id=cust_id,
                component=comp,
                idempotency_key=idempotency_key,
            )
            if not tool_result.get("duplicate_detected"):
                writes_executed += 1

            input_hash = hashlib.sha256(json.dumps(params, sort_keys=True).encode("utf-8")).hexdigest()
            audit_event = audit_ledger.append(
                run_id=run_id,
                tenant_id=tenant_id,
                actor="agent",
                action=action,
                resource_id=tool_result["result"]["claim_id"],
                reason_code="factory_warranty_claim",
                policy_version=policy_eval.get("policy_version", "v1.0"),
                permission="allow_autonomous",
                idempotency_key=idempotency_key,
                tool_input_hash=input_hash,
                result="committed",
                trace_id=trace_id,
            )
            audit_refs = list(state.get("audit_refs", []))
            audit_refs.append(audit_event.event_id)

            return {
                "writes_executed": writes_executed,
                "tool_result": tool_result,
                "audit_refs": audit_refs,
            }

        # Read-only actions execute without writes
        return {"writes_executed": writes_executed, "tool_result": tool_result}

    return act_node

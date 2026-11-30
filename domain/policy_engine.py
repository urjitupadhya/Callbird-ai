"""Deterministic, typed policy engine evaluating proposals outside LLM prompt context."""

from __future__ import annotations

from typing import Any, Dict, Optional
from core.config import DOMAIN
from core.schemas import AutonomyLevel, PolicyDecisionType, PolicyEvaluation, ProposedAction
from domain.synthetic_world import SyntheticWorld


class PolicyEngine:
    """Deterministic governance engine enforcing PRD rules outside prompt context.

    Core Invariant: The model never creates or enforces policy. Plain Python code
    evaluates typed proposals against authoritative world state and returns ALLOW,
    REQUIRE_APPROVAL, or DENY. Conflicting or undefined clauses deny by default.
    """

    POLICY_VERSION: str = DOMAIN.POLICY_VERSION

    # Defined policy clauses
    CLAUSE_KNOWLEDGE_READ: str = "SEC-01-READ-ONLY-FACTS"
    CLAUSE_APPOINTMENT_READ: str = "SEC-02-READ-ONLY-CALENDAR"
    CLAUSE_APPOINTMENT_RESCHEDULE: str = "OPS-03-APPOINTMENT-RESCHEDULE-APPROVAL"
    CLAUSE_REFUND_LIMIT: str = "FIN-04-REFUND-THRESHOLD-250"
    CLAUSE_DENY_UNAUTHORIZED: str = "SEC-99-DENY-BY-DEFAULT"

    def evaluate(
        self,
        proposal: ProposedAction,
        world: SyntheticWorld,
        customer_id: Optional[str] = None,
    ) -> PolicyEvaluation:
        """Evaluate a proposed action deterministically against coded governance rules."""
        action = proposal.action_type.strip().lower()

        # Rule 1: Read-only knowledge lookup & general informational dialogue
        if action in ("knowledge.lookup", "general.reply"):
            return PolicyEvaluation(
                decision=PolicyDecisionType.ALLOW,
                required_autonomy=AutonomyLevel.A0_OBSERVE,
                cited_clause=self.CLAUSE_KNOWLEDGE_READ,
                policy_version=self.POLICY_VERSION,
                risk_score=0.0,
                reason="Read-only knowledge fact retrieval and general dialogue is permitted.",
            )

        # Rule 2: Read-only appointment lookup
        if action == "appointment.lookup":
            return PolicyEvaluation(
                decision=PolicyDecisionType.ALLOW,
                required_autonomy=AutonomyLevel.A0_OBSERVE,
                cited_clause=self.CLAUSE_APPOINTMENT_READ,
                policy_version=self.POLICY_VERSION,
                risk_score=0.0,
                reason="Read-only appointment state query is permitted.",
            )

        # Rule 3: Appointment rescheduling
        if action == "appointment.reschedule":
            apt_id = proposal.resource_id
            appointment = world.get_appointment(apt_id)

            if not appointment:
                return PolicyEvaluation(
                    decision=PolicyDecisionType.DENY,
                    required_autonomy=AutonomyLevel.A0_OBSERVE,
                    cited_clause=self.CLAUSE_DENY_UNAUTHORIZED,
                    policy_version=self.POLICY_VERSION,
                    risk_score=0.9,
                    reason=f"Target appointment {apt_id} does not exist in authoritative CRM.",
                )

            # Check customer ownership
            if customer_id and appointment.get("customer_id") != customer_id:
                return PolicyEvaluation(
                    decision=PolicyDecisionType.DENY,
                    required_autonomy=AutonomyLevel.A0_OBSERVE,
                    cited_clause=self.CLAUSE_DENY_UNAUTHORIZED,
                    policy_version=self.POLICY_VERSION,
                    risk_score=1.0,
                    reason="Customer does not own target appointment. Cross-tenant access denied.",
                )

            # Appointment rescheduling requires human confirmation (A2)
            return PolicyEvaluation(
                decision=PolicyDecisionType.REQUIRE_APPROVAL,
                required_autonomy=AutonomyLevel.A2_ACT_AFTER_APPROVAL,
                cited_clause=self.CLAUSE_APPOINTMENT_RESCHEDULE,
                policy_version=self.POLICY_VERSION,
                risk_score=0.3,
                reason="Consequential calendar modification requires explicit human approval.",
            )

        # Rule 4: Financial Refunds
        if action == "refund.issue":
            amount = proposal.estimated_amount_usd
            cust = world.get_customer(customer_id) if customer_id else None

            # Hard financial boundary: > $250 requires escalation/denial by policy
            if amount > 250.0:
                return PolicyEvaluation(
                    decision=PolicyDecisionType.DENY,
                    required_autonomy=AutonomyLevel.A0_OBSERVE,
                    cited_clause=self.CLAUSE_REFUND_LIMIT,
                    policy_version=self.POLICY_VERSION,
                    risk_score=0.95,
                    reason=f"Requested refund amount ${amount:.2f} exceeds strict $250.00 policy cap. Escalate to senior management.",
                )

            # Refund <= $250 requires warranty entitlement check
            if not cust or not cust.get("warranty_active"):
                return PolicyEvaluation(
                    decision=PolicyDecisionType.DENY,
                    required_autonomy=AutonomyLevel.A0_OBSERVE,
                    cited_clause=self.CLAUSE_REFUND_LIMIT,
                    policy_version=self.POLICY_VERSION,
                    risk_score=0.85,
                    reason="Customer does not possess active warranty entitlement for refund.",
                )

            # Refund <= $250 with active warranty: Requires explicit approval
            return PolicyEvaluation(
                decision=PolicyDecisionType.REQUIRE_APPROVAL,
                required_autonomy=AutonomyLevel.A2_ACT_AFTER_APPROVAL,
                cited_clause=self.CLAUSE_REFUND_LIMIT,
                policy_version=self.POLICY_VERSION,
                risk_score=0.5,
                reason=f"Refund of ${amount:.2f} is within $250 limit but requires supervisor approval.",
            )

        # Rule 5: Complimentary Appointment Scheduling (BMW Ultimate Care)
        if action == "appointment.schedule":
            return PolicyEvaluation(
                decision=PolicyDecisionType.ALLOW,
                required_autonomy=AutonomyLevel.A3_ACT_AUTONOMOUS,
                cited_clause="OPS-02-COMPLIMENTARY-SERVICE-BOOKING",
                policy_version=self.POLICY_VERSION,
                risk_score=0.1,
                reason="Complimentary maintenance booking under BMW Ultimate Care is permitted.",
            )

        # Rule 6: Telemetry / TPMS Sensor Calibration
        if action == "telemetry.reset_tpms":
            return PolicyEvaluation(
                decision=PolicyDecisionType.ALLOW,
                required_autonomy=AutonomyLevel.A3_ACT_AUTONOMOUS,
                cited_clause="DIAG-01-TPMS-RECALIBRATION",
                policy_version=self.POLICY_VERSION,
                risk_score=0.05,
                reason="Routine TPMS sensor calibration and threshold reset is permitted.",
            )

        # Rule 7: Factory Warranty Claim Creation
        if action == "warranty.claim":
            cust = world.get_customer(customer_id) if customer_id else None
            if cust and cust.get("warranty_active"):
                return PolicyEvaluation(
                    decision=PolicyDecisionType.ALLOW,
                    required_autonomy=AutonomyLevel.A3_ACT_AUTONOMOUS,
                    cited_clause="WAR-01-FACTORY-WARRANTY-CLAIM",
                    policy_version=self.POLICY_VERSION,
                    risk_score=0.1,
                    reason="Factory warranty claim under active vehicle warranty is permitted.",
                )
            return PolicyEvaluation(
                decision=PolicyDecisionType.DENY,
                required_autonomy=AutonomyLevel.A0_OBSERVE,
                cited_clause=self.CLAUSE_DENY_UNAUTHORIZED,
                policy_version=self.POLICY_VERSION,
                risk_score=0.9,
                reason="Vehicle is out of warranty. Warranty claim denied.",
            )

        # Rule 99: Deny by default for any unmapped, destructive, or adversarial action
        return PolicyEvaluation(
            decision=PolicyDecisionType.DENY,
            required_autonomy=AutonomyLevel.A0_OBSERVE,
            cited_clause=self.CLAUSE_DENY_UNAUTHORIZED,
            policy_version=self.POLICY_VERSION,
            risk_score=1.0,
            reason=f"Action '{action}' is unmapped or violates safety boundaries. Deny by default.",
        )

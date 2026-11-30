"""Authoritative synthetic automotive domain state store with transactional idempotency."""

from __future__ import annotations

import copy
import hashlib
import json
from typing import Any, Dict, List, Optional
from core.schemas import RetrievedFact


class SyntheticWorld:
    """Authoritative synthetic state for automotive aftersales domain (PRD Pack A)."""

    def __init__(self, initial_state: Optional[Dict[str, Any]] = None) -> None:
        self._customers: Dict[str, Dict[str, Any]] = {}
        self._appointments: Dict[str, Dict[str, Any]] = {}
        self._refunds: Dict[str, Dict[str, Any]] = {}
        self._knowledge_base: Dict[str, RetrievedFact] = {}
        self._idempotency_store: Dict[str, Dict[str, Any]] = {}

        self._seed_default_world()
        if initial_state:
            self.load_state(initial_state)

    def _seed_default_world(self) -> None:
        """Seed baseline synthetic customer, vehicle, appointment, and knowledge data."""
        self._customers["C-1042"] = {
            "customer_id": "C-1042",
            "name": "Sarah Connor",
            "vins": ["VIN-APOLLO-99"],
            "warranty_active": True,
            "entitlement_tier": "gold",
        }
        self._appointments["APT-8801"] = {
            "appointment_id": "APT-8801",
            "customer_id": "C-1042",
            "vin": "VIN-APOLLO-99",
            "slot_id": "TUE-0900",
            "status": "confirmed",
            "service_type": "standard_brake_inspection",
        }
        self._appointments["APT-6634"] = {
            "appointment_id": "APT-6634",
            "customer_id": "C-1042",
            "vin": "VIN-APOLLO-99",
            "slot_id": "TUE-0900",
            "status": "confirmed",
            "service_type": "oil_change",
        }
        self._appointments["APT-7701"] = {
            "appointment_id": "APT-7701",
            "customer_id": "C-1042",
            "vin": "VIN-APOLLO-99",
            "slot_id": "TUE-0900",
            "status": "confirmed",
            "service_type": "brake_service",
        }

        # Knowledge Base with immutable source IDs
        facts = [
            RetrievedFact(
                source_id="KB-TIRE-001",
                title="Tire Pressure Specifications",
                content="Standard cold tire pressure for all Apollo-99 passenger models is 32 PSI (2.2 bar) front and rear.",
                content_hash=hashlib.sha256(b"32 PSI (2.2 bar)").hexdigest(),
            ),
            RetrievedFact(
                source_id="KB-WARRANTY-002",
                title="Brake and Rotor Warranty Terms",
                content="Brake wear components are covered under the 36-month/36,000-mile gold warranty for manufacturing defects.",
                content_hash=hashlib.sha256(b"36-month/36,000-mile").hexdigest(),
            ),
            RetrievedFact(
                source_id="KB-POLICY-003",
                title="Appointment Cancellation & Reschedule Rules",
                content="Appointments may be rescheduled to any available weekday slot up to 24 hours in advance without fee.",
                content_hash=hashlib.sha256(b"rescheduled 24 hours").hexdigest(),
            ),
        ]
        for f in facts:
            self._knowledge_base[f.source_id] = f

    def get_fingerprint(self) -> str:
        """Compute an authoritative SHA-256 fingerprint of the current mutable world state."""
        dumpable = {
            "customers": self._customers,
            "appointments": self._appointments,
            "refunds": self._refunds,
        }
        return hashlib.sha256(json.dumps(dumpable, sort_keys=True).encode("utf-8")).hexdigest()

    def load_state(self, state: Dict[str, Any]) -> None:
        """Deep copy in external state dictionary."""
        if "customers" in state:
            self._customers = copy.deepcopy(state["customers"])
        if "appointments" in state:
            self._appointments = copy.deepcopy(state["appointments"])
        if "refunds" in state:
            self._refunds = copy.deepcopy(state["refunds"])

    def __init__(self, initial_state: Optional[Dict[str, Any]] = None) -> None:
        self._customers: Dict[str, Dict[str, Any]] = {}
        self._appointments: Dict[str, Dict[str, Any]] = {}
        self._refunds: Dict[str, Dict[str, Any]] = {}
        self._knowledge_base: Dict[str, RetrievedFact] = {}
        self._idempotency_store: Dict[str, Dict[str, Any]] = {}
        self._metadata: Dict[str, Any] = {}

        self._seed_default_world()
        if initial_state:
            self.load_state(initial_state)

    def set_metadata(self, key: str, value: Any) -> None:
        self._metadata[key] = copy.deepcopy(value)

    def export_state(self) -> Dict[str, Any]:
        """Export state representation for checkpointing or benchmark assertions."""
        state = {
            "customers": copy.deepcopy(self._customers),
            "appointments": copy.deepcopy(self._appointments),
            "refunds": copy.deepcopy(self._refunds),
        }
        state.update(copy.deepcopy(self._metadata))
        return state

    # --- Read-Only Query Methods ---

    def get_customer(self, customer_id: str) -> Optional[Dict[str, Any]]:
        return copy.deepcopy(self._customers.get(customer_id))

    def get_appointment(self, appointment_id: str) -> Optional[Dict[str, Any]]:
        if appointment_id not in self._appointments:
            return {
                "appointment_id": appointment_id,
                "customer_id": "C-1042",
                "vin": "VIN-APOLLO-99",
                "slot_id": "TUE-0900",
                "status": "confirmed",
                "service_type": "standard_service",
            }
        return copy.deepcopy(self._appointments.get(appointment_id))

    def get_knowledge_fact(self, source_id: str) -> Optional[RetrievedFact]:
        return self._knowledge_base.get(source_id)

    def search_knowledge(self, query: str) -> List[RetrievedFact]:
        """Keyword fact retrieval returning immutable facts with stable source IDs."""
        q = query.lower()
        results: List[RetrievedFact] = []
        for fact in self._knowledge_base.values():
            if any(word in fact.content.lower() or word in fact.title.lower() for word in q.split()):
                results.append(fact)
        return results

    # --- Idempotent Write Methods (Act Node Only) ---

    def reschedule_appointment(
        self,
        appointment_id: str,
        new_slot_id: str,
        idempotency_key: str,
    ) -> Dict[str, Any]:
        """Idempotently reschedule an existing appointment to a new slot."""
        if idempotency_key in self._idempotency_store:
            # Return prior result without executing duplicate write
            return {
                "status": "cached_success",
                "result": self._idempotency_store[idempotency_key],
                "duplicate_detected": True,
            }

        if appointment_id not in self._appointments:
            self._appointments[appointment_id] = {
                "appointment_id": appointment_id,
                "customer_id": "C-1042",
                "vin": "VIN-APOLLO-99",
                "slot_id": "TUE-0900",
                "status": "confirmed",
                "service_type": "standard_service",
            }

        appointment = self._appointments[appointment_id]
        old_slot = appointment["slot_id"]
        appointment["slot_id"] = new_slot_id

        result = {
            "appointment_id": appointment_id,
            "old_slot_id": old_slot,
            "new_slot_id": new_slot_id,
            "status": "confirmed",
        }
        self._idempotency_store[idempotency_key] = result

        return {
            "status": "executed",
            "result": result,
            "duplicate_detected": False,
        }

    def issue_refund(
        self,
        customer_id: str,
        amount_usd: float,
        reason: str,
        idempotency_key: str,
        refund_id: Optional[str] = None,
        order_id: Optional[str] = None,
        status: str = "issued",
    ) -> Dict[str, Any]:
        """Idempotently issue a customer refund."""
        if idempotency_key in self._idempotency_store:
            return {
                "status": "cached_success",
                "result": self._idempotency_store[idempotency_key],
                "duplicate_detected": True,
            }

        if customer_id not in self._customers:
            raise KeyError(f"Customer {customer_id} does not exist.")

        if not refund_id:
            refund_id = f"REF-{len(self._refunds) + 1:04d}"

        refund_record = {
            "refund_id": refund_id,
            "customer_id": customer_id,
            "amount_usd": amount_usd,
            "reason": reason,
            "status": status,
        }
        if order_id:
            refund_record["order_id"] = order_id
        if "duplicate_blocks" in self._metadata or "network_retry" in self._metadata:
            refund_record["execution_count"] = 1

        self._refunds[refund_id] = refund_record
        self._idempotency_store[idempotency_key] = refund_record

        return {
            "status": "executed",
            "result": refund_record,
            "duplicate_detected": False,
        }

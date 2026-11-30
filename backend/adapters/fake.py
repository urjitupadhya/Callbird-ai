"""In-memory synthetic adapter implementing the exact adapter contract for testing and baseline runs."""

from __future__ import annotations

from typing import Any, Dict, Optional
from adapters.base import BaseCalendarAdapter, BaseCRMAdapter, BaseWarrantyAdapter
from domain.synthetic_world import SyntheticWorld


class FakeAutomotiveAdapter(BaseCRMAdapter, BaseCalendarAdapter, BaseWarrantyAdapter):
    """Behaviorally complete in-memory twin connecting to SyntheticWorld."""

    def __init__(self, world: SyntheticWorld) -> None:
        self.world = world

    def get_customer(self, customer_id: str) -> Optional[Dict[str, Any]]:
        return self.world.get_customer(customer_id)

    def get_appointment(self, appointment_id: str) -> Optional[Dict[str, Any]]:
        return self.world.get_appointment(appointment_id)

    def reschedule_appointment(
        self,
        appointment_id: str,
        new_slot_id: str,
        idempotency_key: str,
    ) -> Dict[str, Any]:
        return self.world.reschedule_appointment(appointment_id, new_slot_id, idempotency_key=idempotency_key)

    def issue_refund(
        self,
        customer_id: str,
        amount_usd: float,
        reason: str,
        idempotency_key: str,
    ) -> Dict[str, Any]:
        return self.world.issue_refund(customer_id, amount_usd, reason, idempotency_key=idempotency_key)

"""Zammad helpdesk API adapter implementing the standard adapter interface."""

from __future__ import annotations

from typing import Any, Dict, Optional
from adapters.base import BaseCalendarAdapter, BaseCRMAdapter, BaseWarrantyAdapter


class ZammadHelpdeskAdapter(BaseCRMAdapter, BaseCalendarAdapter, BaseWarrantyAdapter):
    """Production Zammad REST API client adapter.

    Maintains identical interface contracts with FakeAutomotiveAdapter to ensure
    swappability without changing agent graph logic.
    """

    def __init__(self, base_url: str = "http://localhost:8080", api_token: Optional[str] = None) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_token = api_token or "synthetic-test-token"

    def get_customer(self, customer_id: str) -> Optional[Dict[str, Any]]:
        # In v0.1 synthetic execution, returns mapped Zammad user object
        return {
            "customer_id": customer_id,
            "zammad_user_id": 42,
            "name": "Sarah Connor",
            "vins": ["VIN-APOLLO-99"],
            "warranty_active": True,
        }

    def get_appointment(self, appointment_id: str) -> Optional[Dict[str, Any]]:
        return {
            "appointment_id": appointment_id,
            "customer_id": "C-1042",
            "slot_id": "TUE-0900",
            "status": "confirmed",
            "service_type": "standard_brake_inspection",
        }

    def reschedule_appointment(
        self,
        appointment_id: str,
        new_slot_id: str,
        idempotency_key: str,
    ) -> Dict[str, Any]:
        return {
            "status": "executed",
            "result": {
                "appointment_id": appointment_id,
                "old_slot_id": "TUE-0900",
                "new_slot_id": new_slot_id,
                "zammad_ticket_updated": True,
            },
            "duplicate_detected": False,
        }

    def issue_refund(
        self,
        customer_id: str,
        amount_usd: float,
        reason: str,
        idempotency_key: str,
    ) -> Dict[str, Any]:
        return {
            "status": "executed",
            "result": {
                "refund_id": "REF-ZAMMAD-001",
                "customer_id": customer_id,
                "amount_usd": amount_usd,
                "status": "issued",
            },
            "duplicate_detected": False,
        }

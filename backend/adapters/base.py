"""Abstract Base Adapter contracts for CRM, Calendar, and Helpdesk integrations."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional


class BaseCRMAdapter(ABC):
    """Abstract interface for customer and vehicle records."""

    @abstractmethod
    def get_customer(self, customer_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve authoritative customer snapshot."""
        pass


class BaseCalendarAdapter(ABC):
    """Abstract interface for appointment booking and rescheduling."""

    @abstractmethod
    def get_appointment(self, appointment_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve current appointment status and slot."""
        pass

    @abstractmethod
    def reschedule_appointment(
        self,
        appointment_id: str,
        new_slot_id: str,
        idempotency_key: str,
    ) -> Dict[str, Any]:
        """Idempotently change appointment slot."""
        pass


class BaseWarrantyAdapter(ABC):
    """Abstract interface for warranty entitlements and refunds."""

    @abstractmethod
    def issue_refund(
        self,
        customer_id: str,
        amount_usd: float,
        reason: str,
        idempotency_key: str,
    ) -> Dict[str, Any]:
        """Idempotently issue refund."""
        pass

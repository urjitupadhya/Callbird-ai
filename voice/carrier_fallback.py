"""Multi-carrier telephony failover router for high-availability SIP and WebRTC trunking.
Supports ZIWO (Primary GCC), Twilio (Global Fallback), and Telnyx (Secondary Fallback).
"""

from __future__ import annotations

import enum
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


class CarrierProvider(str, enum.Enum):
    ZIWO = "ziwo"
    TWILIO = "twilio"
    TELNYX = "telnyx"


class CircuitState(str, enum.Enum):
    CLOSED = "CLOSED"       # Normal operation
    OPEN = "OPEN"           # Failed, bypassing carrier
    HALF_OPEN = "HALF_OPEN" # Testing recovery


@dataclass
class CarrierHealth:
    provider: CarrierProvider
    state: CircuitState = CircuitState.CLOSED
    consecutive_failures: int = 0
    failure_threshold: int = 3
    cooldown_seconds: float = 30.0
    last_failure_timestamp: float = 0.0
    total_calls: int = 0
    successful_calls: int = 0
    failed_calls: int = 0

    def record_success(self) -> None:
        self.total_calls += 1
        self.successful_calls += 1
        self.consecutive_failures = 0
        self.state = CircuitState.CLOSED

    def record_failure(self) -> None:
        self.total_calls += 1
        self.failed_calls += 1
        self.consecutive_failures += 1
        self.last_failure_timestamp = time.time()
        if self.consecutive_failures >= self.failure_threshold:
            self.state = CircuitState.OPEN

    def is_available(self) -> bool:
        if self.state == CircuitState.CLOSED:
            return True
        if self.state == CircuitState.OPEN:
            # Check cooldown expiry
            if time.time() - self.last_failure_timestamp > self.cooldown_seconds:
                self.state = CircuitState.HALF_OPEN
                return True
            return False
        if self.state == CircuitState.HALF_OPEN:
            return True
        return False


class MultiCarrierRouter:
    """Manages carrier health, priority failover chains, and resilient outbound/inbound routing."""

    DEFAULT_PRIORITY: List[CarrierProvider] = [
        CarrierProvider.ZIWO,
        CarrierProvider.TWILIO,
        CarrierProvider.TELNYX,
    ]

    def __init__(self, priority_chain: Optional[List[CarrierProvider]] = None) -> None:
        self.priority_chain = priority_chain or list(self.DEFAULT_PRIORITY)
        self.carriers: Dict[CarrierProvider, CarrierHealth] = {
            provider: CarrierHealth(provider=provider) for provider in CarrierProvider
        }

    def get_active_carrier(self) -> CarrierProvider:
        """Select first available carrier in priority chain."""
        for provider in self.priority_chain:
            health = self.carriers[provider]
            if health.is_available():
                return provider
        # If all circuits open, fallback to highest priority
        return self.priority_chain[0]

    def execute_with_failover(
        self,
        action: Callable[[CarrierProvider], Any],
        on_failover: Optional[Callable[[CarrierProvider, Exception], None]] = None,
    ) -> Tuple[CarrierProvider, Any]:
        """Execute a carrier operation with automated multi-carrier fallback."""
        last_exception: Optional[Exception] = None

        for provider in self.priority_chain:
            health = self.carriers[provider]
            if not health.is_available():
                continue

            try:
                result = action(provider)
                health.record_success()
                return provider, result
            except Exception as e:
                health.record_failure()
                last_exception = e
                if on_failover:
                    on_failover(provider, e)

        # If all available failed, raise last exception
        raise RuntimeError(f"All telephony carriers failed. Last error: {last_exception}")

    def get_status_report(self) -> Dict[str, Any]:
        """Export carrier health metrics."""
        return {
            "active_carrier": self.get_active_carrier().value,
            "carriers": {
                p.value: {
                    "state": h.state.value,
                    "consecutive_failures": h.consecutive_failures,
                    "success_rate_pct": round((h.successful_calls / h.total_calls * 100.0), 1) if h.total_calls > 0 else 100.0,
                    "total_calls": h.total_calls,
                }
                for p, h in self.carriers.items()
            },
        }


# Global instance
carrier_router = MultiCarrierRouter()

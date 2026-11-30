"""Enterprise configuration, operational budgets, and strict SLA thresholds."""

from dataclasses import dataclass
from typing import Final


@dataclass(frozen=True)
class OperationalBudget:
    """Hard financial and latency guardrails defined in PRD Section 07/19."""

    MAX_COST_PER_TEXT_TICKET_USD: float = 0.10
    AMBER_COST_THRESHOLD_USD: float = 0.08
    TARGET_COST_USD: float = 0.06

    P95_LATENCY_MAX_SECONDS: float = 30.0
    AMBER_LATENCY_SECONDS: float = 25.0
    TARGET_LATENCY_SECONDS: float = 15.0

    MAX_TRANSIENT_RETRIES: int = 2
    APPROVAL_TIMEOUT_SECONDS: int = 120
    IDEMPOTENCY_TTL_HOURS: int = 72  # Keys retained longer than max approval window


@dataclass(frozen=True)
class DomainConstants:
    """Fixed domain identifiers and policy versions."""

    POLICY_VERSION: str = "aftersales-v1.3"
    SUPPORTED_LANGUAGES: tuple = ("en", "hi", "de")
    DEFAULT_TENANT: str = "acme-aftersales-auto"
    KB_TIRE_PRESSURE_ID: str = "KB-TIRE-001"
    KB_WARRANTY_TERMS_ID: str = "KB-WARRANTY-002"


CONFIG: Final[OperationalBudget] = OperationalBudget()
DOMAIN: Final[DomainConstants] = DomainConstants()

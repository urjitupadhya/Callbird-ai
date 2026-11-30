"""Multi-tenant support for Voive Agent SaaS platform.

Provides tenant isolation, per-tenant configuration, and usage tracking.
"""

from dataclasses import dataclass, asdict
from typing import Optional, Dict, Any
from datetime import datetime
import json
import os
import logging

try:
    from core.database import get_db_manager, TenantModel
except ImportError:
    get_db_manager = None
    TenantModel = None

logger = logging.getLogger(__name__)


@dataclass
class TenantPlan:
    """Subscription plan configuration."""
    name: str  # "starter", "professional", "enterprise"
    max_calls_per_month: int
    max_concurrent_calls: int
    max_voice_minutes: int
    features: list[str]
    price_per_month: float


# Plan configurations
PLANS = {
    "free": TenantPlan(
        name="free",
        max_calls_per_month=100,
        max_concurrent_calls=1,
        max_voice_minutes=300,  # 5 minutes per call × 60 calls
        features=["basic_voices", "hindi", "english"],
        price_per_month=0.0
    ),
    "starter": TenantPlan(
        name="starter",
        max_calls_per_month=1000,
        max_concurrent_calls=5,
        max_voice_minutes=3000,  # 50 hours
        features=["all_voices", "multilingual", "analytics", "api_access"],
        price_per_month=99.0
    ),
    "professional": TenantPlan(
        name="professional",
        max_calls_per_month=10000,
        max_concurrent_calls=20,
        max_voice_minutes=30000,  # 500 hours
        features=[
            "all_voices", "multilingual", "advanced_analytics",
            "api_access", "whatsapp", "priority_support"
        ],
        price_per_month=299.0
    ),
    "enterprise": TenantPlan(
        name="enterprise",
        max_calls_per_month=999999,
        max_concurrent_calls=100,
        max_voice_minutes=999999,
        features=[
            "all_voices", "multilingual", "custom_voices",
            "advanced_analytics", "api_access", "whatsapp",
            "sms", "dedicated_support", "sla_guarantee"
        ],
        price_per_month=999.0
    )
}


@dataclass
class Tenant:
    """Tenant/customer organization."""
    
    tenant_id: str
    name: str
    plan: str  # "free", "starter", "professional", "enterprise"
    api_key: str
    created_at: datetime
    
    # Usage tracking
    calls_this_month: int = 0
    minutes_this_month: float = 0.0
    current_concurrent_calls: int = 0
    
    # Configuration
    preferred_voice: Optional[str] = None
    default_language: str = "en"
    webhook_url: Optional[str] = None
    
    # Status
    is_active: bool = True
    stripe_customer_id: Optional[str] = None
    
    def get_plan(self) -> TenantPlan:
        """Get plan configuration."""
        return PLANS.get(self.plan, PLANS["free"])
    
    def can_make_call(self) -> tuple[bool, Optional[str]]:
        """Check if tenant can make a call.
        
        Returns:
            (can_call, reason_if_not)
        """
        if not self.is_active:
            return False, "Account is inactive"
        
        plan = self.get_plan()
        
        # Check monthly limit
        if self.calls_this_month >= plan.max_calls_per_month:
            return False, f"Monthly limit reached ({plan.max_calls_per_month} calls)"
        
        # Check concurrent calls
        if self.current_concurrent_calls >= plan.max_concurrent_calls:
            return False, f"Concurrent call limit reached ({plan.max_concurrent_calls})"
        
        # Check minutes
        if self.minutes_this_month >= plan.max_voice_minutes:
            return False, f"Monthly minutes exhausted ({plan.max_voice_minutes} min)"
        
        return True, None
    
    def has_feature(self, feature: str) -> bool:
        """Check if tenant has access to a feature."""
        plan = self.get_plan()
        return feature in plan.features
    
    def record_call(self, duration_minutes: float):
        """Record a completed call."""
        self.calls_this_month += 1
        self.minutes_this_month += duration_minutes
        logger.info(f"Tenant {self.tenant_id} call recorded: {duration_minutes:.2f} min")
    
    def start_call(self):
        """Mark call as started."""
        self.current_concurrent_calls += 1
    
    def end_call(self):
        """Mark call as ended."""
        self.current_concurrent_calls = max(0, self.current_concurrent_calls - 1)
    
    def get_usage_stats(self) -> Dict[str, Any]:
        """Get current usage statistics."""
        plan = self.get_plan()
        
        return {
            "tenant_id": self.tenant_id,
            "plan": self.plan,
            "usage": {
                "calls": {
                    "used": self.calls_this_month,
                    "limit": plan.max_calls_per_month,
                    "percentage": (self.calls_this_month / plan.max_calls_per_month * 100)
                                   if plan.max_calls_per_month > 0 else 0
                },
                "minutes": {
                    "used": round(self.minutes_this_month, 2),
                    "limit": plan.max_voice_minutes,
                    "percentage": (self.minutes_this_month / plan.max_voice_minutes * 100)
                                   if plan.max_voice_minutes > 0 else 0
                },
                "concurrent_calls": {
                    "current": self.current_concurrent_calls,
                    "limit": plan.max_concurrent_calls
                }
            },
            "features": plan.features,
            "is_active": self.is_active
        }


class TenantManager:
    """Manage tenants with in-memory caching and persistent JSON storage."""
    
    def __init__(self, storage_path: Optional[str] = None):
        self.tenants: Dict[str, Tenant] = {}
        self.api_key_to_tenant: Dict[str, str] = {}
        default_persist = "true" if os.getenv("ENVIRONMENT", "development").lower() == "production" else "false"
        self.persist_enabled = bool(storage_path) or os.getenv("PERSIST_TENANTS", default_persist).lower() in ("true", "1")
        self.storage_path = storage_path or os.getenv("TENANT_STORAGE_PATH", "data/tenants.json")
        
        # Load from disk if persistence is enabled, else create default demo tenant
        if self.persist_enabled:
            self._load_from_storage()
        if "demo_tenant_001" not in self.tenants and os.getenv("ENVIRONMENT", "development").lower() != "production":
            self._create_demo_tenant()

    def _load_from_storage(self):
        """Load persisted tenants from database or disk."""
        if get_db_manager and TenantModel is not None:
            try:
                db = get_db_manager()
                if db and db.is_available:
                    with db.session_scope() as session:
                        if session:
                            db_tenants = session.query(TenantModel).all()
                            for t in db_tenants:
                                tenant = Tenant(
                                    tenant_id=t.tenant_id,
                                    name=t.name,
                                    plan=t.plan,
                                    api_key=t.api_key,
                                    created_at=t.created_at or datetime.now(),
                                    calls_this_month=t.calls_this_month or 0,
                                    minutes_this_month=t.minutes_this_month or 0.0,
                                    current_concurrent_calls=0,
                                    preferred_voice=t.preferred_voice,
                                    default_language=t.default_language or "en",
                                    webhook_url=t.webhook_url,
                                    is_active=t.is_active,
                                    stripe_customer_id=t.stripe_customer_id,
                                )
                                self.tenants[tenant.tenant_id] = tenant
                                self.api_key_to_tenant[tenant.api_key] = tenant.tenant_id
                            if db_tenants:
                                logger.info(f"Loaded {len(db_tenants)} tenants from database")
                                return
            except Exception as e:
                logger.warning(f"Could not load tenants from DB: {e}")

        if not os.path.exists(self.storage_path):
            return
        try:
            with open(self.storage_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            for t_data in data:
                created_at = datetime.fromisoformat(t_data.get("created_at")) if t_data.get("created_at") else datetime.now()
                tenant = Tenant(
                    tenant_id=t_data["tenant_id"],
                    name=t_data["name"],
                    plan=t_data["plan"],
                    api_key=t_data["api_key"],
                    created_at=created_at,
                    calls_this_month=t_data.get("calls_this_month", 0),
                    minutes_this_month=t_data.get("minutes_this_month", 0.0),
                    current_concurrent_calls=0,  # Reset concurrent calls on boot
                    preferred_voice=t_data.get("preferred_voice"),
                    default_language=t_data.get("default_language", "en"),
                    webhook_url=t_data.get("webhook_url"),
                    is_active=t_data.get("is_active", True),
                    stripe_customer_id=t_data.get("stripe_customer_id"),
                )
                self.tenants[tenant.tenant_id] = tenant
                self.api_key_to_tenant[tenant.api_key] = tenant.tenant_id
            logger.info(f"Loaded {len(self.tenants)} tenants from persistent storage ({self.storage_path})")
        except Exception as e:
            logger.warning(f"Could not load tenants from storage {self.storage_path}: {e}")

    def _save_to_storage(self):
        """Persist tenants to database and disk."""
        if get_db_manager and TenantModel is not None:
            try:
                db = get_db_manager()
                if db and db.is_available:
                    with db.session_scope() as session:
                        if session:
                            for t in self.tenants.values():
                                existing = session.query(TenantModel).filter_by(tenant_id=t.tenant_id).first()
                                if existing:
                                    existing.name = t.name
                                    existing.plan = t.plan
                                    existing.api_key = t.api_key
                                    existing.calls_this_month = t.calls_this_month
                                    existing.minutes_this_month = t.minutes_this_month
                                    existing.preferred_voice = t.preferred_voice
                                    existing.default_language = t.default_language
                                    existing.webhook_url = t.webhook_url
                                    existing.is_active = t.is_active
                                    existing.stripe_customer_id = t.stripe_customer_id
                                else:
                                    new_tenant = TenantModel(
                                        tenant_id=t.tenant_id,
                                        name=t.name,
                                        plan=t.plan,
                                        api_key=t.api_key,
                                        calls_this_month=t.calls_this_month,
                                        minutes_this_month=t.minutes_this_month,
                                        preferred_voice=t.preferred_voice,
                                        default_language=t.default_language,
                                        webhook_url=t.webhook_url,
                                        is_active=t.is_active,
                                        stripe_customer_id=t.stripe_customer_id,
                                        created_at=t.created_at,
                                    )
                                    session.add(new_tenant)
            except Exception as e:
                logger.warning(f"Could not persist tenants to DB: {e}")

        if not getattr(self, "persist_enabled", False):
            return
        try:
            os.makedirs(os.path.dirname(os.path.abspath(self.storage_path)), exist_ok=True)
            export_list = []
            for t in self.tenants.values():
                d = {
                    "tenant_id": t.tenant_id,
                    "name": t.name,
                    "plan": t.plan,
                    "api_key": t.api_key,
                    "created_at": t.created_at.isoformat(),
                    "calls_this_month": t.calls_this_month,
                    "minutes_this_month": t.minutes_this_month,
                    "preferred_voice": t.preferred_voice,
                    "default_language": t.default_language,
                    "webhook_url": t.webhook_url,
                    "is_active": t.is_active,
                    "stripe_customer_id": t.stripe_customer_id,
                }
                export_list.append(d)
            with open(self.storage_path, "w", encoding="utf-8") as f:
                json.dump(export_list, f, indent=2)
        except Exception as e:
            logger.warning(f"Could not save tenants to storage {self.storage_path}: {e}")
    
    def _create_demo_tenant(self):
        """Create a demo tenant for testing."""
        demo = Tenant(
            tenant_id="demo_tenant_001",
            name="Demo Organization",
            plan="professional",
            api_key="demo_api_key_12345",
            created_at=datetime.now()
        )
        self.add_tenant(demo)
    
    def add_tenant(self, tenant: Tenant):
        """Add a tenant."""
        self.tenants[tenant.tenant_id] = tenant
        self.api_key_to_tenant[tenant.api_key] = tenant.tenant_id
        logger.info(f"Added tenant: {tenant.tenant_id} ({tenant.plan})")
        self._save_to_storage()
    
    def get_tenant(self, tenant_id: str) -> Optional[Tenant]:
        """Get tenant by ID."""
        return self.tenants.get(tenant_id)
    
    def get_tenant_by_api_key(self, api_key: str) -> Optional[Tenant]:
        """Get tenant by API key."""
        tenant_id = self.api_key_to_tenant.get(api_key)
        if tenant_id:
            return self.tenants.get(tenant_id)
        return None
    
    def list_tenants(self) -> list[Tenant]:
        """List all tenants."""
        return list(self.tenants.values())
    
    def get_total_usage(self) -> Dict[str, Any]:
        """Get aggregate usage across all tenants."""
        total_calls = sum(t.calls_this_month for t in self.tenants.values())
        total_minutes = sum(t.minutes_this_month for t in self.tenants.values())
        active_calls = sum(t.current_concurrent_calls for t in self.tenants.values())
        
        return {
            "total_tenants": len(self.tenants),
            "active_tenants": sum(1 for t in self.tenants.values() if t.is_active),
            "total_calls_this_month": total_calls,
            "total_minutes_this_month": round(total_minutes, 2),
            "current_concurrent_calls": active_calls,
            "plans": {
                plan: sum(1 for t in self.tenants.values() if t.plan == plan)
                for plan in PLANS.keys()
            }
        }


# Global tenant manager instance
_tenant_manager: Optional[TenantManager] = None


def get_tenant_manager() -> TenantManager:
    """Get global tenant manager instance."""
    global _tenant_manager
    if _tenant_manager is None:
        _tenant_manager = TenantManager()
    return _tenant_manager

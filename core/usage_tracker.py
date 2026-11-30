"""Usage Tracking for Billing

Tracks call usage per user for:
- Monthly call counts
- Concurrent call limits
- Duration tracking
- Cost calculation
- Stripe metered billing integration
"""

import logging
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
from collections import defaultdict
import asyncio

from core.pricing import check_call_limit, check_concurrent_limit, check_duration_limit
from core.stripe_client import get_stripe_client

try:
    from core.database import get_db_manager, UsageRecordModel
except ImportError:
    get_db_manager = None
    UsageRecordModel = None

try:
    from core.redis_client import get_redis_client
except ImportError:
    get_redis_client = None

logger = logging.getLogger(__name__)


class UsageTracker:
    """Tracks usage for billing and enforcement."""
    
    def __init__(self):
        """Initialize usage tracker."""
        # In-memory storage (replace with Redis/DB in production)
        self.user_usage: Dict[str, Dict[str, Any]] = defaultdict(lambda: {
            "calls_this_month": 0,
            "active_calls": 0,
            "total_calls": 0,
            "total_duration_seconds": 0,
            "total_cost": 0.0,
            "current_period_start": datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0),
            "calls": []  # Recent call history
        })
        
        self.stripe_client = get_stripe_client()
        logger.info("Usage tracker initialized")
    
    def start_call(self, user_id: str, tier: str, call_id: str) -> Dict[str, Any]:
        """Record call start and check limits.
        
        Args:
            user_id: User identifier
            tier: User's pricing tier
            call_id: Unique call identifier
            
        Returns:
            Dict with allowed status and reason if blocked
        """
        usage = self.user_usage[user_id]
        
        # Check if we need to reset monthly counter
        current_period = datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        if usage["current_period_start"] < current_period:
            logger.info(f"Resetting monthly counter for user {user_id}")
            usage["calls_this_month"] = 0
            usage["current_period_start"] = current_period
        
        # Check monthly limit
        if not check_call_limit(tier, usage["calls_this_month"]):
            logger.warning(f"User {user_id} exceeded monthly call limit")
            return {
                "allowed": False,
                "reason": "monthly_limit_exceeded",
                "message": "You have exceeded your monthly call limit. Please upgrade your plan."
            }
        
        # Check concurrent limit
        if not check_concurrent_limit(tier, usage["active_calls"]):
            logger.warning(f"User {user_id} exceeded concurrent call limit")
            return {
                "allowed": False,
                "reason": "concurrent_limit_exceeded",
                "message": "You have reached your concurrent call limit. Please wait for an active call to end."
            }
        
        # Allow call
        usage["active_calls"] += 1
        usage["calls_this_month"] += 1
        usage["total_calls"] += 1
        
        # Record call start
        call_record = {
            "call_id": call_id,
            "start_time": datetime.now(),
            "end_time": None,
            "duration_seconds": 0,
            "cost": 0.0
        }
        usage["calls"].append(call_record)
        
        # Keep only last 100 calls
        if len(usage["calls"]) > 100:
            usage["calls"] = usage["calls"][-100:]
        
        logger.info(f"Call started for user {user_id}: {call_id}")
        
        return {
            "allowed": True,
            "calls_remaining": self._get_calls_remaining(tier, usage["calls_this_month"]),
            "concurrent_remaining": self._get_concurrent_remaining(tier, usage["active_calls"])
        }
    
    def end_call(
        self,
        user_id: str,
        call_id: str,
        duration_seconds: int,
        cost: float = 0.000305
    ) -> Dict[str, Any]:
        """Record call end and update usage.
        
        Args:
            user_id: User identifier
            call_id: Unique call identifier
            duration_seconds: Call duration in seconds
            cost: Cost of the call
            
        Returns:
            Dict with updated usage stats
        """
        usage = self.user_usage[user_id]
        
        # Decrement active calls
        usage["active_calls"] = max(0, usage["active_calls"] - 1)
        
        # Update totals
        usage["total_duration_seconds"] += duration_seconds
        usage["total_cost"] += cost
        
        # Update call record
        for call in reversed(usage["calls"]):
            if call["call_id"] == call_id and call["end_time"] is None:
                call["end_time"] = datetime.now()
                call["duration_seconds"] = duration_seconds
                call["cost"] = cost
                break
        
        logger.info(f"Call ended for user {user_id}: {call_id} (duration: {duration_seconds}s)")
        
        return {
            "call_id": call_id,
            "duration_seconds": duration_seconds,
            "cost": cost,
            "total_calls_this_month": usage["calls_this_month"],
            "active_calls": usage["active_calls"]
        }
    
    async def report_usage_to_stripe(
        self,
        user_id: str,
        subscription_item_id: str,
        quantity: int
    ) -> bool:
        """Report usage to Stripe for metered billing.
        
        Args:
            user_id: User identifier
            subscription_item_id: Stripe subscription item ID
            quantity: Usage quantity (number of calls)
            
        Returns:
            True if successful, False otherwise
        """
        try:
            usage_record = self.stripe_client.create_usage_record(
                subscription_item_id=subscription_item_id,
                quantity=quantity,
                action="increment"
            )
            
            if usage_record:
                logger.info(f"Reported {quantity} calls to Stripe for user {user_id}")
                return True
            else:
                logger.error(f"Failed to report usage to Stripe for user {user_id}")
                return False
                
        except Exception as e:
            logger.error(f"Error reporting usage to Stripe: {e}")
            return False
    
    def get_usage(self, user_id: str) -> Dict[str, Any]:
        """Get current usage stats for a user.
        
        Args:
            user_id: User identifier
            
        Returns:
            Dict with usage statistics
        """
        usage = self.user_usage[user_id]
        
        res = {
            "user_id": user_id,
            "calls_this_month": usage["calls_this_month"],
            "active_calls": usage["active_calls"],
            "total_calls": usage["total_calls"],
            "total_duration_seconds": usage["total_duration_seconds"],
            "total_cost": usage["total_cost"],
            "current_period_start": usage["current_period_start"].isoformat(),
            "recent_calls": []
        }
        for s_name, s_data in usage.get("services", {}).items():
            res[s_name] = {"quantity": s_data["quantity"], "cost": s_data["cost"]}
        return res
        if False:
            return {
                "user_id": user_id,
            "calls_this_month": usage["calls_this_month"],
            "active_calls": usage["active_calls"],
            "total_calls": usage["total_calls"],
            "total_duration_seconds": usage["total_duration_seconds"],
            "total_cost": usage["total_cost"],
            "current_period_start": usage["current_period_start"].isoformat(),
            "recent_calls": [
                {
                    "call_id": call["call_id"],
                    "start_time": call["start_time"].isoformat(),
                    "end_time": call["end_time"].isoformat() if call["end_time"] else None,
                    "duration_seconds": call["duration_seconds"],
                    "cost": call["cost"]
                }
                for call in usage["calls"][-10:]  # Last 10 calls
            ]
        }
    
    def get_all_users_usage(self) -> Dict[str, Dict[str, Any]]:
        """Get usage stats for all users.
        
        Returns:
            Dict mapping user_id to usage stats
        """
        return {
            user_id: self.get_usage(user_id)
            for user_id in self.user_usage.keys()
        }
    
    def _get_calls_remaining(self, tier: str, calls_used: int) -> Optional[int]:
        """Get number of calls remaining in current period.
        
        Args:
            tier: Pricing tier
            calls_used: Calls used this month
            
        Returns:
            Number of calls remaining or None if unlimited
        """
        from core.pricing import get_tier_limits
        limits = get_tier_limits(tier)
        max_calls = limits["max_calls_per_month"]
        
        if max_calls == -1:
            return None  # Unlimited
        
        return max(0, max_calls - calls_used)
    
    def _get_concurrent_remaining(self, tier: str, active_calls: int) -> int:
        """Get number of concurrent calls remaining.
        
        Args:
            tier: Pricing tier
            active_calls: Currently active calls
            
        Returns:
            Number of concurrent slots remaining
        """
        from core.pricing import get_tier_limits
        limits = get_tier_limits(tier)
        max_concurrent = limits["max_concurrent_calls"]
        
        return max(0, max_concurrent - active_calls)
    
    
    def record_usage(self, tenant_id: str, service: str = "voice_call", quantity: float = 1, cost: float = 0.0, timestamp = None):
        """Record usage for a specific tenant and service."""
        if tenant_id not in self.user_usage:
            self.user_usage[tenant_id] = {
                "calls_this_month": 0,
                "active_calls": 0,
                "total_calls": 0,
                "total_duration_seconds": 0,
                "total_cost": 0.0,
                "current_period_start": datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0),
                "calls": [],
                "services": {}
            }
        usage = self.user_usage[tenant_id]
        if "services" not in usage:
            usage["services"] = {}
        if service not in usage["services"]:
            usage["services"][service] = {"quantity": 0, "cost": 0.0, "records": []}
        usage["services"][service]["quantity"] += quantity
        usage["services"][service]["cost"] = round(usage["services"][service]["cost"] + cost, 4)
        usage["services"][service]["records"].append({
            "quantity": quantity,
            "cost": cost,
            "timestamp": timestamp or datetime.now()
        })
        if service in ["voice_call", "voice_calls"]:
            usage["calls_this_month"] += int(quantity)
            usage["total_calls"] += int(quantity)
        usage["total_cost"] = round(usage["total_cost"] + cost, 4)

        # Distribute counter increments to Redis if available
        if get_redis_client:
            try:
                r = get_redis_client()
                if r:
                    r.hincrbyfloat(f"usage:{tenant_id}:{service}", "quantity", quantity)
                    r.hincrbyfloat(f"usage:{tenant_id}:{service}", "cost", cost)
            except Exception as e:
                logger.debug(f"Redis usage increment error: {e}")

        # Persist record to relational DB if available
        if get_db_manager and UsageRecordModel is not None:
            try:
                db = get_db_manager()
                if db and db.is_available:
                    with db.session_scope() as session:
                        if session:
                            rec = UsageRecordModel(
                                tenant_id=tenant_id,
                                service=service,
                                quantity=float(quantity),
                                cost=float(cost),
                                timestamp=timestamp or datetime.now(),
                            )
                            session.add(rec)
            except Exception as e:
                logger.debug(f"DB usage record insert error: {e}")

    def get_total_cost(self, tenant_id: str) -> float:
        if tenant_id in self.user_usage:
            return round(self.user_usage[tenant_id]["total_cost"], 2)
        return 0.0

    def get_usage_by_period(self, tenant_id: str, start_date, end_date) -> dict:
        if tenant_id not in self.user_usage:
            return {"total_calls": 0, "total_cost": 0.0}
        usage = self.user_usage[tenant_id]
        total_calls = 0
        total_cost = 0.0
        for s_name, s_data in usage.get("services", {}).items():
            for rec in s_data.get("records", []):
                t = rec["timestamp"]
                if start_date <= t <= end_date:
                    if s_name in ["voice_call", "voice_calls"]:
                        total_calls += int(rec["quantity"])
                    total_cost += rec["cost"]
        return {"total_calls": total_calls, "total_cost": round(total_cost, 2)}

    def is_over_quota(self, tenant_id: str, quota: float) -> bool:
        if tenant_id not in self.user_usage:
            return False
        serv = self.user_usage[tenant_id].get("services", {})
        count = serv.get("voice_call", {}).get("quantity", 0) or self.user_usage[tenant_id]["calls_this_month"]
        return count > quota

    def get_remaining_quota(self, tenant_id: str, total_quota: float) -> float:
        total_cost = self.get_total_cost(tenant_id)
        return max(0.0, round(total_quota - total_cost, 2))

    def get_quota_percentage(self, tenant_id: str, quota: float) -> float:
        if quota <= 0:
            return 0.0
        if tenant_id not in self.user_usage:
            return 0.0
        serv = self.user_usage[tenant_id].get("services", {})
        calls = serv.get("voice_call", {}).get("quantity", 0) or self.user_usage[tenant_id]["calls_this_month"]
        return round(calls / quota, 2)

    def reset_user_usage(self, user_id: str):
        """Reset usage for a user (for testing or billing period reset).
        
        Args:
            user_id: User identifier
        """
        if user_id in self.user_usage:
            self.user_usage[user_id]["calls_this_month"] = 0
            self.user_usage[user_id]["current_period_start"] = datetime.now().replace(
                day=1, hour=0, minute=0, second=0, microsecond=0
            )
            logger.info(f"Reset usage for user {user_id}")


# Global instance
_usage_tracker = None


def get_usage_tracker() -> UsageTracker:
    """Get or create the global usage tracker instance."""
    global _usage_tracker
    if _usage_tracker is None:
        _usage_tracker = UsageTracker()
    return _usage_tracker

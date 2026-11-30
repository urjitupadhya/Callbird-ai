"""Admin API Routes

Administrative endpoints for:
- User management
- Platform statistics
- Usage analytics
- System monitoring

Requires admin authentication via API key.
"""

from fastapi import APIRouter, HTTPException, Depends, Header
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
import logging
import os
from datetime import datetime, timedelta

from core.usage_tracker import get_usage_tracker
from core.pricing import get_tier_limits, PRICING_TIERS
from core.security import require_admin_key

logger = logging.getLogger(__name__)

router = APIRouter()


# Admin authentication
async def verify_admin_key(x_admin_key: Optional[str] = Header(None)) -> bool:
    """Verify admin API key.
    
    Args:
        x_admin_key: Admin API key from header
        
    Returns:
        True if valid
        
    Raises:
        HTTPException if invalid
    """
    return await require_admin_key(x_admin_key)


# Request/Response models
class UpdateUserRequest(BaseModel):
    """Request to update user settings."""
    tier: Optional[str] = None
    max_calls_override: Optional[int] = None
    max_concurrent_override: Optional[int] = None
    status: Optional[str] = None  # active, suspended, deleted


class ImpersonateUserRequest(BaseModel):
    """Request to impersonate a user."""
    duration_minutes: int = 60


# Mock user database (replace with real database in production)
class UserDatabase:
    """Mock user database for demonstration."""
    
    def __init__(self):
        self.users: Dict[str, Dict[str, Any]] = {
            "user_demo_001": {
                "user_id": "user_demo_001",
                "email": "demo@voiveagent.com",
                "name": "Demo User",
                "tier": "starter",
                "status": "active",
                "created_at": datetime.now() - timedelta(days=30),
                "stripe_customer_id": "cus_demo001"
            },
            "user_demo_002": {
                "user_id": "user_demo_002",
                "email": "pro@voiveagent.com",
                "name": "Pro User",
                "tier": "professional",
                "status": "active",
                "created_at": datetime.now() - timedelta(days=60),
                "stripe_customer_id": "cus_demo002"
            }
        }
    
    def get_all(self, skip: int = 0, limit: int = 100) -> List[Dict[str, Any]]:
        """Get all users with pagination."""
        users = list(self.users.values())
        return users[skip:skip + limit]
    
    def get(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get user by ID."""
        return self.users.get(user_id)
    
    def update(self, user_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Update user."""
        if user_id not in self.users:
            return None
        self.users[user_id].update(updates)
        return self.users[user_id]
    
    def delete(self, user_id: str) -> bool:
        """Soft delete user."""
        if user_id not in self.users:
            return False
        self.users[user_id]["status"] = "deleted"
        self.users[user_id]["deleted_at"] = datetime.now()
        return True
    
    def count(self) -> int:
        """Get total user count."""
        return len(self.users)


user_db = UserDatabase()


# ═══════════════════════════════════════════════════════════════════════════
# USER MANAGEMENT
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/users", dependencies=[Depends(verify_admin_key)])
async def list_users(skip: int = 0, limit: int = 100):
    """List all users with pagination.
    
    Args:
        skip: Number of users to skip
        limit: Maximum number of users to return
        
    Returns:
        List of users with basic info
    """
    users = user_db.get_all(skip, limit)
    total = user_db.count()
    
    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        "users": users
    }


@router.get("/users/{user_id}", dependencies=[Depends(verify_admin_key)])
async def get_user_details(user_id: str):
    """Get detailed user information including usage stats.
    
    Args:
        user_id: User identifier
        
    Returns:
        User details with usage statistics
    """
    user = user_db.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Get usage stats
    usage_tracker = get_usage_tracker()
    usage = usage_tracker.get_usage(user_id)
    
    # Get tier limits
    tier_limits = get_tier_limits(user["tier"])
    
    return {
        **user,
        "created_at": user["created_at"].isoformat(),
        "usage": usage,
        "tier_limits": tier_limits
    }


@router.put("/users/{user_id}", dependencies=[Depends(verify_admin_key)])
async def update_user(user_id: str, request: UpdateUserRequest):
    """Update user tier, limits, or status.
    
    Args:
        user_id: User identifier
        request: Update parameters
        
    Returns:
        Updated user details
    """
    user = user_db.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    updates = {}
    if request.tier:
        # Validate tier
        if request.tier not in PRICING_TIERS:
            raise HTTPException(status_code=400, detail=f"Invalid tier: {request.tier}")
        updates["tier"] = request.tier
        logger.info(f"Updated user {user_id} tier to {request.tier}")
    
    if request.max_calls_override is not None:
        updates["max_calls_override"] = request.max_calls_override
    
    if request.max_concurrent_override is not None:
        updates["max_concurrent_override"] = request.max_concurrent_override
    
    if request.status:
        if request.status not in ["active", "suspended", "deleted"]:
            raise HTTPException(status_code=400, detail=f"Invalid status: {request.status}")
        updates["status"] = request.status
        logger.info(f"Updated user {user_id} status to {request.status}")
    
    updated_user = user_db.update(user_id, updates)
    
    return {
        "user_id": user_id,
        "updated_fields": list(updates.keys()),
        "user": updated_user
    }


@router.delete("/users/{user_id}", dependencies=[Depends(verify_admin_key)])
async def delete_user(user_id: str):
    """Soft delete a user.
    
    Args:
        user_id: User identifier
        
    Returns:
        Deletion confirmation
    """
    success = user_db.delete(user_id)
    
    if not success:
        raise HTTPException(status_code=404, detail="User not found")
    
    logger.warning(f"User {user_id} soft deleted by admin")
    
    return {
        "user_id": user_id,
        "status": "deleted",
        "deleted_at": datetime.now().isoformat()
    }


@router.post("/users/{user_id}/impersonate", dependencies=[Depends(verify_admin_key)])
async def impersonate_user(user_id: str, request: ImpersonateUserRequest):
    """Create short-lived token to impersonate user for debugging.
    
    Args:
        user_id: User identifier
        request: Impersonation parameters
        
    Returns:
        Temporary access token
    """
    user = user_db.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Generate temporary token (in production, use proper JWT)
    import secrets
    token = secrets.token_urlsafe(32)
    expires_at = datetime.now() + timedelta(minutes=request.duration_minutes)
    
    logger.warning(f"Admin impersonating user {user_id} until {expires_at}")
    
    return {
        "user_id": user_id,
        "token": token,
        "expires_at": expires_at.isoformat(),
        "duration_minutes": request.duration_minutes
    }


# ═══════════════════════════════════════════════════════════════════════════
# PLATFORM STATISTICS
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/stats", dependencies=[Depends(verify_admin_key)])
async def get_platform_stats():
    """Get platform-wide statistics.
    
    Returns:
        Platform metrics including users, revenue, usage
    """
    usage_tracker = get_usage_tracker()
    all_usage = usage_tracker.get_all_users_usage()
    
    # Calculate aggregates
    total_users = user_db.count()
    total_calls = sum(usage["total_calls"] for usage in all_usage.values())
    total_calls_this_month = sum(usage["calls_this_month"] for usage in all_usage.values())
    total_cost = sum(usage["total_cost"] for usage in all_usage.values())
    active_calls = sum(usage["active_calls"] for usage in all_usage.values())
    
    # Calculate MRR (Monthly Recurring Revenue)
    mrr = 0.0
    tier_breakdown = {"free": 0, "starter": 0, "professional": 0, "enterprise": 0}
    for user in user_db.get_all():
        tier = user.get("tier", "free")
        tier_breakdown[tier] += 1
        tier_price = PRICING_TIERS[tier]["price_monthly"]
        if tier_price:
            mrr += tier_price
    
    return {
        "timestamp": datetime.now().isoformat(),
        "users": {
            "total": total_users,
            "by_tier": tier_breakdown
        },
        "calls": {
            "total_lifetime": total_calls,
            "total_this_month": total_calls_this_month,
            "active_now": active_calls
        },
        "revenue": {
            "mrr": mrr,
            "total_cost": total_cost,
            "gross_margin": mrr - total_cost if mrr > 0 else 0
        },
        "performance": {
            "avg_cost_per_call": total_cost / total_calls if total_calls > 0 else 0,
            "calls_per_user": total_calls / total_users if total_users > 0 else 0
        }
    }


@router.get("/analytics/usage", dependencies=[Depends(verify_admin_key)])
async def get_usage_analytics(days: int = 30):
    """Get usage analytics over time.
    
    Args:
        days: Number of days to analyze
        
    Returns:
        Usage analytics and trends
    """
    usage_tracker = get_usage_tracker()
    all_usage = usage_tracker.get_all_users_usage()
    
    # Mock daily breakdown (in production, query from time-series database)
    daily_calls = []
    for i in range(days):
        date = datetime.now() - timedelta(days=days - i - 1)
        daily_calls.append({
            "date": date.date().isoformat(),
            "calls": int(50 + i * 2),  # Mock data
            "cost": (50 + i * 2) * 0.000305
        })
    
    return {
        "period_days": days,
        "daily_breakdown": daily_calls,
        "summary": {
            "total_calls": sum(d["calls"] for d in daily_calls),
            "total_cost": sum(d["cost"] for d in daily_calls),
            "avg_calls_per_day": sum(d["calls"] for d in daily_calls) / days,
            "peak_day": max(daily_calls, key=lambda d: d["calls"])
        }
    }


@router.get("/analytics/revenue", dependencies=[Depends(verify_admin_key)])
async def get_revenue_analytics():
    """Get revenue analytics and trends.
    
    Returns:
        Revenue metrics and customer lifetime value
    """
    # Mock data (in production, query from billing database)
    return {
        "current_month": {
            "mrr": 398.0,  # $99 + $299 from demo users
            "new_mrr": 99.0,
            "churned_mrr": 0.0,
            "expansion_mrr": 0.0
        },
        "trends": {
            "mrr_growth_rate": 0.15,  # 15% MoM growth
            "customer_churn_rate": 0.02,  # 2% monthly churn
            "arpu": 199.0,  # Average revenue per user
            "ltv": 2388.0  # Lifetime value (ARPU * 12 months / churn)
        },
        "upgrades_downgrades": {
            "upgrades_this_month": 1,
            "downgrades_this_month": 0
        }
    }

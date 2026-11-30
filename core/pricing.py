"""Pricing Tier Definitions and Enforcement

Defines the 3-tier pricing model:
- Starter: $99/month
- Professional: $299/month
- Enterprise: Custom pricing
"""

import os
from typing import Dict, Any, List, Optional
from enum import Enum


class PricingTier(str, Enum):
    """Pricing tier enumeration."""
    STARTER = "starter"
    PROFESSIONAL = "professional"
    ENTERPRISE = "enterprise"
    FREE = "free"  # For trials


# Pricing tier definitions
PRICING_TIERS: Dict[str, Dict[str, Any]] = {
    "free": {
        "name": "Free Trial",
        "price_monthly": 0,
        "price_id": os.getenv("STRIPE_PRICE_FREE", ""),
        "max_calls_per_month": 10,
        "max_concurrent_calls": 1,
        "max_call_duration_seconds": 300,  # 5 minutes
        "features": [
            "10 calls per month",
            "1 concurrent call",
            "5 minute call limit",
            "Community support",
            "Basic voice quality"
        ],
        "description": "Try Voive Agent for free"
    },
    "starter": {
        "name": "Starter",
        "price_monthly": 99,
        "price_id": os.getenv("STRIPE_PRICE_STARTER", "price_starter"),
        "max_calls_per_month": 1000,
        "max_concurrent_calls": 2,
        "max_call_duration_seconds": 1800,  # 30 minutes
        "features": [
            "1,000 calls per month",
            "2 concurrent calls",
            "30 minute call limit",
            "Email support",
            "HD voice quality",
            "Basic analytics",
            "API access"
        ],
        "description": "Perfect for small teams getting started"
    },
    "professional": {
        "name": "Professional",
        "price_monthly": 299,
        "price_id": os.getenv("STRIPE_PRICE_PROFESSIONAL", "price_professional"),
        "max_calls_per_month": 5000,
        "max_concurrent_calls": 10,
        "max_call_duration_seconds": 3600,  # 1 hour
        "features": [
            "5,000 calls per month",
            "10 concurrent calls",
            "1 hour call limit",
            "Priority support",
            "HD voice quality",
            "Advanced analytics",
            "WhatsApp integration",
            "CRM integrations",
            "Custom branding"
        ],
        "description": "For growing businesses with higher volume"
    },
    "enterprise": {
        "name": "Enterprise",
        "price_monthly": None,  # Custom pricing
        "price_id": os.getenv("STRIPE_PRICE_ENTERPRISE", "price_enterprise"),
        "max_calls_per_month": -1,  # Unlimited
        "max_concurrent_calls": 50,
        "max_call_duration_seconds": -1,  # Unlimited
        "features": [
            "Unlimited calls",
            "50+ concurrent calls",
            "Unlimited call duration",
            "Dedicated account manager",
            "24/7 priority support",
            "SLA guarantee (99.99%)",
            "On-premise deployment option",
            "Custom integrations",
            "White-label solution",
            "Advanced security features",
            "Dedicated infrastructure"
        ],
        "description": "For large organizations with custom needs"
    }
}


def get_tier_limits(tier: str) -> Dict[str, Any]:
    """Get limits for a pricing tier.
    
    Args:
        tier: Pricing tier name
        
    Returns:
        Dictionary with tier limits and features
    """
    return PRICING_TIERS.get(tier.lower(), PRICING_TIERS["free"])


def check_call_limit(tier: str, current_calls: int) -> bool:
    """Check if user is within monthly call limit.
    
    Args:
        tier: Pricing tier name
        current_calls: Number of calls used this month
        
    Returns:
        True if within limit, False if over limit
    """
    limits = get_tier_limits(tier)
    max_calls = limits["max_calls_per_month"]
    
    # -1 means unlimited
    if max_calls == -1:
        return True
    
    return current_calls < max_calls


def check_concurrent_limit(tier: str, active_calls: int) -> bool:
    """Check if user is within concurrent call limit.
    
    Args:
        tier: Pricing tier name
        active_calls: Number of currently active calls
        
    Returns:
        True if within limit, False if over limit
    """
    limits = get_tier_limits(tier)
    max_concurrent = limits["max_concurrent_calls"]
    
    return active_calls < max_concurrent


def check_duration_limit(tier: str, duration_seconds: int) -> bool:
    """Check if call duration is within limit.
    
    Args:
        tier: Pricing tier name
        duration_seconds: Call duration in seconds
        
    Returns:
        True if within limit, False if over limit
    """
    limits = get_tier_limits(tier)
    max_duration = limits["max_call_duration_seconds"]
    
    # -1 means unlimited
    if max_duration == -1:
        return True
    
    return duration_seconds <= max_duration


def calculate_overage_charge(tier: str, calls_used: int) -> float:
    """Calculate overage charges for exceeding monthly limit.
    
    Args:
        tier: Pricing tier name
        calls_used: Total calls used this month
        
    Returns:
        Overage charge amount in dollars
    """
    limits = get_tier_limits(tier)
    max_calls = limits["max_calls_per_month"]
    
    # No overage for unlimited tiers
    if max_calls == -1:
        return 0.0
    
    # Calculate overage
    overage = max(0, calls_used - max_calls)
    
    # Overage pricing: $0.15 per call for Starter, $0.10 for Professional
    if tier.lower() == "starter":
        return overage * 0.15
    elif tier.lower() == "professional":
        return overage * 0.10
    else:
        return 0.0


def get_stripe_price_id(tier: str) -> Optional[str]:
    """Get Stripe price ID for a tier.
    
    Args:
        tier: Pricing tier name
        
    Returns:
        Stripe price ID or None
    """
    limits = get_tier_limits(tier)
    price_id = limits.get("price_id")
    return price_id if price_id else None


def get_all_tiers() -> List[Dict[str, Any]]:
    """Get all pricing tiers with details.
    
    Returns:
        List of tier dictionaries
    """
    return [
        {
            "tier": tier_key,
            **tier_data
        }
        for tier_key, tier_data in PRICING_TIERS.items()
        if tier_key != "free"  # Exclude free tier from public pricing
    ]


def format_price(price: Optional[float]) -> str:
    """Format price for display.
    
    Args:
        price: Price in dollars
        
    Returns:
        Formatted price string
    """
    if price is None:
        return "Custom"
    elif price == 0:
        return "Free"
    else:
        return f"${price:,.0f}"

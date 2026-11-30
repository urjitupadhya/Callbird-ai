"""Billing API Routes

Handles Stripe integration for:
- Customer creation
- Subscription management
- Checkout sessions
- Usage tracking
"""

from fastapi import APIRouter, HTTPException, Depends, Request
from pydantic import BaseModel, EmailStr
from typing import Optional, Dict, Any
import logging
import os

from core.stripe_client import get_stripe_client
from core.pricing import get_stripe_price_id, get_all_tiers
from core.usage_tracker import get_usage_tracker

logger = logging.getLogger(__name__)

router = APIRouter()


def _tenant_scope(request: Request):
    """Return authenticated tenant context; production must never use caller IDs."""
    if os.getenv("ENVIRONMENT", "development").lower() != "production":
        return None
    tenant = getattr(request.state, "tenant", None)
    if tenant is None:
        raise HTTPException(status_code=401, detail="Authenticated tenant required")
    return tenant


def _require_tenant_customer(tenant, customer_id: str) -> None:
    if tenant and (not tenant.stripe_customer_id or tenant.stripe_customer_id != customer_id):
        raise HTTPException(status_code=404, detail="Customer not found")


# Request/Response models
class CreateCustomerRequest(BaseModel):
    """Request to create a Stripe customer."""
    email: EmailStr
    name: Optional[str] = None
    user_id: str
    metadata: Optional[Dict[str, Any]] = None


class CreateSubscriptionRequest(BaseModel):
    """Request to create a subscription."""
    customer_id: str
    price_id: str
    user_id: str
    metadata: Optional[Dict[str, Any]] = None


class CreateCheckoutRequest(BaseModel):
    """Request to create a checkout session."""
    tier: str
    user_id: str
    customer_id: Optional[str] = None
    customer_email: Optional[EmailStr] = None
    success_url: str
    cancel_url: str
    metadata: Optional[Dict[str, Any]] = None


# ═══════════════════════════════════════════════════════════════════════════
# CUSTOMER MANAGEMENT
# ═══════════════════════════════════════════════════════════════════════════

@router.post("/customers")
async def create_customer(request: CreateCustomerRequest, http_request: Request):
    """Create a new Stripe customer.
    
    Returns:
        Customer object with Stripe customer ID
    """
    stripe_client = get_stripe_client()
    tenant = _tenant_scope(http_request)
    
    metadata = request.metadata or {}
    metadata["user_id"] = tenant.tenant_id if tenant else request.user_id
    if tenant:
        metadata["tenant_id"] = tenant.tenant_id
    
    customer = stripe_client.create_customer(
        email=request.email,
        name=request.name,
        metadata=metadata
    )
    
    if not customer:
        raise HTTPException(status_code=500, detail="Failed to create customer")
    
    if tenant:
        tenant.stripe_customer_id = customer.id
        from core.tenant import get_tenant_manager
        get_tenant_manager()._save_to_storage()
    return {
        "customer_id": customer.id,
        "email": customer.email,
        "name": customer.name,
        "created": customer.created
    }


@router.get("/customers/{customer_id}")
async def get_customer(customer_id: str, request: Request):
    """Get customer details.
    
    Args:
        customer_id: Stripe customer ID
        
    Returns:
        Customer details
    """
    stripe_client = get_stripe_client()
    _require_tenant_customer(_tenant_scope(request), customer_id)
    
    customer = stripe_client.get_customer(customer_id)
    
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    
    return {
        "customer_id": customer.id,
        "email": customer.email,
        "name": customer.name,
        "created": customer.created,
        "metadata": customer.metadata
    }


# ═══════════════════════════════════════════════════════════════════════════
# SUBSCRIPTION MANAGEMENT
# ═══════════════════════════════════════════════════════════════════════════

@router.post("/subscriptions")
async def create_subscription(request: CreateSubscriptionRequest, http_request: Request):
    """Create a new subscription.
    
    Returns:
        Subscription object with status and payment details
    """
    stripe_client = get_stripe_client()
    tenant = _tenant_scope(http_request)
    if tenant:
        _require_tenant_customer(tenant, request.customer_id)
    
    metadata = request.metadata or {}
    metadata["user_id"] = tenant.tenant_id if tenant else request.user_id
    if tenant:
        metadata["tenant_id"] = tenant.tenant_id
        request.price_id = get_stripe_price_id(tenant.plan) or request.price_id
    
    subscription = stripe_client.create_subscription(
        customer_id=request.customer_id,
        price_id=request.price_id,
        metadata=metadata
    )
    
    if not subscription:
        raise HTTPException(status_code=500, detail="Failed to create subscription")
    
    return {
        "subscription_id": subscription.id,
        "customer_id": subscription.customer,
        "status": subscription.status,
        "current_period_start": subscription.current_period_start,
        "current_period_end": subscription.current_period_end,
        "cancel_at_period_end": subscription.cancel_at_period_end
    }


@router.get("/subscriptions/{subscription_id}")
async def get_subscription(subscription_id: str, request: Request):
    """Get subscription status.
    
    Args:
        subscription_id: Stripe subscription ID
        
    Returns:
        Subscription details
    """
    stripe_client = get_stripe_client()
    
    subscription = stripe_client.get_subscription(subscription_id)
    
    if not subscription:
        raise HTTPException(status_code=404, detail="Subscription not found")

    tenant = _tenant_scope(request)
    if tenant:
        _require_tenant_customer(tenant, str(subscription.customer))
    
    return {
        "subscription_id": subscription.id,
        "customer_id": subscription.customer,
        "status": subscription.status,
        "current_period_start": subscription.current_period_start,
        "current_period_end": subscription.current_period_end,
        "cancel_at_period_end": subscription.cancel_at_period_end,
        "items": [
            {
                "id": item.id,
                "price_id": item.price.id,
                "quantity": item.quantity
            }
            for item in subscription.items.data
        ]
    }


@router.post("/subscriptions/{subscription_id}/cancel")
async def cancel_subscription(
    subscription_id: str,
    request: Request,
    cancel_at_period_end: bool = True
):
    """Cancel a subscription.
    
    Args:
        subscription_id: Stripe subscription ID
        cancel_at_period_end: If True, cancel at end of billing period
        
    Returns:
        Updated subscription status
    """
    stripe_client = get_stripe_client()
    tenant = _tenant_scope(request)
    if tenant:
        subscription = stripe_client.get_subscription(subscription_id)
        if not subscription:
            raise HTTPException(status_code=404, detail="Subscription not found")
        _require_tenant_customer(tenant, str(subscription.customer))
    
    subscription = stripe_client.cancel_subscription(
        subscription_id=subscription_id,
        cancel_at_period_end=cancel_at_period_end
    )
    
    if not subscription:
        raise HTTPException(status_code=500, detail="Failed to cancel subscription")
    
    return {
        "subscription_id": subscription.id,
        "status": subscription.status,
        "cancel_at_period_end": subscription.cancel_at_period_end,
        "canceled_at": subscription.canceled_at
    }


# ═══════════════════════════════════════════════════════════════════════════
# CHECKOUT & BILLING
# ═══════════════════════════════════════════════════════════════════════════

@router.post("/checkout")
async def create_checkout_session(request: CreateCheckoutRequest, http_request: Request):
    """Create a Stripe Checkout session.
    
    Returns:
        Checkout session with URL to redirect user
    """
    stripe_client = get_stripe_client()
    tenant = _tenant_scope(http_request)
    customer_id = request.customer_id
    customer_email = request.customer_email
    if tenant:
        if tenant.stripe_customer_id:
            if customer_id and customer_id != tenant.stripe_customer_id:
                raise HTTPException(status_code=404, detail="Customer not found")
            customer_id = tenant.stripe_customer_id
        else:
            customer_id = None
            customer_email = None
    
    # Get price ID for tier
    price_id = get_stripe_price_id(request.tier)
    if not price_id:
        raise HTTPException(status_code=400, detail=f"Invalid tier: {request.tier}")
    
    metadata = request.metadata or {}
    metadata["user_id"] = tenant.tenant_id if tenant else request.user_id
    metadata["tier"] = request.tier
    if tenant:
        metadata["tenant_id"] = tenant.tenant_id
    
    session = stripe_client.create_checkout_session(
        price_id=price_id,
        success_url=request.success_url,
        cancel_url=request.cancel_url,
        customer_id=customer_id,
        customer_email=customer_email,
        metadata=metadata
    )
    
    if not session:
        raise HTTPException(status_code=500, detail="Failed to create checkout session")
    
    return {
        "session_id": session.id,
        "url": session.url,
        "expires_at": session.expires_at
    }


@router.get("/usage")
async def get_usage(user_id: str, request: Request):
    """Get current month usage for a user.
    
    Args:
        user_id: User identifier
        
    Returns:
        Usage statistics for current billing period
    """
    usage_tracker = get_usage_tracker()
    
    tenant = _tenant_scope(request)
    usage = usage_tracker.get_usage(tenant.tenant_id if tenant else user_id)
    
    return usage


@router.get("/tiers")
async def list_pricing_tiers():
    """List all available pricing tiers.
    
    Returns:
        List of pricing tiers with features and limits
    """
    tiers = get_all_tiers()
    
    return {
        "tiers": tiers
    }


@router.get("/invoices/{customer_id}")
async def list_invoices(customer_id: str, request: Request, limit: int = 10):
    """List invoices for a customer.
    
    Args:
        customer_id: Stripe customer ID
        limit: Maximum number of invoices to return
        
    Returns:
        List of invoices
    """
    stripe_client = get_stripe_client()
    _require_tenant_customer(_tenant_scope(request), customer_id)
    
    invoices = stripe_client.list_invoices(customer_id, limit)
    
    return {
        "invoices": [
            {
                "invoice_id": inv.id,
                "amount_due": inv.amount_due,
                "amount_paid": inv.amount_paid,
                "status": inv.status,
                "created": inv.created,
                "due_date": inv.due_date,
                "invoice_pdf": inv.invoice_pdf
            }
            for inv in invoices
        ]
    }
    tenant = _tenant_scope(request)
    if tenant:
        _require_tenant_customer(tenant, str(subscription.customer))

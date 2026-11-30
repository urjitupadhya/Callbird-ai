"""Stripe Webhook Handler

Processes Stripe webhook events:
- customer.subscription.created
- customer.subscription.updated
- customer.subscription.deleted
- invoice.payment_succeeded
- invoice.payment_failed
"""

from fastapi import APIRouter, HTTPException, Request, Header
from typing import Optional
import logging
import os

from core.stripe_client import get_stripe_client

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/stripe")
async def stripe_webhook(
    request: Request,
    stripe_signature: Optional[str] = Header(None, alias="Stripe-Signature")
):
    """Handle Stripe webhook events.
    
    Verifies webhook signature and processes events.
    
    Args:
        request: FastAPI request object
        stripe_signature: Stripe signature header
        
    Returns:
        Success response
    """
    if not stripe_signature:
        logger.error("Missing Stripe signature header")
        raise HTTPException(status_code=400, detail="Missing Stripe signature")
    
    # Get webhook secret from environment
    webhook_secret = os.getenv("STRIPE_WEBHOOK_SECRET")
    if not webhook_secret:
        logger.error("STRIPE_WEBHOOK_SECRET not configured")
        raise HTTPException(status_code=500, detail="Webhook secret not configured")
    
    # Get raw body
    payload = await request.body()
    
    # Verify webhook signature
    stripe_client = get_stripe_client()
    event = stripe_client.construct_webhook_event(
        payload=payload,
        sig_header=stripe_signature,
        webhook_secret=webhook_secret
    )
    
    if not event:
        logger.error("Failed to verify webhook signature")
        raise HTTPException(status_code=400, detail="Invalid webhook signature")
    
    # Log event
    logger.info(f"Received webhook event: {event.type} (id: {event.id})")
    
    # Process event based on type
    try:
        if event.type == "customer.subscription.created":
            await handle_subscription_created(event)
        
        elif event.type == "customer.subscription.updated":
            await handle_subscription_updated(event)
        
        elif event.type == "customer.subscription.deleted":
            await handle_subscription_deleted(event)
        
        elif event.type == "invoice.payment_succeeded":
            await handle_payment_succeeded(event)
        
        elif event.type == "invoice.payment_failed":
            await handle_payment_failed(event)
        
        elif event.type == "customer.created":
            await handle_customer_created(event)
        
        elif event.type == "checkout.session.completed":
            await handle_checkout_completed(event)
        
        else:
            logger.info(f"Unhandled event type: {event.type}")
    
    except Exception as e:
        logger.error(f"Error processing webhook event {event.type}: {e}", exc_info=True)
        # Still return 200 to acknowledge receipt
    
    return {"status": "success", "event_id": event.id}


# ═══════════════════════════════════════════════════════════════════════════
# EVENT HANDLERS
# ═══════════════════════════════════════════════════════════════════════════

async def handle_subscription_created(event):
    """Handle subscription.created event.
    
    Args:
        event: Stripe event object
    """
    subscription = event.data.object
    customer_id = subscription.customer
    subscription_id = subscription.id
    status = subscription.status
    
    user_id = subscription.metadata.get("user_id")
    tier = subscription.metadata.get("tier", "unknown")
    
    logger.info(
        f"Subscription created: {subscription_id} for customer {customer_id} "
        f"(user: {user_id}, tier: {tier}, status: {status})"
    )
    
    # TODO: Update user record in database
    # - Set subscription_id
    # - Set tier
    # - Set status to active
    # - Record subscription start date
    
    # TODO: Send welcome email
    # await send_welcome_email(user_id, tier)
    
    logger.info(f"Processed subscription.created for user {user_id}")


async def handle_subscription_updated(event):
    """Handle subscription.updated event.
    
    Args:
        event: Stripe event object
    """
    subscription = event.data.object
    customer_id = subscription.customer
    subscription_id = subscription.id
    status = subscription.status
    cancel_at_period_end = subscription.cancel_at_period_end
    
    user_id = subscription.metadata.get("user_id")
    
    logger.info(
        f"Subscription updated: {subscription_id} for customer {customer_id} "
        f"(user: {user_id}, status: {status}, cancel_at_period_end: {cancel_at_period_end})"
    )
    
    # TODO: Update user record in database
    # - Update status
    # - Update cancel_at_period_end flag
    # - Update current_period_end
    
    # If subscription was canceled, send notification
    if cancel_at_period_end:
        # TODO: Send cancellation confirmation email
        # await send_cancellation_email(user_id, subscription.current_period_end)
        logger.info(f"Subscription will cancel at period end for user {user_id}")
    
    logger.info(f"Processed subscription.updated for user {user_id}")


async def handle_subscription_deleted(event):
    """Handle subscription.deleted event.
    
    Args:
        event: Stripe event object
    """
    subscription = event.data.object
    customer_id = subscription.customer
    subscription_id = subscription.id
    
    user_id = subscription.metadata.get("user_id")
    
    logger.warning(
        f"Subscription deleted: {subscription_id} for customer {customer_id} "
        f"(user: {user_id})"
    )
    
    # TODO: Update user record in database
    # - Set status to inactive
    # - Clear subscription_id
    # - Downgrade to free tier
    # - Record cancellation date
    
    # TODO: Send goodbye email with reactivation offer
    # await send_goodbye_email(user_id)
    
    logger.info(f"Processed subscription.deleted for user {user_id}")


async def handle_payment_succeeded(event):
    """Handle invoice.payment_succeeded event.
    
    Args:
        event: Stripe event object
    """
    invoice = event.data.object
    customer_id = invoice.customer
    subscription_id = invoice.subscription
    amount_paid = invoice.amount_paid / 100  # Convert cents to dollars
    
    logger.info(
        f"Payment succeeded: ${amount_paid:.2f} for customer {customer_id} "
        f"(subscription: {subscription_id})"
    )
    
    # TODO: Record payment in database
    # - Store invoice_id
    # - Store amount_paid
    # - Store payment_date
    # - Update MRR calculations
    
    # TODO: Send receipt email
    # await send_receipt_email(customer_id, invoice.invoice_pdf)
    
    logger.info(f"Processed payment.succeeded for customer {customer_id}")


async def handle_payment_failed(event):
    """Handle invoice.payment_failed event.
    
    Args:
        event: Stripe event object
    """
    invoice = event.data.object
    customer_id = invoice.customer
    subscription_id = invoice.subscription
    amount_due = invoice.amount_due / 100
    attempt_count = invoice.attempt_count
    
    logger.error(
        f"Payment failed: ${amount_due:.2f} for customer {customer_id} "
        f"(subscription: {subscription_id}, attempt: {attempt_count})"
    )
    
    # TODO: Update user record
    # - Set payment_status to failed
    # - Record failed_payment_date
    # - Increment failed_payment_count
    
    # TODO: Send payment failure notification
    # await send_payment_failure_email(customer_id, amount_due, invoice.hosted_invoice_url)
    
    # If multiple failures, suspend service
    if attempt_count >= 3:
        logger.warning(f"Multiple payment failures for customer {customer_id}, suspending service")
        # TODO: Suspend user account
        # await suspend_user_account(customer_id)
    
    logger.info(f"Processed payment.failed for customer {customer_id}")


async def handle_customer_created(event):
    """Handle customer.created event.
    
    Args:
        event: Stripe event object
    """
    customer = event.data.object
    customer_id = customer.id
    email = customer.email
    
    user_id = customer.metadata.get("user_id")
    
    logger.info(f"Customer created: {customer_id} ({email}, user: {user_id})")
    
    # TODO: Update user record with Stripe customer ID
    # await update_user_stripe_customer(user_id, customer_id)
    
    logger.info(f"Processed customer.created for user {user_id}")


async def handle_checkout_completed(event):
    """Handle checkout.session.completed event.
    
    Args:
        event: Stripe event object
    """
    session = event.data.object
    customer_id = session.customer
    subscription_id = session.subscription
    
    user_id = session.metadata.get("user_id")
    tier = session.metadata.get("tier")
    
    logger.info(
        f"Checkout completed: customer {customer_id}, subscription {subscription_id} "
        f"(user: {user_id}, tier: {tier})"
    )
    
    # TODO: Activate user account
    # - Set subscription_id
    # - Set tier
    # - Set status to active
    # - Record activation date
    
    # TODO: Send onboarding email
    # await send_onboarding_email(user_id, tier)
    
    logger.info(f"Processed checkout.completed for user {user_id}")


# ═══════════════════════════════════════════════════════════════════════════
# NOTIFICATION HELPERS (TODO: Implement)
# ═══════════════════════════════════════════════════════════════════════════

# async def send_welcome_email(user_id: str, tier: str):
#     """Send welcome email after subscription created."""
#     pass

# async def send_cancellation_email(user_id: str, period_end: int):
#     """Send cancellation confirmation email."""
#     pass

# async def send_goodbye_email(user_id: str):
#     """Send goodbye email after subscription deleted."""
#     pass

# async def send_receipt_email(customer_id: str, invoice_pdf: str):
#     """Send payment receipt email."""
#     pass

# async def send_payment_failure_email(customer_id: str, amount: float, invoice_url: str):
#     """Send payment failure notification."""
#     pass

# async def send_onboarding_email(user_id: str, tier: str):
#     """Send onboarding email after checkout completed."""
#     pass

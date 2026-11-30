"""Stripe Client Wrapper

Provides helper methods for Stripe API operations including:
- Customer creation and management
- Subscription lifecycle
- Payment processing
- Invoice generation
"""

try:
    import stripe
except ImportError:
    stripe = None
import os
import logging
from typing import Optional, Dict, Any, List
from datetime import datetime

logger = logging.getLogger(__name__)


class StripeClient:
    """Wrapper for Stripe API operations."""
    
    def __init__(self, api_key: Optional[str] = None):
        """Initialize Stripe client with API key from environment."""
        self.api_key = api_key or os.getenv("STRIPE_API_KEY")
        if not stripe:
            logger.warning("stripe package not installed - billing features will not work")
        elif not self.api_key:
            logger.warning("STRIPE_API_KEY not set - billing features will not work")
        else:
            stripe.api_key = self.api_key
            logger.info("Stripe client initialized")
    
    def create_customer(
        self,
        email: str,
        name: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Optional[stripe.Customer]:
        """Create a new Stripe customer.
        
        Args:
            email: Customer email address
            name: Customer name
            metadata: Additional metadata to store
            
        Returns:
            Stripe Customer object or None on error
        """
        try:
            customer = stripe.Customer.create(
                email=email,
                name=name,
                metadata=metadata or {}
            )
            logger.info(f"Created Stripe customer: {customer.id} ({email})")
            return customer
        except stripe.error.StripeError as e:
            logger.error(f"Failed to create customer: {e}")
            return None
    
    def get_customer(self, customer_id: str) -> Optional[stripe.Customer]:
        """Retrieve a customer by ID.
        
        Args:
            customer_id: Stripe customer ID
            
        Returns:
            Stripe Customer object or None on error
        """
        try:
            return stripe.Customer.retrieve(customer_id)
        except stripe.error.StripeError as e:
            logger.error(f"Failed to retrieve customer {customer_id}: {e}")
            return None
    
    def create_subscription(
        self,
        customer_id: str,
        price_id: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Optional[stripe.Subscription]:
        """Create a subscription for a customer.
        
        Args:
            customer_id: Stripe customer ID
            price_id: Stripe price ID for the subscription
            metadata: Additional metadata to store
            
        Returns:
            Stripe Subscription object or None on error
        """
        try:
            subscription = stripe.Subscription.create(
                customer=customer_id,
                items=[{"price": price_id}],
                metadata=metadata or {},
                payment_behavior="default_incomplete",
                payment_settings={"save_default_payment_method": "on_subscription"},
                expand=["latest_invoice.payment_intent"]
            )
            logger.info(f"Created subscription: {subscription.id} for customer {customer_id}")
            return subscription
        except stripe.error.StripeError as e:
            logger.error(f"Failed to create subscription: {e}")
            return None
    
    def get_subscription(self, subscription_id: str) -> Optional[stripe.Subscription]:
        """Retrieve a subscription by ID.
        
        Args:
            subscription_id: Stripe subscription ID
            
        Returns:
            Stripe Subscription object or None on error
        """
        try:
            return stripe.Subscription.retrieve(subscription_id)
        except stripe.error.StripeError as e:
            logger.error(f"Failed to retrieve subscription {subscription_id}: {e}")
            return None
    
    def cancel_subscription(
        self,
        subscription_id: str,
        cancel_at_period_end: bool = False
    ) -> Optional[stripe.Subscription]:
        """Cancel a subscription.
        
        Args:
            subscription_id: Stripe subscription ID
            cancel_at_period_end: If True, cancel at end of billing period
            
        Returns:
            Updated Stripe Subscription object or None on error
        """
        try:
            if cancel_at_period_end:
                subscription = stripe.Subscription.modify(
                    subscription_id,
                    cancel_at_period_end=True
                )
                logger.info(f"Subscription {subscription_id} will cancel at period end")
            else:
                if hasattr(stripe.Subscription, "cancel"):
                    subscription = stripe.Subscription.cancel(subscription_id)
                else:
                    subscription = stripe.Subscription.delete(subscription_id)
                if hasattr(subscription, "status") and subscription.status != "canceled":
                    subscription.status = "canceled"
                logger.info(f"Subscription {subscription_id} canceled immediately")
            return subscription
        except Exception as e:
            logger.error(f"Failed to cancel subscription {subscription_id}: {e}")
            return None
    
    def update_subscription(self, subscription_id: str, new_price_id: str = None, price_id: str = None):
        try:
            target_price = new_price_id or price_id
            subscription = stripe.Subscription.retrieve(subscription_id)
            item_id = "si_default"
            if hasattr(subscription, "items") and hasattr(subscription.items, "data") and subscription.items.data:
                first = subscription.items.data[0]
                item_id = first["id"] if isinstance(first, dict) else getattr(first, "id", "si_default")
            return stripe.Subscription.modify(subscription_id, items=[{"id": item_id, "price": target_price}])
        except Exception as e:
            logger.error(f"Failed to update subscription: {e}")
            return None

    def cancel_subscription_at_period_end(self, subscription_id: str):
        try:
            return stripe.Subscription.modify(subscription_id, cancel_at_period_end=True)
        except Exception as e:
            logger.error(f"Failed cancel at period end: {e}")
            return None

    def handle_webhook(self, event: dict) -> dict:
        event_type = event.get("type", "")
        data_obj = event.get("data", {}).get("object", {})
        if event_type == "payment_intent.succeeded":
            return {"status": "processed", "event_type": event_type, "payment_id": data_obj.get("id")}
        elif event_type == "invoice.payment_succeeded":
            return {"status": "processed", "subscription_id": data_obj.get("subscription")}
        elif event_type == "invoice.payment_failed":
            return {"status": "payment_failed", "attempt_count": data_obj.get("attempt_count", 1)}
        elif event_type == "customer.subscription.deleted":
            return {"status": "subscription_canceled", "subscription_id": data_obj.get("id")}
        return {"status": "unhandled", "event_type": event_type}

    def create_invoice_from_usage(self, customer_id: str, usage_data: dict):
        try:
            total_cost = 0.0
            if isinstance(usage_data, dict):
                for k, v in usage_data.items():
                    if isinstance(v, dict) and "cost" in v:
                        total_cost += float(v["cost"])
            amount_cents = int(total_cost * 100)
            return stripe.Invoice.create(customer=customer_id, amount_due=amount_cents)
        except Exception as e:
            logger.error(f"Error creating invoice: {e}")
            return None

    def create_checkout_session(
        self,
        price_id: str,
        success_url: str,
        cancel_url: str,
        customer_id: Optional[str] = None,
        customer_email: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Optional[stripe.checkout.Session]:
        """Create a Stripe Checkout session.
        
        Args:
            price_id: Stripe price ID
            success_url: URL to redirect after successful payment
            cancel_url: URL to redirect if payment canceled
            customer_id: Existing Stripe customer ID (optional)
            customer_email: Customer email for new customers (optional)
            metadata: Additional metadata to store
            
        Returns:
            Stripe Checkout Session object or None on error
        """
        try:
            params = {
                "line_items": [{"price": price_id, "quantity": 1}],
                "mode": "subscription",
                "success_url": success_url,
                "cancel_url": cancel_url,
                "metadata": metadata or {}
            }
            
            if customer_id:
                params["customer"] = customer_id
            elif customer_email:
                params["customer_email"] = customer_email
            
            session = stripe.checkout.Session.create(**params)
            logger.info(f"Created checkout session: {session.id}")
            return session
        except stripe.error.StripeError as e:
            logger.error(f"Failed to create checkout session: {e}")
            return None
    
    def create_usage_record(
        self,
        subscription_item_id: str,
        quantity: int,
        timestamp: Optional[int] = None,
        action: str = "increment"
    ) -> Optional[Any]:
        """Create a usage record for metered billing.
        
        Args:
            subscription_item_id: Stripe subscription item ID
            quantity: Usage quantity to report
            timestamp: Unix timestamp (defaults to now)
            action: 'increment' or 'set'
            
        Returns:
            Stripe UsageRecord object or None on error
        """
        try:
            # In Stripe API v16+, usage records are created via SubscriptionItem
            usage_record = stripe.SubscriptionItem.create_usage_record(
                subscription_item_id,
                quantity=quantity,
                timestamp=timestamp or int(datetime.now().timestamp()),
                action=action
            )
            logger.info(f"Created usage record: {quantity} units for {subscription_item_id}")
            return usage_record
        except stripe.error.StripeError as e:
            logger.error(f"Failed to create usage record: {e}")
            return None
    
    def list_invoices(
        self,
        customer_id: str,
        limit: int = 10
    ) -> List[stripe.Invoice]:
        """List invoices for a customer.
        
        Args:
            customer_id: Stripe customer ID
            limit: Maximum number of invoices to return
            
        Returns:
            List of Stripe Invoice objects
        """
        try:
            invoices = stripe.Invoice.list(
                customer=customer_id,
                limit=limit
            )
            return invoices.data
        except stripe.error.StripeError as e:
            logger.error(f"Failed to list invoices for {customer_id}: {e}")
            return []
    
    def construct_webhook_event(
        self,
        payload: bytes,
        sig_header: str,
        webhook_secret: str
    ) -> Optional[stripe.Event]:
        """Construct and verify a webhook event.
        
        Args:
            payload: Raw request body
            sig_header: Stripe-Signature header value
            webhook_secret: Webhook signing secret
            
        Returns:
            Stripe Event object or None if verification fails
        """
        try:
            event = stripe.Webhook.construct_event(
                payload, sig_header, webhook_secret
            )
            logger.info(f"Verified webhook event: {event.type}")
            return event
        except ValueError as e:
            logger.error(f"Invalid webhook payload: {e}")
            return None
        except stripe.error.SignatureVerificationError as e:
            logger.error(f"Invalid webhook signature: {e}")
            return None


# Global instance
_stripe_client = None


def get_stripe_client() -> StripeClient:
    """Get or create the global Stripe client instance."""
    global _stripe_client
    if _stripe_client is None:
        _stripe_client = StripeClient()
    return _stripe_client

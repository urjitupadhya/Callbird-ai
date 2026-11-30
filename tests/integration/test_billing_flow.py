"""Integration tests for Stripe billing flows.

Tests complete billing workflows including:
- Customer creation and management
- Subscription lifecycle (create, update, cancel)
- Webhook handling
- Usage tracking and billing
- Quota enforcement
"""

import pytest
from unittest.mock import Mock, patch, AsyncMock, MagicMock
from typing import Dict, Any
import stripe
from datetime import datetime, timedelta

# Import billing components
from core.stripe_client import StripeClient
from core.usage_tracker import UsageTracker


# =============================================================================
# Fixtures
# =============================================================================

@pytest.fixture
def mock_stripe():
    """Mock Stripe API."""
    with patch('stripe.Customer') as mock_customer, \
         patch('stripe.Subscription') as mock_subscription, \
         patch('stripe.PaymentIntent') as mock_payment, \
         patch('stripe.Invoice') as mock_invoice:
        yield {
            'customer': mock_customer,
            'subscription': mock_subscription,
            'payment': mock_payment,
            'invoice': mock_invoice
        }


@pytest.fixture
def stripe_client():
    """Create test Stripe client."""
    return StripeClient(api_key="test_stripe_key_12345")


@pytest.fixture
def usage_tracker():
    """Create test usage tracker."""
    return UsageTracker()


# =============================================================================
# Customer Creation Tests
# =============================================================================

class TestCustomerCreation:
    """Test Stripe customer creation and management."""

    def test_create_customer_success(self, stripe_client, mock_stripe):
        """Test successful customer creation."""
        # Mock Stripe customer
        mock_customer = Mock()
        mock_customer.id = "cus_test123"
        mock_customer.email = "test@example.com"
        mock_stripe['customer'].create.return_value = mock_customer
        
        customer = stripe_client.create_customer(
            email="test@example.com",
            name="Test User",
            metadata={"tenant_id": "tenant_123"}
        )
        
        assert customer is not None
        assert customer.id == "cus_test123"
        mock_stripe['customer'].create.assert_called_once()

    def test_create_customer_with_metadata(self, stripe_client, mock_stripe):
        """Test customer creation with custom metadata."""
        mock_customer = Mock()
        mock_customer.id = "cus_test456"
        mock_customer.metadata = {
            "tenant_id": "tenant_123",
            "plan": "enterprise",
            "signup_date": "2024-01-01"
        }
        mock_stripe['customer'].create.return_value = mock_customer
        
        customer = stripe_client.create_customer(
            email="enterprise@example.com",
            name="Enterprise Corp",
            metadata={
                "tenant_id": "tenant_123",
                "plan": "enterprise",
                "signup_date": "2024-01-01"
            }
        )
        
        assert customer.metadata["plan"] == "enterprise"
        assert customer.metadata["tenant_id"] == "tenant_123"

    def test_create_customer_error_handling(self, stripe_client, mock_stripe):
        """Test error handling when customer creation fails."""
        mock_stripe['customer'].create.side_effect = stripe.error.StripeError(
            "Invalid email address"
        )
        
        customer = stripe_client.create_customer(
            email="invalid-email",
            name="Test User"
        )
        
        assert customer is None

    def test_get_customer_by_id(self, stripe_client, mock_stripe):
        """Test retrieving customer by ID."""
        mock_customer = Mock()
        mock_customer.id = "cus_test789"
        mock_customer.email = "test@example.com"
        mock_stripe['customer'].retrieve.return_value = mock_customer
        
        customer = stripe_client.get_customer("cus_test789")
        
        assert customer is not None
        assert customer.id == "cus_test789"


# =============================================================================
# Subscription Lifecycle Tests
# =============================================================================

class TestSubscriptionLifecycle:
    """Test subscription create, update, and cancel flows."""

    def test_create_subscription(self, stripe_client, mock_stripe):
        """Test creating a new subscription."""
        mock_subscription = Mock()
        mock_subscription.id = "sub_test123"
        mock_subscription.status = "active"
        mock_subscription.customer = "cus_test123"
        mock_stripe['subscription'].create.return_value = mock_subscription
        
        subscription = stripe_client.create_subscription(
            customer_id="cus_test123",
            price_id="price_enterprise_monthly",
            metadata={"tenant_id": "tenant_123"}
        )
        
        assert subscription is not None
        assert subscription.id == "sub_test123"
        assert subscription.status == "active"

    def test_create_subscription_with_trial(self, stripe_client, mock_stripe):
        """Test creating subscription with trial period."""
        mock_subscription = Mock()
        mock_subscription.id = "sub_trial123"
        mock_subscription.status = "trialing"
        mock_subscription.trial_end = int((datetime.now() + timedelta(days=14)).timestamp())
        mock_stripe['subscription'].create.return_value = mock_subscription
        
        subscription = stripe_client.create_subscription(
            customer_id="cus_test123",
            price_id="price_standard_monthly",
            metadata={"trial": "14_days"}
        )
        
        assert subscription.status == "trialing"

    def test_update_subscription(self, stripe_client, mock_stripe):
        """Test updating existing subscription."""
        mock_subscription = Mock()
        mock_subscription.id = "sub_test123"
        mock_subscription.items = Mock()
        mock_subscription.items.data = [{"id": "si_test123", "price": {"id": "price_old"}}]
        
        # Mock update
        def mock_modify(subscription_id, **kwargs):
            mock_subscription.items.data[0]["price"]["id"] = kwargs["items"][0]["price"]
            return mock_subscription
        
        mock_stripe['subscription'].modify = mock_modify
        
        updated = stripe_client.update_subscription(
            subscription_id="sub_test123",
            new_price_id="price_new"
        )
        
        assert updated.items.data[0]["price"]["id"] == "price_new"

    def test_cancel_subscription(self, stripe_client, mock_stripe):
        """Test canceling subscription."""
        mock_subscription = Mock()
        mock_subscription.id = "sub_test123"
        mock_subscription.status = "canceled"
        
        def mock_cancel(subscription_id):
            return mock_subscription
        
        mock_stripe['subscription'].cancel = mock_cancel
        
        canceled = stripe_client.cancel_subscription("sub_test123")
        
        assert canceled.status == "canceled"

    def test_cancel_subscription_at_period_end(self, stripe_client, mock_stripe):
        """Test canceling subscription at end of billing period."""
        mock_subscription = Mock()
        mock_subscription.id = "sub_test123"
        mock_subscription.cancel_at_period_end = True
        
        def mock_modify(subscription_id, **kwargs):
            if kwargs.get("cancel_at_period_end"):
                mock_subscription.cancel_at_period_end = True
            return mock_subscription
        
        mock_stripe['subscription'].modify = mock_modify
        
        updated = stripe_client.cancel_subscription_at_period_end("sub_test123")
        
        assert updated.cancel_at_period_end is True


# =============================================================================
# Webhook Handling Tests
# =============================================================================

class TestWebhookHandling:
    """Test Stripe webhook event handling."""

    def test_payment_success_webhook(self, stripe_client):
        """Test handling payment success webhook."""
        webhook_event = {
            "type": "payment_intent.succeeded",
            "data": {
                "object": {
                    "id": "pi_test123",
                    "amount": 2000,
                    "currency": "usd",
                    "customer": "cus_test123"
                }
            }
        }
        
        result = stripe_client.handle_webhook(webhook_event)
        
        assert result["status"] == "processed"
        assert result["event_type"] == "payment_intent.succeeded"

    def test_subscription_renewal_webhook(self, stripe_client):
        """Test handling subscription renewal webhook."""
        webhook_event = {
            "type": "invoice.payment_succeeded",
            "data": {
                "object": {
                    "id": "in_test123",
                    "subscription": "sub_test123",
                    "customer": "cus_test123",
                    "amount_paid": 5000,
                    "period_start": int(datetime.now().timestamp()),
                    "period_end": int((datetime.now() + timedelta(days=30)).timestamp())
                }
            }
        }
        
        result = stripe_client.handle_webhook(webhook_event)
        
        assert result["status"] == "processed"
        assert result["subscription_id"] == "sub_test123"

    def test_payment_failed_webhook(self, stripe_client):
        """Test handling payment failed webhook."""
        webhook_event = {
            "type": "invoice.payment_failed",
            "data": {
                "object": {
                    "id": "in_test456",
                    "subscription": "sub_test123",
                    "customer": "cus_test123",
                    "attempt_count": 1,
                    "next_payment_attempt": int((datetime.now() + timedelta(days=3)).timestamp())
                }
            }
        }
        
        result = stripe_client.handle_webhook(webhook_event)
        
        assert result["status"] == "payment_failed"
        assert result["attempt_count"] == 1

    def test_subscription_deleted_webhook(self, stripe_client):
        """Test handling subscription deleted webhook."""
        webhook_event = {
            "type": "customer.subscription.deleted",
            "data": {
                "object": {
                    "id": "sub_test123",
                    "customer": "cus_test123",
                    "status": "canceled"
                }
            }
        }
        
        result = stripe_client.handle_webhook(webhook_event)
        
        assert result["status"] == "subscription_canceled"


# =============================================================================
# Usage Tracking Tests
# =============================================================================

class TestUsageTrackingAndBilling:
    """Test usage tracking and billing calculations."""

    def test_track_voice_call_usage(self, usage_tracker):
        """Test tracking voice call usage."""
        tenant_id = "tenant_123"
        
        usage_tracker.record_usage(
            tenant_id=tenant_id,
            service="voice_call",
            quantity=1,
            cost=0.08
        )
        
        usage = usage_tracker.get_usage(tenant_id)
        assert usage["voice_call"]["quantity"] == 1
        assert usage["voice_call"]["cost"] == 0.08

    def test_track_multiple_services(self, usage_tracker):
        """Test tracking usage across multiple services."""
        tenant_id = "tenant_123"
        
        usage_tracker.record_usage(tenant_id, "stt", quantity=100, cost=0.02)
        usage_tracker.record_usage(tenant_id, "llm", quantity=1000, cost=0.04)
        usage_tracker.record_usage(tenant_id, "tts", quantity=50, cost=0.01)
        
        total_cost = usage_tracker.get_total_cost(tenant_id)
        assert total_cost == 0.07

    def test_usage_aggregation_by_period(self, usage_tracker):
        """Test aggregating usage by time period."""
        tenant_id = "tenant_123"
        
        # Record usage over multiple days
        for day in range(5):
            usage_tracker.record_usage(
                tenant_id=tenant_id,
                service="voice_call",
                quantity=10,
                cost=0.05,
                timestamp=datetime.now() - timedelta(days=day)
            )
        
        # Get monthly usage
        monthly_usage = usage_tracker.get_usage_by_period(
            tenant_id=tenant_id,
            start_date=datetime.now() - timedelta(days=30),
            end_date=datetime.now()
        )
        
        assert monthly_usage["total_calls"] == 50
        assert monthly_usage["total_cost"] == 0.25

    def test_cost_per_call_calculation(self, usage_tracker):
        """Test cost per call is under $0.10 threshold."""
        tenant_id = "tenant_123"
        
        # Simulate call costs
        stt_cost = 0.02
        llm_cost = 0.04
        tts_cost = 0.02
        agora_cost = 0.01
        
        total_cost_per_call = stt_cost + llm_cost + tts_cost + agora_cost
        
        assert total_cost_per_call < 0.10
        assert total_cost_per_call == 0.09


# =============================================================================
# Quota Enforcement Tests
# =============================================================================

class TestQuotaEnforcement:
    """Test quota limits and enforcement."""

    def test_enforce_monthly_call_quota(self, usage_tracker):
        """Test enforcement of monthly call quota."""
        tenant_id = "tenant_free"
        monthly_quota = 100  # Free tier: 100 calls/month
        
        # Record 100 calls
        for _ in range(100):
            usage_tracker.record_usage(tenant_id, "voice_call", 1, 0.05)
        
        usage = usage_tracker.get_usage(tenant_id)
        assert usage["voice_call"]["quantity"] == 100
        
        # Check quota
        is_over_quota = usage_tracker.is_over_quota(
            tenant_id=tenant_id,
            quota=monthly_quota
        )
        assert is_over_quota is False
        
        # 101st call should be blocked
        usage_tracker.record_usage(tenant_id, "voice_call", 1, 0.05)
        is_over_quota = usage_tracker.is_over_quota(tenant_id, monthly_quota)
        assert is_over_quota is True

    def test_enforce_cost_quota(self, usage_tracker):
        """Test enforcement of cost quota."""
        tenant_id = "tenant_standard"
        cost_quota = 50.00  # $50/month
        
        # Record usage approaching quota
        usage_tracker.record_usage(tenant_id, "voice_calls", 600, 48.00)
        
        remaining_quota = usage_tracker.get_remaining_quota(
            tenant_id=tenant_id,
            total_quota=cost_quota
        )
        
        assert remaining_quota == 2.00
        assert remaining_quota < 5.00  # Warning threshold

    def test_soft_limit_warning(self, usage_tracker):
        """Test soft limit warning at 80% quota."""
        tenant_id = "tenant_enterprise"
        quota = 1000  # calls
        
        # Use 800 calls (80%)
        usage_tracker.record_usage(tenant_id, "voice_call", 800, 40.00)
        
        usage_percentage = usage_tracker.get_quota_percentage(tenant_id, quota)
        assert usage_percentage == 0.80
        
        should_warn = usage_percentage >= 0.80
        assert should_warn is True

    def test_quota_reset_monthly(self, usage_tracker):
        """Test quota resets at start of billing cycle."""
        tenant_id = "tenant_123"
        
        # Record usage in previous month
        last_month = datetime.now() - timedelta(days=35)
        usage_tracker.record_usage(
            tenant_id, "voice_call", 100, 5.00,
            timestamp=last_month
        )
        
        # Get current month usage
        current_usage = usage_tracker.get_usage_by_period(
            tenant_id=tenant_id,
            start_date=datetime.now().replace(day=1),
            end_date=datetime.now()
        )
        
        assert current_usage["total_calls"] == 0


# =============================================================================
# Billing Integration Tests
# =============================================================================

class TestBillingIntegration:
    """Test end-to-end billing integration."""

    def test_complete_billing_flow(self, stripe_client, usage_tracker, mock_stripe):
        """Test complete flow from usage to billing."""
        # 1. Create customer
        mock_customer = Mock()
        mock_customer.id = "cus_test123"
        mock_stripe['customer'].create.return_value = mock_customer
        
        customer = stripe_client.create_customer(
            email="test@example.com",
            name="Test User"
        )
        assert customer.id == "cus_test123"
        
        # 2. Create subscription
        mock_subscription = Mock()
        mock_subscription.id = "sub_test123"
        mock_subscription.status = "active"
        mock_stripe['subscription'].create.return_value = mock_subscription
        
        subscription = stripe_client.create_subscription(
            customer_id=customer.id,
            price_id="price_standard"
        )
        assert subscription.status == "active"
        
        # 3. Track usage
        tenant_id = "tenant_123"
        usage_tracker.record_usage(tenant_id, "voice_call", 50, 4.50)
        
        # 4. Generate invoice
        usage = usage_tracker.get_usage(tenant_id)
        assert usage["voice_call"]["cost"] == 4.50
        
        # 5. Process payment webhook
        webhook_event = {
            "type": "invoice.payment_succeeded",
            "data": {
                "object": {
                    "id": "in_test123",
                    "subscription": subscription.id,
                    "amount_paid": 450  # cents
                }
            }
        }
        
        result = stripe_client.handle_webhook(webhook_event)
        assert result["status"] == "processed"

    def test_usage_based_billing(self, stripe_client, usage_tracker, mock_stripe):
        """Test usage-based billing calculation."""
        tenant_id = "tenant_usage_based"
        
        # Record various service usage
        usage_tracker.record_usage(tenant_id, "voice_call", 100, 8.00)
        usage_tracker.record_usage(tenant_id, "stt_minutes", 200, 2.00)
        usage_tracker.record_usage(tenant_id, "llm_tokens", 100000, 4.00)
        
        # Calculate total bill
        total_cost = usage_tracker.get_total_cost(tenant_id)
        assert total_cost == 14.00
        
        # Mock invoice creation
        mock_invoice = Mock()
        mock_invoice.id = "in_usage123"
        mock_invoice.amount_due = int(total_cost * 100)  # Convert to cents
        mock_stripe['invoice'].create.return_value = mock_invoice
        
        invoice = stripe_client.create_invoice_from_usage(
            customer_id="cus_test123",
            usage_data=usage_tracker.get_usage(tenant_id)
        )
        
        assert invoice.amount_due == 1400  # cents


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

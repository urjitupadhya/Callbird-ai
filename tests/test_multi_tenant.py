"""Comprehensive tests for multi-tenancy support.

Tests tenant isolation, usage limits, concurrent call tracking, and audit log separation.
"""

import pytest
from datetime import datetime
from core.tenant import Tenant, TenantManager, PLANS, get_tenant_manager
from domain.audit_ledger import AuditLedger
from api.middleware import TenantMiddleware, _tenant_context, get_current_tenant
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from unittest.mock import Mock, AsyncMock
import json


class TestTenantModel:
    """Test Tenant dataclass and business logic."""
    
    def test_tenant_creation(self):
        """Test creating a tenant with valid data."""
        tenant = Tenant(
            tenant_id="test_001",
            name="Test Org",
            plan="professional",
            api_key="test_key_123",
            created_at=datetime.now()
        )
        
        assert tenant.tenant_id == "test_001"
        assert tenant.name == "Test Org"
        assert tenant.plan == "professional"
        assert tenant.is_active is True
        assert tenant.calls_this_month == 0
    
    def test_tenant_plan_access(self):
        """Test accessing plan configuration."""
        tenant = Tenant(
            tenant_id="test_002",
            name="Enterprise Org",
            plan="enterprise",
            api_key="enterprise_key",
            created_at=datetime.now()
        )
        
        plan = tenant.get_plan()
        assert plan.name == "enterprise"
        assert plan.max_calls_per_month == 999999
        assert plan.max_concurrent_calls == 100
        assert "custom_voices" in plan.features
    
    def test_tenant_can_make_call_within_limits(self):
        """Test that tenant within limits can make calls."""
        tenant = Tenant(
            tenant_id="test_003",
            name="Starter Org",
            plan="starter",
            api_key="starter_key",
            created_at=datetime.now()
        )
        
        can_call, reason = tenant.can_make_call()
        assert can_call is True
        assert reason is None
    
    def test_tenant_monthly_limit_exceeded(self):
        """Test that tenant over monthly limit is blocked."""
        tenant = Tenant(
            tenant_id="test_004",
            name="Limited Org",
            plan="free",
            api_key="free_key",
            created_at=datetime.now(),
            calls_this_month=100  # At the free plan limit
        )
        
        can_call, reason = tenant.can_make_call()
        assert can_call is False
        assert "Monthly limit reached" in reason
    
    def test_tenant_concurrent_limit_exceeded(self):
        """Test that tenant over concurrent call limit is blocked."""
        tenant = Tenant(
            tenant_id="test_005",
            name="Busy Org",
            plan="starter",
            api_key="busy_key",
            created_at=datetime.now(),
            current_concurrent_calls=5  # At starter plan limit
        )
        
        can_call, reason = tenant.can_make_call()
        assert can_call is False
        assert "Concurrent call limit" in reason
    
    def test_tenant_inactive_blocked(self):
        """Test that inactive tenant cannot make calls."""
        tenant = Tenant(
            tenant_id="test_006",
            name="Inactive Org",
            plan="professional",
            api_key="inactive_key",
            created_at=datetime.now(),
            is_active=False
        )
        
        can_call, reason = tenant.can_make_call()
        assert can_call is False
        assert "inactive" in reason.lower()
    
    def test_tenant_record_call(self):
        """Test recording call usage."""
        tenant = Tenant(
            tenant_id="test_007",
            name="Active Org",
            plan="professional",
            api_key="active_key",
            created_at=datetime.now()
        )
        
        tenant.start_call()
        assert tenant.current_concurrent_calls == 1
        
        tenant.record_call(duration_minutes=2.5)
        assert tenant.calls_this_month == 1
        assert tenant.minutes_this_month == 2.5
        
        tenant.end_call()
        assert tenant.current_concurrent_calls == 0
    
    def test_tenant_feature_access(self):
        """Test feature access based on plan."""
        free_tenant = Tenant(
            tenant_id="test_008",
            name="Free Org",
            plan="free",
            api_key="free_key",
            created_at=datetime.now()
        )
        
        assert free_tenant.has_feature("hindi") is True
        assert free_tenant.has_feature("whatsapp") is False
        
        pro_tenant = Tenant(
            tenant_id="test_009",
            name="Pro Org",
            plan="professional",
            api_key="pro_key",
            created_at=datetime.now()
        )
        
        assert pro_tenant.has_feature("whatsapp") is True
        assert pro_tenant.has_feature("advanced_analytics") is True
    
    def test_tenant_usage_stats(self):
        """Test getting usage statistics."""
        tenant = Tenant(
            tenant_id="test_010",
            name="Stats Org",
            plan="starter",
            api_key="stats_key",
            created_at=datetime.now(),
            calls_this_month=250,
            minutes_this_month=500.0,
            current_concurrent_calls=2
        )
        
        stats = tenant.get_usage_stats()
        
        assert stats["tenant_id"] == "test_010"
        assert stats["plan"] == "starter"
        assert stats["usage"]["calls"]["used"] == 250
        assert stats["usage"]["calls"]["limit"] == 1000
        assert stats["usage"]["calls"]["percentage"] == 25.0
        assert stats["usage"]["concurrent_calls"]["current"] == 2


class TestTenantManager:
    """Test TenantManager operations."""
    
    def test_tenant_manager_initialization(self):
        """Test that tenant manager initializes with demo tenant."""
        manager = TenantManager()
        
        assert len(manager.tenants) >= 1
        demo_tenant = manager.get_tenant("demo_tenant_001")
        assert demo_tenant is not None
        assert demo_tenant.name == "Demo Organization"
    
    def test_add_and_get_tenant(self):
        """Test adding and retrieving tenants."""
        manager = TenantManager()
        
        tenant = Tenant(
            tenant_id="test_011",
            name="New Org",
            plan="professional",
            api_key="new_key_123",
            created_at=datetime.now()
        )
        
        manager.add_tenant(tenant)
        
        retrieved = manager.get_tenant("test_011")
        assert retrieved is not None
        assert retrieved.name == "New Org"
    
    def test_get_tenant_by_api_key(self):
        """Test retrieving tenant by API key."""
        manager = TenantManager()
        
        tenant = Tenant(
            tenant_id="test_012",
            name="API Org",
            plan="starter",
            api_key="unique_api_key_456",
            created_at=datetime.now()
        )
        
        manager.add_tenant(tenant)
        
        retrieved = manager.get_tenant_by_api_key("unique_api_key_456")
        assert retrieved is not None
        assert retrieved.tenant_id == "test_012"
    
    def test_list_tenants(self):
        """Test listing all tenants."""
        manager = TenantManager()
        
        initial_count = len(manager.list_tenants())
        
        tenant1 = Tenant(
            tenant_id="test_013",
            name="Org 1",
            plan="free",
            api_key="key_1",
            created_at=datetime.now()
        )
        tenant2 = Tenant(
            tenant_id="test_014",
            name="Org 2",
            plan="enterprise",
            api_key="key_2",
            created_at=datetime.now()
        )
        
        manager.add_tenant(tenant1)
        manager.add_tenant(tenant2)
        
        tenants = manager.list_tenants()
        assert len(tenants) == initial_count + 2
    
    def test_total_usage_stats(self):
        """Test aggregate usage statistics."""
        manager = TenantManager()
        
        tenant1 = Tenant(
            tenant_id="test_015",
            name="Usage Org 1",
            plan="starter",
            api_key="usage_key_1",
            created_at=datetime.now(),
            calls_this_month=50,
            minutes_this_month=100.0
        )
        tenant2 = Tenant(
            tenant_id="test_016",
            name="Usage Org 2",
            plan="professional",
            api_key="usage_key_2",
            created_at=datetime.now(),
            calls_this_month=200,
            minutes_this_month=400.0
        )
        
        manager.add_tenant(tenant1)
        manager.add_tenant(tenant2)
        
        stats = manager.get_total_usage()
        
        assert stats["total_calls_this_month"] >= 250
        assert stats["total_minutes_this_month"] >= 500.0


class TestTenantIsolation:
    """Test data isolation between tenants."""
    
    def test_audit_log_isolation(self):
        """Test that tenants can only see their own audit logs."""
        ledger = AuditLedger()
        
        # Tenant A events
        ledger.append(
            run_id="run-a1",
            tenant_id="tenant_a",
            actor="agent",
            action="appointment.lookup",
            resource_id="APT-001",
            reason_code="query",
            policy_version="v1.0",
            permission="allow",
            idempotency_key="key-a1",
            tool_input_hash="hash-a1",
            result="success",
            trace_id="trace-a1"
        )
        
        ledger.append(
            run_id="run-a2",
            tenant_id="tenant_a",
            actor="agent",
            action="appointment.reschedule",
            resource_id="APT-001",
            reason_code="customer_request",
            policy_version="v1.0",
            permission="allow",
            idempotency_key="key-a2",
            tool_input_hash="hash-a2",
            result="success",
            trace_id="trace-a2"
        )
        
        # Tenant B events
        ledger.append(
            run_id="run-b1",
            tenant_id="tenant_b",
            actor="agent",
            action="appointment.lookup",
            resource_id="APT-002",
            reason_code="query",
            policy_version="v1.0",
            permission="allow",
            idempotency_key="key-b1",
            tool_input_hash="hash-b1",
            result="success",
            trace_id="trace-b1"
        )
        
        # Verify tenant A sees only their events
        tenant_a_events = ledger.get_audit_history_by_tenant("tenant_a")
        assert len(tenant_a_events) == 2
        assert all(e.tenant_id == "tenant_a" for e in tenant_a_events)
        
        # Verify tenant B sees only their events
        tenant_b_events = ledger.get_audit_history_by_tenant("tenant_b")
        assert len(tenant_b_events) == 1
        assert all(e.tenant_id == "tenant_b" for e in tenant_b_events)
        
        # Verify total integrity
        assert ledger.verify_integrity() is True
    
    def test_resource_isolation_within_tenant(self):
        """Test filtering resources within tenant scope."""
        ledger = AuditLedger()
        
        # Tenant A, Resource 1
        ledger.append(
            run_id="run-1",
            tenant_id="tenant_a",
            actor="agent",
            action="read",
            resource_id="RES-001",
            reason_code="query",
            policy_version="v1.0",
            permission="allow",
            idempotency_key="key-1",
            tool_input_hash="hash-1",
            result="success",
            trace_id="trace-1"
        )
        
        # Tenant A, Resource 2
        ledger.append(
            run_id="run-2",
            tenant_id="tenant_a",
            actor="agent",
            action="write",
            resource_id="RES-002",
            reason_code="update",
            policy_version="v1.0",
            permission="allow",
            idempotency_key="key-2",
            tool_input_hash="hash-2",
            result="success",
            trace_id="trace-2"
        )
        
        # Tenant B, Resource 1 (same ID, different tenant)
        ledger.append(
            run_id="run-3",
            tenant_id="tenant_b",
            actor="agent",
            action="read",
            resource_id="RES-001",
            reason_code="query",
            policy_version="v1.0",
            permission="allow",
            idempotency_key="key-3",
            tool_input_hash="hash-3",
            result="success",
            trace_id="trace-3"
        )
        
        # Get resource history for tenant A, RES-001
        res_events = ledger.get_audit_history_by_resource("tenant_a", "RES-001")
        assert len(res_events) == 1
        assert res_events[0].tenant_id == "tenant_a"
        assert res_events[0].resource_id == "RES-001"
        
        # Get resource history for tenant B, RES-001 (different data)
        res_events_b = ledger.get_audit_history_by_resource("tenant_b", "RES-001")
        assert len(res_events_b) == 1
        assert res_events_b[0].tenant_id == "tenant_b"
    
    def test_tenant_statistics_isolation(self):
        """Test that statistics are properly isolated per tenant."""
        ledger = AuditLedger()
        
        # Add events for tenant A
        for i in range(5):
            ledger.append(
                run_id=f"run-a{i}",
                tenant_id="tenant_a",
                actor="agent",
                action="appointment.lookup",
                resource_id=f"APT-{i}",
                reason_code="query",
                policy_version="v1.0",
                permission="allow",
                idempotency_key=f"key-a{i}",
                tool_input_hash=f"hash-a{i}",
                result="success",
                trace_id=f"trace-a{i}"
            )
        
        # Add events for tenant B
        for i in range(3):
            ledger.append(
                run_id=f"run-b{i}",
                tenant_id="tenant_b",
                actor="agent",
                action="appointment.cancel",
                resource_id=f"APT-{i}",
                reason_code="customer_request",
                policy_version="v1.0",
                permission="allow",
                idempotency_key=f"key-b{i}",
                tool_input_hash=f"hash-b{i}",
                result="success",
                trace_id=f"trace-b{i}"
            )
        
        # Get statistics for each tenant
        stats_a = ledger.get_tenant_statistics("tenant_a")
        stats_b = ledger.get_tenant_statistics("tenant_b")
        
        assert stats_a["total_events"] == 5
        assert stats_b["total_events"] == 3
        assert stats_a["actions"]["appointment.lookup"] == 5
        assert stats_b["actions"]["appointment.cancel"] == 3


class TestMiddleware:
    """Test tenant middleware functionality."""
    
    def test_middleware_allows_exempt_paths(self):
        """Test that exempt paths don't require authentication."""
        app = FastAPI()
        
        @app.get("/health")
        async def health():
            return {"status": "healthy"}
        
        @app.get("/")
        async def root():
            return {"message": "Welcome"}
        
        app.add_middleware(TenantMiddleware, allow_demo_mode=False)
        client = TestClient(app)
        
        # These should work without authentication
        response = client.get("/health")
        assert response.status_code == 200
        
        response = client.get("/")
        assert response.status_code == 200
    
    def test_middleware_logic_demo_mode(self):
        """Test middleware allows demo mode when enabled."""
        app = FastAPI()
        
        @app.get("/api/test")
        async def test_endpoint():
            return {"status": "ok"}
        
        # With demo mode enabled, should allow unauthenticated requests
        app.add_middleware(TenantMiddleware, allow_demo_mode=True)
        client = TestClient(app)
        
        response = client.get("/api/test")
        # Should succeed in demo mode
        assert response.status_code == 200


class TestConcurrentCallLimits:
    """Test concurrent call limit enforcement."""
    
    def test_concurrent_call_tracking(self):
        """Test that concurrent calls are tracked correctly."""
        tenant = Tenant(
            tenant_id="test_017",
            name="Concurrent Test Org",
            plan="starter",  # 5 concurrent calls max
            api_key="concurrent_key",
            created_at=datetime.now()
        )
        
        # Start 5 calls (at limit)
        for i in range(5):
            tenant.start_call()
        
        assert tenant.current_concurrent_calls == 5
        
        # Try to start 6th call
        can_call, reason = tenant.can_make_call()
        assert can_call is False
        
        # End one call
        tenant.end_call()
        assert tenant.current_concurrent_calls == 4
        
        # Now should be able to make call
        can_call, reason = tenant.can_make_call()
        assert can_call is True
    
    def test_concurrent_calls_dont_go_negative(self):
        """Test that concurrent call count doesn't go below zero."""
        tenant = Tenant(
            tenant_id="test_018",
            name="Edge Case Org",
            plan="professional",
            api_key="edge_key",
            created_at=datetime.now()
        )
        
        # Try to end call when none are active
        tenant.end_call()
        assert tenant.current_concurrent_calls == 0
        
        # Multiple end calls
        tenant.end_call()
        tenant.end_call()
        assert tenant.current_concurrent_calls == 0


class TestRateLimiting:
    """Test rate limiting per tenant."""
    
    def test_monthly_call_limit_enforcement(self):
        """Test that monthly call limits are enforced."""
        tenant = Tenant(
            tenant_id="test_019",
            name="Limited Org",
            plan="free",  # 100 calls per month
            api_key="limited_key",
            created_at=datetime.now(),
            calls_this_month=99
        )
        
        # Should allow one more call
        can_call, reason = tenant.can_make_call()
        assert can_call is True
        
        # Make that call
        tenant.record_call(2.0)
        
        # Should now be blocked
        can_call, reason = tenant.can_make_call()
        assert can_call is False
        assert "Monthly limit" in reason
    
    def test_minutes_limit_enforcement(self):
        """Test that monthly minutes limits are enforced."""
        tenant = Tenant(
            tenant_id="test_020",
            name="Minutes Org",
            plan="free",  # 300 minutes per month
            api_key="minutes_key",
            created_at=datetime.now(),
            minutes_this_month=299.5
        )
        
        # Should still allow call (barely under limit)
        can_call, reason = tenant.can_make_call()
        assert can_call is True
        
        # Use up remaining minutes
        tenant.record_call(1.0)
        
        # Should now be blocked
        can_call, reason = tenant.can_make_call()
        assert can_call is False
        assert "minutes exhausted" in reason


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])


def test_tenant_middleware_does_not_exempt_every_route_or_trust_tenant_id():
    from api.middleware import TenantMiddleware

    middleware = TenantMiddleware(FastAPI(), allow_demo_mode=False)
    assert middleware._is_exempt_path("/") is True
    assert middleware._is_exempt_path("/api/v1/tickets") is False

    protected = FastAPI()
    protected.add_middleware(TenantMiddleware, allow_demo_mode=False)

    @protected.get("/private")
    def private_endpoint():
        return {"ok": True}

    client = TestClient(protected)
    tenant = get_tenant_manager().get_tenant("demo_tenant_001")
    missing_key = client.get("/private", headers={"X-Tenant-ID": tenant.tenant_id})
    assert missing_key.status_code == 401

    valid = client.get("/private", headers={"X-API-Key": tenant.api_key, "X-Tenant-ID": tenant.tenant_id})
    assert valid.status_code == 200

    mismatch = client.get("/private", headers={"X-API-Key": tenant.api_key, "X-Tenant-ID": "another-tenant"})
    assert mismatch.status_code == 401

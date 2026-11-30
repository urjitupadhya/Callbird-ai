"""Tenant context middleware for multi-tenancy support.

Extracts tenant_id from request headers or JWT claims, validates tenant,
and sets tenant context for the request lifecycle.
"""

import logging
from contextvars import ContextVar
from typing import Callable, Optional
from fastapi import Request, HTTPException, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from core.tenant import get_tenant_manager, Tenant
import time

logger = logging.getLogger(__name__)


class TenantContext:
    """Thread-local tenant context storage."""
    
    def __init__(self):
        self._tenant: ContextVar[Optional[Tenant]] = ContextVar("tenant_context", default=None)
    
    def set_tenant(self, tenant: Tenant):
        """Set current tenant."""
        self._tenant.set(tenant)
    
    def get_tenant(self) -> Optional[Tenant]:
        """Get current tenant."""
        return self._tenant.get()
    
    def clear(self):
        """Clear tenant context."""
        self._tenant.set(None)


# Global tenant context
_tenant_context = TenantContext()


def get_current_tenant() -> Optional[Tenant]:
    """Get current tenant from context."""
    return _tenant_context.get_tenant()


class TenantMiddleware(BaseHTTPMiddleware):
    """Middleware to extract and validate tenant from request.
    
    Supports:
    - X-Tenant-ID header with API key authentication
    - X-API-Key header for tenant lookup
    - JWT claims (future enhancement)
    
    Enforces:
    - Valid tenant existence
    - Active tenant status
    - Rate limiting per tenant
    """
    
    # Routes that don't require tenant authentication
    EXEMPT_PATHS = [
        "/",
        "/health",
        "/docs",
        "/openapi.json",
        "/redoc",
        "/dashboard",
        "/voice-selector.html",
        "/api/v1/health",
    ]
    
    def __init__(self, app, allow_demo_mode: bool = True):
        """Initialize middleware.
        
        Args:
            app: FastAPI application
            allow_demo_mode: Allow requests without tenant for demo (default: True)
        """
        super().__init__(app)
        self.allow_demo_mode = allow_demo_mode
        # Resolve lazily during a request so application lifespan can initialize
        # database tables and connections before tenant records are loaded.
        self.tenant_manager = None
    
    async def dispatch(self, request: Request, call_next: Callable):
        """Process request with tenant context.
        
        Args:
            request: Incoming request
            call_next: Next middleware/handler
            
        Returns:
            Response with tenant context
        """
        # Clear previous context
        _tenant_context.clear()

        # CORS preflight requests do not carry credentials; CORS itself limits
        # which browser origins can use the authenticated API.
        if request.method == "OPTIONS":
            return await call_next(request)
        
        # Check if path is exempt
        if self._is_exempt_path(request.url.path):
            return await call_next(request)
        
        try:
            if self.tenant_manager is None:
                self.tenant_manager = get_tenant_manager()
            # Extract tenant
            tenant = await self._extract_tenant(request)
            
            if tenant:
                # Validate tenant
                if not tenant.is_active:
                    return JSONResponse(
                        status_code=status.HTTP_403_FORBIDDEN,
                        content={
                            "error": "tenant_inactive",
                            "message": "Your account is currently inactive. Please contact support."
                        }
                    )
                
                # Set tenant context
                _tenant_context.set_tenant(tenant)
                request.state.tenant = tenant
                request.state.tenant_id = tenant.tenant_id
                
                # Check rate limits for API endpoints
                if request.url.path.startswith("/api/"):
                    rate_limit_result = await self._check_rate_limits(tenant, request)
                    if rate_limit_result:
                        return rate_limit_result
                
                logger.info(
                    f"Request from tenant {tenant.tenant_id} ({tenant.name}) "
                    f"- Plan: {tenant.plan}"
                )
            elif not self.allow_demo_mode:
                # Strict mode: reject requests without tenant
                return JSONResponse(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    content={
                        "error": "missing_tenant",
                        "message": "Tenant authentication required. "
                                   "Provide X-Tenant-ID and X-API-Key headers."
                    }
                )
            else:
                # Demo mode: use default tenant
                demo_tenant = self.tenant_manager.get_tenant("demo_tenant_001")
                if demo_tenant:
                    _tenant_context.set_tenant(demo_tenant)
                    request.state.tenant = demo_tenant
                    request.state.tenant_id = demo_tenant.tenant_id
                    logger.debug("Using demo tenant for unauthenticated request")
            
            # Process request
            response = await call_next(request)
            
            # Add tenant info to response headers
            if tenant:
                response.headers["X-Tenant-ID"] = tenant.tenant_id
                response.headers["X-Tenant-Plan"] = tenant.plan
            
            return response
            
        except HTTPException as e:
            return JSONResponse(
                status_code=e.status_code,
                content={"error": "authentication_error", "message": str(e.detail)}
            )
        except Exception as e:
            logger.error(f"Error in tenant middleware: {e}", exc_info=True)
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={"error": "internal_error", "message": "Failed to process tenant context"}
            )
        finally:
            # Always clear context after request
            _tenant_context.clear()
    
    def _is_exempt_path(self, path: str) -> bool:
        """Check if path is exempt from tenant authentication.
        
        Args:
            path: Request path
            
        Returns:
            True if exempt
        """
        if path == "/":
            return True
        return any(
            path == exempt or (exempt != "/" and path.startswith(exempt.rstrip("/") + "/"))
            for exempt in self.EXEMPT_PATHS
        )
    
    async def _extract_tenant(self, request: Request) -> Optional[Tenant]:
        """Extract tenant from request headers.
        
        Priority:
        1. X-API-Key header -> lookup tenant
        2. X-Tenant-ID header + X-API-Key -> validate combination
        3. Authorization header JWT claims (future)
        
        Args:
            request: Incoming request
            
        Returns:
            Tenant object or None
            
        Raises:
            HTTPException: If authentication fails
        """
        # Method 1: X-API-Key lookup
        api_key = request.headers.get("X-API-Key") or request.headers.get("x-api-key")
        tenant_id = request.headers.get("X-Tenant-ID") or request.headers.get("x-tenant-id")
        if api_key:
            tenant = self.tenant_manager.get_tenant_by_api_key(api_key)
            if tenant:
                if tenant_id and tenant.tenant_id != tenant_id:
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="API key does not match tenant",
                    )
                return tenant
            else:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid API key"
                )
        
        # Method 2: X-Tenant-ID + X-API-Key combination
        if tenant_id:
            tenant = self.tenant_manager.get_tenant(tenant_id)
            if not tenant:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Tenant {tenant_id} not found"
                )
            
            # Tenant IDs are identifiers, not credentials. Always require a
            # valid API key and compare it in constant time.
            if not api_key:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="API key required",
                )
            import hmac
            if not hmac.compare_digest(tenant.api_key, api_key):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="API key does not match tenant"
                )
            
            return tenant
        
        # Method 3: JWT claims (future enhancement)
        # auth_header = request.headers.get("Authorization")
        # if auth_header and auth_header.startswith("Bearer "):
        #     token = auth_header[7:]
        #     claims = decode_jwt(token)
        #     tenant_id = claims.get("tenant_id")
        #     return self.tenant_manager.get_tenant(tenant_id)
        
        return None
    
    async def _check_rate_limits(
        self,
        tenant: Tenant,
        request: Request
    ) -> Optional[JSONResponse]:
        """Check tenant rate limits.
        
        Args:
            tenant: Tenant object
            request: Request object
            
        Returns:
            Error response if limits exceeded, None otherwise
        """
        # Check if tenant can make calls
        can_call, reason = tenant.can_make_call()
        
        if not can_call:
            logger.warning(
                f"Rate limit exceeded for tenant {tenant.tenant_id}: {reason}"
            )
            
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "error": "rate_limit_exceeded",
                    "message": reason,
                    "tenant_id": tenant.tenant_id,
                    "plan": tenant.plan,
                    "usage": tenant.get_usage_stats()["usage"],
                    "retry_after": 3600  # Retry after 1 hour
                },
                headers={
                    "Retry-After": "3600",
                    "X-RateLimit-Limit": str(tenant.get_plan().max_calls_per_month),
                    "X-RateLimit-Remaining": str(
                        max(0, tenant.get_plan().max_calls_per_month - tenant.calls_this_month)
                    ),
                    "X-RateLimit-Reset": str(int(time.time()) + 3600)
                }
            )
        
        return None

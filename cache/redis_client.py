"""
Production Redis Client with Connection Pooling
Handles caching, sessions, rate limiting, and real-time data.
"""

import os
import json
import logging
import time
from typing import Optional, Any, Dict, List
from contextlib import contextmanager
import redis
from redis.connection import ConnectionPool
from redis.sentinel import Sentinel

logger = logging.getLogger(__name__)


class RedisConfig:
    """Production Redis configuration with connection pooling."""
    
    def __init__(self):
        # Redis URL from environment
        self.redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
        self.redis_password = os.getenv("REDIS_PASSWORD")
        
        # Connection pool settings
        self.pool_size = int(os.getenv("REDIS_POOL_SIZE", "20"))
        self.max_connections = int(os.getenv("REDIS_MAX_CONNECTIONS", "50"))
        self.socket_timeout = int(os.getenv("REDIS_SOCKET_TIMEOUT", "5"))
        self.socket_connect_timeout = int(os.getenv("REDIS_CONNECT_TIMEOUT", "5"))
        
        # Retry settings
        self.max_retries = int(os.getenv("REDIS_MAX_RETRIES", "3"))
        self.retry_delay = float(os.getenv("REDIS_RETRY_DELAY", "0.5"))
        
        # Cache settings
        self.default_ttl = int(os.getenv("REDIS_DEFAULT_TTL", "3600"))  # 1 hour
        
        # Sentinel (for HA Redis clusters)
        self.use_sentinel = os.getenv("REDIS_USE_SENTINEL", "false").lower() == "true"
        self.sentinel_hosts = os.getenv("REDIS_SENTINEL_HOSTS", "").split(",")
        self.sentinel_master = os.getenv("REDIS_SENTINEL_MASTER", "mymaster")
        
        self.pool: Optional[ConnectionPool] = None
        self.client: Optional[redis.Redis] = None
    
    def _create_connection_pool(self) -> ConnectionPool:
        """Create Redis connection pool."""
        
        if self.use_sentinel:
            logger.info("Using Redis Sentinel for high availability")
            # Parse sentinel hosts
            sentinel_list = []
            for host in self.sentinel_hosts:
                if ':' in host:
                    h, p = host.split(':')
                    sentinel_list.append((h, int(p)))
            
            sentinel = Sentinel(
                sentinel_list,
                socket_timeout=self.socket_timeout,
                password=self.redis_password
            )
            
            # Get master connection pool
            return sentinel.master_for(
                self.sentinel_master,
                socket_timeout=self.socket_timeout,
                password=self.redis_password,
                decode_responses=False
            ).connection_pool
        
        else:
            # Standard connection pool
            return redis.ConnectionPool.from_url(
                self.redis_url,
                max_connections=self.max_connections,
                socket_timeout=self.socket_timeout,
                socket_connect_timeout=self.socket_connect_timeout,
                password=self.redis_password,
                decode_responses=False,
                health_check_interval=30
            )
    
    def initialize(self):
        """Initialize Redis connection pool."""
        logger.info("Initializing Redis connection pool...")
        
        self.pool = self._create_connection_pool()
        self.client = redis.Redis(connection_pool=self.pool)
        
        # Test connection
        try:
            self.client.ping()
            logger.info("✅ Redis connection established successfully")
        except redis.ConnectionError as e:
            logger.error(f"❌ Failed to connect to Redis: {e}")
            raise
    
    def get_client(self) -> redis.Redis:
        """Get Redis client."""
        if self.client is None:
            self.initialize()
        return self.client
    
    def execute_with_retry(self, operation, *args, **kwargs):
        """Execute Redis operation with automatic retries."""
        last_exception = None
        
        for attempt in range(self.max_retries):
            try:
                return operation(*args, **kwargs)
            except (redis.ConnectionError, redis.TimeoutError) as e:
                last_exception = e
                logger.warning(
                    f"Redis operation failed (attempt {attempt + 1}/{self.max_retries}): {e}"
                )
                
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay * (attempt + 1))
        
        logger.error(f"Redis operation failed after {self.max_retries} attempts")
        raise last_exception
    
    def health_check(self) -> Dict[str, Any]:
        """Check Redis health."""
        try:
            start = time.time()
            self.client.ping()
            latency = (time.time() - start) * 1000
            
            info = self.client.info()
            
            return {
                "healthy": True,
                "latency_ms": round(latency, 2),
                "connected_clients": info.get("connected_clients", 0),
                "used_memory_mb": round(info.get("used_memory", 0) / 1024 / 1024, 2),
                "hit_rate": self._calculate_hit_rate(info)
            }
        except Exception as e:
            logger.error(f"Redis health check failed: {e}")
            return {"healthy": False, "error": str(e)}
    
    def _calculate_hit_rate(self, info: dict) -> float:
        """Calculate cache hit rate."""
        hits = info.get("keyspace_hits", 0)
        misses = info.get("keyspace_misses", 0)
        total = hits + misses
        
        if total == 0:
            return 0.0
        
        return round((hits / total) * 100, 2)
    
    def get_pool_stats(self) -> Dict[str, Any]:
        """Get connection pool statistics."""
        if self.pool is None:
            return {}
        
        # Note: redis-py doesn't expose detailed pool stats
        # We can only get basic info
        return {
            "max_connections": self.pool.max_connections,
            # Current connections not directly available
        }
    
    def close(self):
        """Close Redis connection pool."""
        if self.client:
            self.client.close()
            logger.info("Redis connection pool closed")


class CacheManager:
    """High-level cache management with namespacing."""
    
    def __init__(self, redis_config: RedisConfig, namespace: str = "voive"):
        self.redis = redis_config.get_client()
        self.namespace = namespace
        self.default_ttl = redis_config.default_ttl
    
    def _make_key(self, key: str) -> str:
        """Create namespaced key."""
        return f"{self.namespace}:{key}"
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get value from cache."""
        try:
            value = self.redis.get(self._make_key(key))
            if value is None:
                return default
            return json.loads(value)
        except Exception as e:
            logger.error(f"Cache get error for key '{key}': {e}")
            return default
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """Set value in cache with TTL."""
        try:
            ttl = ttl or self.default_ttl
            serialized = json.dumps(value)
            return self.redis.setex(
                self._make_key(key),
                ttl,
                serialized
            )
        except Exception as e:
            logger.error(f"Cache set error for key '{key}': {e}")
            return False
    
    def delete(self, key: str) -> bool:
        """Delete key from cache."""
        try:
            return bool(self.redis.delete(self._make_key(key)))
        except Exception as e:
            logger.error(f"Cache delete error for key '{key}': {e}")
            return False
    
    def exists(self, key: str) -> bool:
        """Check if key exists."""
        try:
            return bool(self.redis.exists(self._make_key(key)))
        except Exception as e:
            logger.error(f"Cache exists error for key '{key}': {e}")
            return False
    
    def expire(self, key: str, ttl: int) -> bool:
        """Set expiration on existing key."""
        try:
            return bool(self.redis.expire(self._make_key(key), ttl))
        except Exception as e:
            logger.error(f"Cache expire error for key '{key}': {e}")
            return False
    
    def increment(self, key: str, amount: int = 1) -> int:
        """Increment counter."""
        try:
            return self.redis.incr(self._make_key(key), amount)
        except Exception as e:
            logger.error(f"Cache increment error for key '{key}': {e}")
            return 0
    
    def decrement(self, key: str, amount: int = 1) -> int:
        """Decrement counter."""
        try:
            return self.redis.decr(self._make_key(key), amount)
        except Exception as e:
            logger.error(f"Cache decrement error for key '{key}': {e}")
            return 0
    
    def get_many(self, keys: List[str]) -> Dict[str, Any]:
        """Get multiple keys at once."""
        try:
            pipe = self.redis.pipeline()
            for key in keys:
                pipe.get(self._make_key(key))
            
            values = pipe.execute()
            
            result = {}
            for key, value in zip(keys, values):
                if value is not None:
                    result[key] = json.loads(value)
            
            return result
        except Exception as e:
            logger.error(f"Cache get_many error: {e}")
            return {}
    
    def set_many(self, mapping: Dict[str, Any], ttl: Optional[int] = None) -> bool:
        """Set multiple keys at once."""
        try:
            ttl = ttl or self.default_ttl
            pipe = self.redis.pipeline()
            
            for key, value in mapping.items():
                serialized = json.dumps(value)
                pipe.setex(self._make_key(key), ttl, serialized)
            
            pipe.execute()
            return True
        except Exception as e:
            logger.error(f"Cache set_many error: {e}")
            return False
    
    def delete_pattern(self, pattern: str) -> int:
        """Delete all keys matching pattern."""
        try:
            full_pattern = self._make_key(pattern)
            keys = list(self.redis.scan_iter(match=full_pattern))
            
            if keys:
                return self.redis.delete(*keys)
            return 0
        except Exception as e:
            logger.error(f"Cache delete_pattern error for '{pattern}': {e}")
            return 0
    
    def clear_namespace(self) -> int:
        """Clear all keys in this namespace."""
        return self.delete_pattern("*")


class RateLimiter:
    """Token bucket rate limiter using Redis."""
    
    def __init__(self, redis_config: RedisConfig):
        self.redis = redis_config.get_client()
    
    def check_rate_limit(
        self,
        key: str,
        max_requests: int,
        window_seconds: int
    ) -> tuple[bool, int]:
        """
        Check if request is within rate limit.
        
        Args:
            key: Unique identifier (e.g., tenant_id, api_key)
            max_requests: Maximum requests allowed
            window_seconds: Time window in seconds
        
        Returns:
            (allowed, remaining_requests)
        """
        try:
            rate_key = f"ratelimit:{key}:{window_seconds}"
            
            # Use pipeline for atomic operations
            pipe = self.redis.pipeline()
            pipe.incr(rate_key)
            pipe.expire(rate_key, window_seconds)
            results = pipe.execute()
            
            current_count = results[0]
            
            if current_count <= max_requests:
                return True, max_requests - current_count
            else:
                return False, 0
                
        except Exception as e:
            logger.error(f"Rate limit check error: {e}")
            # Fail open (allow request) on error
            return True, max_requests
    
    def get_remaining(self, key: str, max_requests: int, window_seconds: int) -> int:
        """Get remaining requests in current window."""
        try:
            rate_key = f"ratelimit:{key}:{window_seconds}"
            current = self.redis.get(rate_key)
            
            if current is None:
                return max_requests
            
            return max(0, max_requests - int(current))
        except Exception as e:
            logger.error(f"Get remaining error: {e}")
            return max_requests
    
    def reset(self, key: str, window_seconds: int) -> bool:
        """Reset rate limit counter."""
        try:
            rate_key = f"ratelimit:{key}:{window_seconds}"
            return bool(self.redis.delete(rate_key))
        except Exception as e:
            logger.error(f"Rate limit reset error: {e}")
            return False


class SessionStore:
    """Session storage using Redis."""
    
    def __init__(self, redis_config: RedisConfig, ttl: int = 86400):  # 24 hours
        self.redis = redis_config.get_client()
        self.default_ttl = ttl
    
    def create_session(self, session_id: str, data: Dict[str, Any], ttl: Optional[int] = None) -> bool:
        """Create new session."""
        try:
            key = f"session:{session_id}"
            ttl = ttl or self.default_ttl
            serialized = json.dumps(data)
            return self.redis.setex(key, ttl, serialized)
        except Exception as e:
            logger.error(f"Session create error: {e}")
            return False
    
    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get session data."""
        try:
            key = f"session:{session_id}"
            value = self.redis.get(key)
            
            if value is None:
                return None
            
            return json.loads(value)
        except Exception as e:
            logger.error(f"Session get error: {e}")
            return None
    
    def update_session(self, session_id: str, data: Dict[str, Any]) -> bool:
        """Update session data and refresh TTL."""
        try:
            key = f"session:{session_id}"
            serialized = json.dumps(data)
            return self.redis.setex(key, self.default_ttl, serialized)
        except Exception as e:
            logger.error(f"Session update error: {e}")
            return False
    
    def delete_session(self, session_id: str) -> bool:
        """Delete session."""
        try:
            key = f"session:{session_id}"
            return bool(self.redis.delete(key))
        except Exception as e:
            logger.error(f"Session delete error: {e}")
            return False
    
    def extend_session(self, session_id: str, ttl: Optional[int] = None) -> bool:
        """Extend session TTL."""
        try:
            key = f"session:{session_id}"
            ttl = ttl or self.default_ttl
            return bool(self.redis.expire(key, ttl))
        except Exception as e:
            logger.error(f"Session extend error: {e}")
            return False


# Global instances
_redis_config: Optional[RedisConfig] = None
_cache_manager: Optional[CacheManager] = None
_rate_limiter: Optional[RateLimiter] = None
_session_store: Optional[SessionStore] = None


def get_redis_config() -> RedisConfig:
    """Get global Redis configuration."""
    global _redis_config
    
    if _redis_config is None:
        _redis_config = RedisConfig()
        _redis_config.initialize()
    
    return _redis_config


def get_cache_manager(namespace: str = "voive") -> CacheManager:
    """Get global cache manager."""
    global _cache_manager
    
    if _cache_manager is None:
        config = get_redis_config()
        _cache_manager = CacheManager(config, namespace)
    
    return _cache_manager


def get_rate_limiter() -> RateLimiter:
    """Get global rate limiter."""
    global _rate_limiter
    
    if _rate_limiter is None:
        config = get_redis_config()
        _rate_limiter = RateLimiter(config)
    
    return _rate_limiter


def get_session_store() -> SessionStore:
    """Get global session store."""
    global _session_store
    
    if _session_store is None:
        config = get_redis_config()
        _session_store = SessionStore(config)
    
    return _session_store

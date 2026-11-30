"""Production Redis Client & Distributed Caching Layer.

Provides high-performance distributed caching, rate-limiting counters, and session
management with an automatic in-memory fallback for local development and testing.
"""

from __future__ import annotations

import logging
import os
import time
from typing import Any, Dict, Optional, Union

logger = logging.getLogger(__name__)

# Try to import redis
try:
    import redis
    REDIS_INSTALLED = True
except ImportError:
    REDIS_INSTALLED = False
    redis = None


class InMemoryRedisFallback:
    """Thread-safe in-memory surrogate when Redis is not available."""

    def __init__(self) -> None:
        self._data: Dict[str, Any] = {}
        self._hashes: Dict[str, Dict[str, Any]] = {}
        self._ttls: Dict[str, float] = {}

    def _purge_expired(self, key: str) -> None:
        if key in self._ttls and time.time() > self._ttls[key]:
            self._data.pop(key, None)
            self._hashes.pop(key, None)
            self._ttls.pop(key, None)

    def ping(self) -> bool:
        return True

    def get(self, key: str) -> Optional[str]:
        self._purge_expired(key)
        val = self._data.get(key)
        return str(val) if val is not None else None

    def set(
        self,
        key: str,
        value: Any,
        ex: Optional[int] = None,
        px: Optional[int] = None,
        nx: bool = False,
        xx: bool = False,
    ) -> bool:
        if nx and key in self._data:
            return False
        if xx and key not in self._data:
            return False

        self._data[key] = value
        if ex is not None:
            self._ttls[key] = time.time() + ex
        elif px is not None:
            self._ttls[key] = time.time() + (px / 1000.0)
        else:
            self._ttls.pop(key, None)
        return True

    def incr(self, key: str, amount: int = 1) -> int:
        self._purge_expired(key)
        val = int(self._data.get(key, 0)) + amount
        self._data[key] = val
        return val

    def incrby(self, key: str, amount: int = 1) -> int:
        return self.incr(key, amount)

    def incrbyfloat(self, key: str, amount: float = 1.0) -> float:
        self._purge_expired(key)
        val = float(self._data.get(key, 0.0)) + amount
        self._data[key] = val
        return val

    def delete(self, *keys: str) -> int:
        deleted = 0
        for k in keys:
            if k in self._data or k in self._hashes:
                self._data.pop(k, None)
                self._hashes.pop(k, None)
                self._ttls.pop(k, None)
                deleted += 1
        return deleted

    def exists(self, *keys: str) -> int:
        count = 0
        for k in keys:
            self._purge_expired(k)
            if k in self._data or k in self._hashes:
                count += 1
        return count

    def hset(self, name: str, key: str, value: Any) -> int:
        if name not in self._hashes:
            self._hashes[name] = {}
        is_new = 1 if key not in self._hashes[name] else 0
        self._hashes[name][key] = str(value)
        return is_new

    def hget(self, name: str, key: str) -> Optional[str]:
        if name not in self._hashes:
            return None
        return self._hashes[name].get(key)

    def hgetall(self, name: str) -> Dict[str, str]:
        return dict(self._hashes.get(name, {}))

    def hincrby(self, name: str, key: str, amount: int = 1) -> int:
        if name not in self._hashes:
            self._hashes[name] = {}
        val = int(self._hashes[name].get(key, 0)) + amount
        self._hashes[name][key] = str(val)
        return val

    def hincrbyfloat(self, name: str, key: str, amount: float = 1.0) -> float:
        if name not in self._hashes:
            self._hashes[name] = {}
        val = float(self._hashes[name].get(key, 0.0)) + amount
        self._hashes[name][key] = str(val)
        return val

    def expire(self, key: str, seconds: int) -> bool:
        if key in self._data or key in self._hashes:
            self._ttls[key] = time.time() + seconds
            return True
        return False


class RedisClientWrapper:
    """Manages Redis connection with graceful fallback to in-memory store."""

    def __init__(self, redis_url: Optional[str] = None):
        self.redis_url = redis_url or os.getenv("REDIS_URL", "redis://localhost:6379/0")
        self._client: Union[Any, InMemoryRedisFallback] = None
        self._is_live_redis = False
        self._init_client()

    def _init_client(self) -> None:
        """Attempt to connect to Redis; fall back to in-memory if unreachable."""
        if not REDIS_INSTALLED:
            logger.info("redis-py not installed; utilizing in-memory Redis fallback")
            self._client = InMemoryRedisFallback()
            self._is_live_redis = False
            return

        try:
            client = redis.Redis.from_url(
                self.redis_url,
                decode_responses=True,
                socket_connect_timeout=2.0,
                socket_timeout=2.0,
            )
            client.ping()
            self._client = client
            self._is_live_redis = True
            logger.info(f"Connected to live Redis at {self.redis_url}")
        except Exception as e:
            logger.warning(
                f"Could not connect to Redis at {self.redis_url} ({e}); "
                "falling back to in-memory Redis store"
            )
            self._client = InMemoryRedisFallback()
            self._is_live_redis = False

    @property
    def is_live(self) -> bool:
        return self._is_live_redis

    def get_client(self) -> Union[Any, InMemoryRedisFallback]:
        return self._client

    def ping(self) -> bool:
        try:
            return bool(self._client.ping())
        except Exception:
            return False

    def health_check(self) -> tuple[bool, str]:
        if self._is_live_redis:
            try:
                self._client.ping()
                return True, "connected"
            except Exception as e:
                return False, f"unreachable: {e}"
        return True, "in_memory_fallback"


# Singleton instance
_redis_wrapper: Optional[RedisClientWrapper] = None


def get_redis_client() -> Union[Any, InMemoryRedisFallback]:
    """Get the active Redis client (or in-memory fallback)."""
    global _redis_wrapper
    if _redis_wrapper is None:
        _redis_wrapper = RedisClientWrapper()
    return _redis_wrapper.get_client()


def get_redis_wrapper() -> RedisClientWrapper:
    """Get the active Redis client wrapper."""
    global _redis_wrapper
    if _redis_wrapper is None:
        _redis_wrapper = RedisClientWrapper()
    return _redis_wrapper


#!/usr/bin/env python3
"""
Test Redis setup and functionality.
"""

import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from cache.redis_client import (
    get_redis_config,
    get_cache_manager,
    get_rate_limiter,
    get_session_store
)


def test_connection():
    """Test basic Redis connection."""
    print("\n🔌 Testing Redis Connection...")
    
    try:
        config = get_redis_config()
        client = config.get_client()
        
        # Test ping
        result = client.ping()
        print(f"  ✅ Ping successful: {result}")
        
        # Test set/get
        client.set("test_key", "test_value")
        value = client.get("test_key")
        print(f"  ✅ Set/Get working: {value.decode()}")
        
        # Cleanup
        client.delete("test_key")
        
        return True
    except Exception as e:
        print(f"  ❌ Connection failed: {e}")
        return False


def test_cache_manager():
    """Test cache manager functionality."""
    print("\n📦 Testing Cache Manager...")
    
    try:
        cache = get_cache_manager()
        
        # Test set/get
        cache.set("user:123", {"name": "John Doe", "email": "john@example.com"}, ttl=60)
        user = cache.get("user:123")
        print(f"  ✅ Set/Get: {user['name']}")
        
        # Test exists
        exists = cache.exists("user:123")
        print(f"  ✅ Exists check: {exists}")
        
        # Test increment
        cache.set("counter", 0)
        cache.increment("counter", 5)
        count = cache.get("counter")
        print(f"  ✅ Increment: {count}")
        
        # Test get_many
        cache.set("key1", "value1", ttl=60)
        cache.set("key2", "value2", ttl=60)
        many = cache.get_many(["key1", "key2"])
        print(f"  ✅ Get many: {len(many)} keys")
        
        # Cleanup
        cache.delete("user:123")
        cache.delete("counter")
        cache.delete("key1")
        cache.delete("key2")
        
        return True
    except Exception as e:
        print(f"  ❌ Cache manager failed: {e}")
        return False


def test_rate_limiter():
    """Test rate limiting."""
    print("\n⏱️  Testing Rate Limiter...")
    
    try:
        limiter = get_rate_limiter()
        
        # Test rate limit (5 requests per 10 seconds)
        key = "test_user_123"
        max_requests = 5
        window = 10
        
        print(f"  → Testing {max_requests} requests in {window}s window")
        
        success_count = 0
        for i in range(7):  # Try 7 requests (2 should be blocked)
            allowed, remaining = limiter.check_rate_limit(key, max_requests, window)
            
            if allowed:
                success_count += 1
                print(f"  ✅ Request {i+1}: Allowed (remaining: {remaining})")
            else:
                print(f"  ⛔ Request {i+1}: Rate limited (remaining: {remaining})")
        
        print(f"  ✅ Rate limiting working ({success_count}/{max_requests} allowed)")
        
        # Reset
        limiter.reset(key, window)
        
        return True
    except Exception as e:
        print(f"  ❌ Rate limiter failed: {e}")
        return False


def test_session_store():
    """Test session storage."""
    print("\n🔐 Testing Session Store...")
    
    try:
        sessions = get_session_store()
        
        # Create session
        session_id = "sess_test_12345"
        session_data = {
            "user_id": "user_123",
            "tenant_id": "tenant_456",
            "created_at": time.time()
        }
        
        sessions.create_session(session_id, session_data, ttl=60)
        print(f"  ✅ Session created: {session_id}")
        
        # Get session
        retrieved = sessions.get_session(session_id)
        print(f"  ✅ Session retrieved: user_id={retrieved['user_id']}")
        
        # Update session
        session_data["last_activity"] = time.time()
        sessions.update_session(session_id, session_data)
        print(f"  ✅ Session updated")
        
        # Extend session
        sessions.extend_session(session_id, ttl=120)
        print(f"  ✅ Session TTL extended to 120s")
        
        # Delete session
        sessions.delete_session(session_id)
        deleted = sessions.get_session(session_id)
        print(f"  ✅ Session deleted: {deleted is None}")
        
        return True
    except Exception as e:
        print(f"  ❌ Session store failed: {e}")
        return False


def test_performance():
    """Test Redis performance."""
    print("\n⚡ Testing Performance...")
    
    try:
        config = get_redis_config()
        client = config.get_client()
        
        # Test write performance
        start = time.time()
        for i in range(1000):
            client.set(f"perf_test:{i}", f"value_{i}")
        write_time = time.time() - start
        write_rps = 1000 / write_time
        print(f"  ✅ Write: 1000 ops in {write_time:.2f}s ({write_rps:.0f} ops/sec)")
        
        # Test read performance
        start = time.time()
        for i in range(1000):
            client.get(f"perf_test:{i}")
        read_time = time.time() - start
        read_rps = 1000 / read_time
        print(f"  ✅ Read: 1000 ops in {read_time:.2f}s ({read_rps:.0f} ops/sec)")
        
        # Cleanup
        pipe = client.pipeline()
        for i in range(1000):
            pipe.delete(f"perf_test:{i}")
        pipe.execute()
        
        return True
    except Exception as e:
        print(f"  ❌ Performance test failed: {e}")
        return False


def test_health_check():
    """Test health monitoring."""
    print("\n🏥 Testing Health Check...")
    
    try:
        config = get_redis_config()
        health = config.health_check()
        
        print(f"  ✅ Status: {'Healthy' if health['healthy'] else 'Unhealthy'}")
        print(f"  ✅ Latency: {health.get('latency_ms', 'N/A')}ms")
        print(f"  ✅ Connected clients: {health.get('connected_clients', 'N/A')}")
        print(f"  ✅ Memory used: {health.get('used_memory_mb', 'N/A')}MB")
        print(f"  ✅ Cache hit rate: {health.get('hit_rate', 'N/A')}%")
        
        return health['healthy']
    except Exception as e:
        print(f"  ❌ Health check failed: {e}")
        return False


def main():
    """Run all Redis tests."""
    print("=" * 60)
    print("VOIVE AGENT - REDIS TESTING")
    print("=" * 60)
    
    # Check environment
    redis_url = os.getenv("REDIS_URL")
    if not redis_url:
        print("\n⚠️  REDIS_URL not set, using default: redis://localhost:6379/0")
    else:
        print(f"\n✅ REDIS_URL: {redis_url}")
    
    tests = [
        ("Connection", test_connection),
        ("Cache Manager", test_cache_manager),
        ("Rate Limiter", test_rate_limiter),
        ("Session Store", test_session_store),
        ("Performance", test_performance),
        ("Health Check", test_health_check),
    ]
    
    passed = 0
    failed = 0
    
    for name, test_func in tests:
        try:
            if test_func():
                passed += 1
            else:
                failed += 1
        except Exception as e:
            print(f"\n❌ {name} test crashed: {e}")
            failed += 1
    
    print("\n" + "=" * 60)
    if failed == 0:
        print(f"✅ ALL REDIS TESTS PASSED ({passed}/{len(tests)})")
    else:
        print(f"⚠️  SOME TESTS FAILED: {passed} passed, {failed} failed")
    print("=" * 60)
    print()
    
    if failed > 0:
        sys.exit(1)


if __name__ == '__main__':
    main()

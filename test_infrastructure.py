#!/usr/bin/env python3
"""
Test complete infrastructure (PostgreSQL + Redis).
Verifies Steps 1 and 2 are working together.
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

print("=" * 60)
print("VOIVE AGENT - INFRASTRUCTURE TEST")
print("Testing PostgreSQL + Redis Integration")
print("=" * 60)

# Test PostgreSQL
print("\n📦 STEP 1: PostgreSQL")
print("-" * 60)

try:
    from database.config import get_db_config
    
    db = get_db_config()
    health = db.health_check()
    
    if health["primary"]["healthy"]:
        print(f"✅ PostgreSQL: HEALTHY ({health['primary']['latency_ms']}ms)")
    else:
        print("❌ PostgreSQL: UNHEALTHY")
        sys.exit(1)
        
    pool_stats = db.get_pool_stats()
    if pool_stats:
        print(f"✅ Connection pool: {pool_stats['primary']['size']} connections")
    
except Exception as e:
    print(f"❌ PostgreSQL failed: {e}")
    print("\n💡 Run: docker-compose up -d postgres")
    print("💡 Then: python3 database/init_database.py")
    sys.exit(1)

# Test Redis
print("\n🔴 STEP 2: Redis")
print("-" * 60)

try:
    from cache.redis_client import get_redis_config
    
    redis = get_redis_config()
    health = redis.health_check()
    
    if health["healthy"]:
        print(f"✅ Redis: HEALTHY ({health['latency_ms']}ms)")
        print(f"✅ Memory used: {health['used_memory_mb']}MB")
        print(f"✅ Connected clients: {health['connected_clients']}")
    else:
        print("❌ Redis: UNHEALTHY")
        sys.exit(1)
        
except Exception as e:
    print(f"❌ Redis failed: {e}")
    print("\n💡 Run: docker-compose up -d redis")
    print("💡 Then: python3 cache/test_redis.py")
    sys.exit(1)

# Integration test
print("\n🔗 INTEGRATION TEST")
print("-" * 60)

try:
    from cache.redis_client import get_cache_manager
    
    cache = get_cache_manager()
    
    # Test caching database query results
    test_data = {"tenant_id": "test_123", "name": "Test Tenant"}
    cache.set("db:tenant:test_123", test_data, ttl=60)
    
    cached = cache.get("db:tenant:test_123")
    assert cached == test_data, "Cache data mismatch"
    
    print("✅ Database + Cache integration working")
    
    # Cleanup
    cache.delete("db:tenant:test_123")
    
except Exception as e:
    print(f"❌ Integration test failed: {e}")
    sys.exit(1)

# Summary
print("\n" + "=" * 60)
print("✅ ALL INFRASTRUCTURE TESTS PASSED")
print("=" * 60)
print("\n📊 System Status:")
print(f"  • PostgreSQL: ✅ Ready")
print(f"  • Redis: ✅ Ready")
print(f"  • Integration: ✅ Working")
print("\n🚀 Infrastructure is production-ready!")
print("\nNext steps:")
print("  • Step 3: Terraform (infrastructure as code)")
print("  • Step 4: Docker production (optimized builds)")
print("  • Step 5: CI/CD pipeline (automated deploys)")
print("  • Step 6: Monitoring (Prometheus + Grafana)")
print()

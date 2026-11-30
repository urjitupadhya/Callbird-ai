# 🔴 Redis Cache & Session Management

## Step 2: Redis Configuration - COMPLETE

### What Was Created

1. **redis_client.py** - Production Redis client with:
   - Connection pooling (20-50 connections)
   - Automatic retries
   - Health checks
   - Four specialized managers:
     - CacheManager (general caching)
     - RateLimiter (token bucket algorithm)
     - SessionStore (user sessions)
     - RedisConfig (connection management)

2. **test_redis.py** - Comprehensive testing:
   - Connection tests
   - Cache operations
   - Rate limiting
   - Session management
   - Performance benchmarks
   - Health monitoring

3. **docker-compose.yml** (updated):
   - Redis 7 with Alpine Linux
   - Persistence (RDB + AOF)
   - Memory limits (2GB)
   - LRU eviction policy

4. **.env** (updated):
   - Redis connection settings
   - Pool configuration
   - Retry settings

---

## Quick Start (Local Development)

### Install Dependencies

```bash
# Install Redis Python client
pip install -r requirements-redis.txt
```

### Start Redis

```bash
cd "/Users/urjitupadhyay/Desktop/Voive agent"

# Start both PostgreSQL and Redis
docker-compose up -d

# Wait 10 seconds
sleep 10

# Check if running
docker ps

# Test Redis
python3 cache/test_redis.py
```

### Expected Output

```
============================================================
VOIVE AGENT - REDIS TESTING
============================================================

✅ REDIS_URL: redis://localhost:6379/0

🔌 Testing Redis Connection...
  ✅ Ping successful: True
  ✅ Set/Get working: test_value

📦 Testing Cache Manager...
  ✅ Set/Get: John Doe
  ✅ Exists check: True
  ✅ Increment: 5
  ✅ Get many: 2 keys

⏱️  Testing Rate Limiter...
  → Testing 5 requests in 10s window
  ✅ Request 1: Allowed (remaining: 4)
  ✅ Request 2: Allowed (remaining: 3)
  ✅ Request 3: Allowed (remaining: 2)
  ✅ Request 4: Allowed (remaining: 1)
  ✅ Request 5: Allowed (remaining: 0)
  ⛔ Request 6: Rate limited (remaining: 0)
  ⛔ Request 7: Rate limited (remaining: 0)
  ✅ Rate limiting working (5/5 allowed)

🔐 Testing Session Store...
  ✅ Session created: sess_test_12345
  ✅ Session retrieved: user_id=user_123
  ✅ Session updated
  ✅ Session TTL extended to 120s
  ✅ Session deleted: True

⚡ Testing Performance...
  ✅ Write: 1000 ops in 0.15s (6667 ops/sec)
  ✅ Read: 1000 ops in 0.12s (8333 ops/sec)

🏥 Testing Health Check...
  ✅ Status: Healthy
  ✅ Latency: 1.23ms
  ✅ Connected clients: 2
  ✅ Memory used: 1.45MB
  ✅ Cache hit rate: 0.0%

============================================================
✅ ALL REDIS TESTS PASSED (6/6)
============================================================
```

---

## Redis Features

### 1. Cache Manager

General-purpose caching with namespacing:

```python
from cache.redis_client import get_cache_manager

cache = get_cache_manager(namespace="voive")

# Set with TTL
cache.set("user:123", {"name": "John", "email": "john@example.com"}, ttl=3600)

# Get
user = cache.get("user:123")  # Returns dict or None

# Check exists
if cache.exists("user:123"):
    print("User cached")

# Increment counter
cache.set("page_views", 0)
cache.increment("page_views", 5)  # Returns new value

# Batch operations
cache.set_many({
    "key1": "value1",
    "key2": "value2"
}, ttl=600)

values = cache.get_many(["key1", "key2"])  # Returns dict

# Delete by pattern
cache.delete_pattern("user:*")  # Delete all user keys

# Clear namespace
cache.clear_namespace()  # Delete all keys in namespace
```

### 2. Rate Limiter

Token bucket algorithm for API rate limiting:

```python
from cache.redis_client import get_rate_limiter

limiter = get_rate_limiter()

# Check if request allowed
tenant_id = "tenant_123"
allowed, remaining = limiter.check_rate_limit(
    key=f"api:{tenant_id}",
    max_requests=100,  # 100 requests
    window_seconds=60  # per minute
)

if allowed:
    # Process request
    print(f"Request allowed. {remaining} remaining")
else:
    # Return 429 Too Many Requests
    print("Rate limit exceeded")

# Get remaining requests
remaining = limiter.get_remaining("api:tenant_123", 100, 60)

# Reset limit
limiter.reset("api:tenant_123", 60)
```

### 3. Session Store

User session management with TTL:

```python
from cache.redis_client import get_session_store
import uuid

sessions = get_session_store()

# Create session
session_id = str(uuid.uuid4())
sessions.create_session(
    session_id,
    {
        "user_id": "user_123",
        "tenant_id": "tenant_456",
        "roles": ["admin"]
    },
    ttl=86400  # 24 hours
)

# Get session
session_data = sessions.get_session(session_id)
if session_data:
    user_id = session_data["user_id"]

# Update session
session_data["last_activity"] = time.time()
sessions.update_session(session_id, session_data)

# Extend TTL
sessions.extend_session(session_id, ttl=172800)  # 48 hours

# Delete session (logout)
sessions.delete_session(session_id)
```

### 4. Health Monitoring

```python
from cache.redis_client import get_redis_config

config = get_redis_config()

# Health check
health = config.health_check()
# {
#   "healthy": True,
#   "latency_ms": 1.23,
#   "connected_clients": 5,
#   "used_memory_mb": 45.2,
#   "hit_rate": 85.4
# }

# Pool stats
stats = config.get_pool_stats()
```

---

## FastAPI Integration

### Caching Decorator

```python
from fastapi import FastAPI, Depends
from cache.redis_client import get_cache_manager
import hashlib
import json

app = FastAPI()

def cache_response(ttl: int = 300):
    """Decorator to cache endpoint responses."""
    def decorator(func):
        async def wrapper(*args, **kwargs):
            cache = get_cache_manager()
            
            # Generate cache key from function name and args
            key_data = f"{func.__name__}:{args}:{kwargs}"
            cache_key = hashlib.md5(key_data.encode()).hexdigest()
            
            # Check cache
            cached = cache.get(cache_key)
            if cached is not None:
                return cached
            
            # Execute function
            result = await func(*args, **kwargs)
            
            # Cache result
            cache.set(cache_key, result, ttl=ttl)
            
            return result
        return wrapper
    return decorator

@app.get("/tenants/{tenant_id}")
@cache_response(ttl=60)  # Cache for 1 minute
async def get_tenant(tenant_id: str):
    # This will be cached
    return {"tenant_id": tenant_id, "name": "ACME Corp"}
```

### Rate Limiting Middleware

```python
from fastapi import Request, HTTPException
from cache.redis_client import get_rate_limiter

@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    limiter = get_rate_limiter()
    
    # Get tenant from API key
    tenant_id = request.headers.get("X-Tenant-ID", "anonymous")
    
    # Check rate limit (100 requests per minute)
    allowed, remaining = limiter.check_rate_limit(
        key=f"api:{tenant_id}",
        max_requests=100,
        window_seconds=60
    )
    
    if not allowed:
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
    
    # Add rate limit headers
    response = await call_next(request)
    response.headers["X-RateLimit-Limit"] = "100"
    response.headers["X-RateLimit-Remaining"] = str(remaining)
    
    return response
```

### Session Management

```python
from fastapi import Depends, Cookie, HTTPException
from cache.redis_client import get_session_store

async def get_current_session(session_id: str = Cookie(None)):
    """Dependency to get current session."""
    if not session_id:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    sessions = get_session_store()
    session_data = sessions.get_session(session_id)
    
    if not session_data:
        raise HTTPException(status_code=401, detail="Session expired")
    
    return session_data

@app.get("/profile")
async def get_profile(session = Depends(get_current_session)):
    user_id = session["user_id"]
    return {"user_id": user_id, "session": session}
```

---

## Production Configuration

### AWS ElastiCache

```bash
# Create ElastiCache Redis cluster
# - Engine: Redis 7.0
# - Node type: cache.r6g.large
# - Number of nodes: 3 (1 primary + 2 replicas)
# - Automatic failover: Enabled

# Update .env
REDIS_URL=redis://your-cluster.cache.amazonaws.com:6379/0
REDIS_PASSWORD=your_secure_password
```

### Redis Sentinel (High Availability)

```bash
# Update .env for Sentinel
REDIS_USE_SENTINEL=true
REDIS_SENTINEL_HOSTS=sentinel1:26379,sentinel2:26379,sentinel3:26379
REDIS_SENTINEL_MASTER=mymaster
REDIS_PASSWORD=your_password
```

### Redis Cluster (Sharding)

For very high scale (10,000+ concurrent users), use Redis Cluster:

```python
from redis.cluster import RedisCluster

# redis_client.py would need to use RedisCluster instead
cluster = RedisCluster(
    startup_nodes=[
        {"host": "node1", "port": "6379"},
        {"host": "node2", "port": "6379"},
        {"host": "node3", "port": "6379"},
    ],
    password="your_password"
)
```

---

## Performance Tuning

### Memory Optimization

```redis
# In docker-compose.yml or redis.conf
maxmemory 2gb
maxmemory-policy allkeys-lru  # Evict least recently used keys

# Alternative policies:
# allkeys-lfu     - Evict least frequently used
# volatile-lru    - Evict LRU from keys with expiration
# volatile-ttl    - Evict by shortest TTL
```

### Persistence

```redis
# RDB snapshots (faster startup, periodic)
save 900 1      # Save if 1 key changed in 15 minutes
save 300 10     # Save if 10 keys changed in 5 minutes
save 60 10000   # Save if 10000 keys changed in 1 minute

# AOF (append-only file, more durable)
appendonly yes
appendfsync everysec  # Sync every second (good balance)
```

### Connection Pooling

```bash
# In .env
REDIS_POOL_SIZE=20        # Initial connections
REDIS_MAX_CONNECTIONS=50  # Maximum connections
```

---

## Use Cases

### 1. API Response Caching

```python
# Cache expensive database queries
cache.set(f"query:{query_hash}", results, ttl=300)
```

### 2. Session Management

```python
# Store user sessions
sessions.create_session(session_id, user_data, ttl=86400)
```

### 3. Rate Limiting

```python
# Per-tenant API rate limits
limiter.check_rate_limit(f"api:{tenant_id}", 1000, 60)
```

### 4. Real-time Counters

```python
# Track active calls
cache.increment(f"active_calls:{tenant_id}")
cache.decrement(f"active_calls:{tenant_id}")
```

### 5. Pub/Sub (Coming Later)

```python
# Real-time notifications
client.publish("notifications", json.dumps(message))
```

### 6. Distributed Locks

```python
# Prevent concurrent operations
lock_key = f"lock:process_{id}"
if cache.redis.set(lock_key, "1", nx=True, ex=30):
    try:
        # Do work
        process_data()
    finally:
        cache.delete(lock_key)
```

---

## Monitoring

### Redis CLI

```bash
# Connect to Redis
docker exec -it voive-redis redis-cli -a redis_password_2024

# Monitor commands
MONITOR

# Get info
INFO stats
INFO memory
INFO replication

# Check keys
KEYS voive:*
TTL voive:user:123

# Get memory usage
MEMORY USAGE voive:user:123
```

### Metrics to Track

```python
health = config.health_check()

# Monitor these:
- health["latency_ms"]        # Should be < 5ms
- health["connected_clients"] # Watch for connection leaks
- health["used_memory_mb"]    # Alert at 80% of maxmemory
- health["hit_rate"]          # Aim for > 80%
```

---

## Troubleshooting

### "Connection refused"

```bash
# Check if Redis is running
docker ps | grep redis

# Check logs
docker logs voive-redis

# Test connection
redis-cli -h localhost -p 6379 -a redis_password_2024 ping
```

### "Out of memory"

```bash
# Check memory usage
redis-cli -a redis_password_2024 INFO memory

# Increase maxmemory in docker-compose.yml
maxmemory 4gb

# Or change eviction policy
maxmemory-policy allkeys-lfu
```

### Slow operations

```bash
# Find slow commands
redis-cli -a redis_password_2024 SLOWLOG GET 10

# Monitor latency
redis-cli -a redis_password_2024 --latency
```

---

## Next Steps

✅ **Step 1 Complete** - PostgreSQL configured  
✅ **Step 2 Complete** - Redis configured

**Coming Next:**
- Step 3: Terraform (AWS infrastructure as code)
- Step 4: Docker production (multi-stage, optimized)
- Step 5: CI/CD pipeline (GitHub Actions, automated tests)
- Step 6: Monitoring (Prometheus + Grafana dashboards)

---

## Security

### Password Protection

Always use strong passwords in production:

```bash
# Generate secure password
openssl rand -base64 32

# Update .env
REDIS_PASSWORD=your_generated_password_here
```

### Network Security

```yaml
# In production, bind to private network only
# docker-compose.yml
environment:
  - REDIS_BIND=10.0.1.10  # Private IP only
```

### SSL/TLS

For production, enable Redis over TLS:

```python
# redis_client.py
redis.Redis(
    host="...",
    port=6380,  # TLS port
    password="...",
    ssl=True,
    ssl_cert_reqs="required"
)
```

---

**Status:** ✅ Step 2 Complete - Redis Ready for Production

# 🗄️ PostgreSQL Database Setup

## Step 1: PostgreSQL Configuration - COMPLETE

### What Was Created

1. **schema.sql** - Production database schema with:
   - Multi-tenant tables (tenants, rate_limits, api_keys)
   - Call tracking (call_sessions)
   - Billing (usage_records) - partitioned by month
   - Audit trail (audit_events) - immutable, append-only
   - Knowledge base (knowledge_chunks) - with pgvector for semantic search
   - Views for analytics
   - Helper functions

2. **config.py** - Database configuration with:
   - Connection pooling (SQLAlchemy)
   - Read replica support
   - Automatic retries
   - Health checks
   - Connection monitoring

3. **init_database.py** - Initialization script:
   - Creates database
   - Installs extensions (uuid-ossp, pgcrypto, vector)
   - Runs schema
   - Creates demo tenant

4. **verify_setup.py** - Verification script:
   - Checks all tables exist
   - Verifies indexes
   - Tests queries
   - Measures performance

5. **docker-compose.yml** - Local development:
   - PostgreSQL 15 with pgvector
   - Production-tuned settings
   - Persistent storage

---

## Quick Start (Local Development)

### Option 1: Docker (Recommended)

```bash
# 1. Start PostgreSQL
docker-compose up -d postgres

# Wait for it to be healthy (10-15 seconds)
docker-compose ps

# 2. Initialize database
python3 database/init_database.py

# 3. Verify setup
python3 database/verify_setup.py
```

### Option 2: Existing PostgreSQL

If you already have PostgreSQL installed:

```bash
# 1. Update .env with your credentials
# DATABASE_URL=postgresql://your_user:your_pass@localhost:5432/voive_agent

# 2. Initialize
python3 database/init_database.py

# 3. Verify
python3 database/verify_setup.py
```

---

## Production Setup

### AWS RDS PostgreSQL

```bash
# 1. Create RDS instance:
#    - Engine: PostgreSQL 15
#    - Instance: db.r6g.large (or larger)
#    - Storage: 500GB GP3, auto-scaling enabled
#    - Multi-AZ: Yes
#    - Backup: 30 days

# 2. Install pgvector extension:
#    Connect via psql and run:
#    CREATE EXTENSION vector;

# 3. Update .env:
DATABASE_URL=postgresql://admin:password@your-rds.amazonaws.com:5432/voive_agent

# 4. Initialize:
python3 database/init_database.py

# 5. Verify:
python3 database/verify_setup.py
```

### Supabase (PostgreSQL + pgvector included)

```bash
# 1. Create project at https://supabase.com

# 2. Get connection string from Settings > Database

# 3. Update .env:
DATABASE_URL=postgresql://postgres:[password]@db.[project].supabase.co:5432/postgres

# 4. Initialize:
python3 database/init_database.py
```

---

## Database Schema

### Tables

1. **tenants** - Multi-tenant organizations
   - Subscription plans (free/starter/professional/enterprise)
   - Usage tracking
   - Billing integration (Stripe)

2. **call_sessions** - Voice call records
   - Caller info, metrics, transcript
   - Recording URLs
   - Cost tracking

3. **usage_records** - Billable usage (partitioned by month)
   - Service usage (STT, TTS, LLM)
   - Cost per service
   - Linked to calls

4. **audit_events** - Immutable audit trail
   - All actions logged
   - Merkle hash chain
   - Cannot be modified/deleted

5. **knowledge_chunks** - RAG knowledge base
   - Text chunks with embeddings
   - Vector similarity search (pgvector)
   - Per-tenant isolation

6. **api_keys** - API key management
   - Scoped permissions
   - Usage tracking
   - Expiration

7. **rate_limits** - Per-tenant rate limiting
   - Calls per minute/hour/day
   - Auto-reset counters

### Indexes

All tables have proper indexes for:
- Fast lookups (tenant_id, timestamps)
- Foreign key relationships
- Unique constraints
- Vector similarity (IVFFlat)

### Partitioning

`usage_records` is partitioned by month for:
- Fast queries on recent data
- Easy archival of old data
- Better performance at scale

---

## Environment Variables

```bash
# Required
DATABASE_URL=postgresql://user:pass@host:port/dbname

# Optional - Read replica for scaling
DATABASE_READ_REPLICA_URL=postgresql://user:pass@replica:port/dbname

# Connection pool (defaults shown)
DB_POOL_SIZE=20
DB_MAX_OVERFLOW=10
DB_POOL_TIMEOUT=30
DB_POOL_RECYCLE=3600

# Query timeouts
DB_STATEMENT_TIMEOUT=30000  # 30 seconds
DB_CONNECT_TIMEOUT=10       # 10 seconds

# Retry settings
DB_MAX_RETRIES=3
DB_RETRY_DELAY=1.0

# Debug
DB_ECHO=false  # Set to "true" to log SQL
```

---

## Usage in Code

```python
from database.config import get_db_config

# Get database config
db_config = get_db_config()

# Execute with automatic retries
def create_tenant(session, name, plan):
    tenant = Tenant(name=name, plan=plan, ...)
    session.add(tenant)
    return tenant

result = db_config.execute_with_retry(create_tenant, "ACME Corp", "professional")

# Or use context manager
with db_config.get_session() as session:
    tenants = session.query(Tenant).filter_by(is_active=True).all()

# Read-only queries (use replica if configured)
with db_config.get_session(read_only=True) as session:
    stats = session.query(CallSession).count()
```

### FastAPI Integration

```python
from database.config import get_session
from fastapi import Depends

@app.get("/tenants")
def list_tenants(db: Session = Depends(get_session)):
    return db.query(Tenant).filter_by(is_active=True).all()
```

---

## Health Checks

```python
from database.config import get_db_config

db = get_db_config()

# Check database health
status = db.health_check()
# Returns: {
#   "primary": {"healthy": True, "latency_ms": 12.5},
#   "replica": {"healthy": True, "latency_ms": 10.2}
# }

# Check connection pool
pool_stats = db.get_pool_status()
# Returns: {
#   "primary": {
#     "size": 20, "checked_in": 18, "checked_out": 2,
#     "overflow": 0, "total": 20
#   }
# }
```

---

## Maintenance

### Monthly Partition Creation

```sql
-- Run at the end of each month
CREATE TABLE usage_records_2025_04 PARTITION OF usage_records
    FOR VALUES FROM ('2025-04-01') TO ('2025-05-01');
```

### Reset Monthly Usage

```sql
-- Run on the 1st of each month
SELECT reset_monthly_usage();
```

### Backup

```bash
# Full backup
pg_dump -h localhost -U voive -F c -b -v -f backup.dump voive_agent

# Restore
pg_restore -h localhost -U voive -d voive_agent -v backup.dump
```

---

## Troubleshooting

### "could not connect to server"

```bash
# Check if PostgreSQL is running
docker-compose ps
# or
pg_isready -h localhost -p 5432

# Check logs
docker-compose logs postgres
```

### "extension 'vector' not found"

```bash
# Connect to database
psql -h localhost -U voive -d voive_agent

# Install pgvector
CREATE EXTENSION vector;
```

### "too many connections"

```bash
# Check current connections
SELECT count(*) FROM pg_stat_activity;

# Increase max_connections (requires restart)
ALTER SYSTEM SET max_connections = 200;
```

### Slow queries

```bash
# Enable query logging
ALTER SYSTEM SET log_min_duration_statement = 1000;  # Log queries > 1s

# Check slow queries
SELECT query, mean_exec_time, calls
FROM pg_stat_statements
ORDER BY mean_exec_time DESC
LIMIT 10;
```

---

## Next Steps

✅ **Step 1 Complete** - PostgreSQL configured

**Coming Next:**
- Step 2: Redis setup (caching, sessions, rate limiting)
- Step 3: Terraform (infrastructure as code)
- Step 4: Docker production (multi-stage builds)
- Step 5: CI/CD pipeline (GitHub Actions)
- Step 6: Monitoring (Prometheus + Grafana)

---

## Schema Migrations

For production, use Alembic for schema migrations:

```bash
# Install
pip install alembic

# Initialize
alembic init alembic

# Create migration
alembic revision --autogenerate -m "Add new column"

# Apply migration
alembic upgrade head
```

---

## Performance Tips

1. **Use connection pooling** - Already configured in config.py
2. **Use read replicas** - Set DATABASE_READ_REPLICA_URL for read-heavy queries
3. **Partition large tables** - usage_records is already partitioned
4. **Index frequently queried columns** - Already done in schema.sql
5. **Use EXPLAIN ANALYZE** - Check query plans for slow queries
6. **Monitor pool usage** - Use get_pool_status() regularly

---

**Status:** ✅ Step 1 Complete - Database Ready for Production

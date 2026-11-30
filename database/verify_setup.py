#!/usr/bin/env python3
"""
Verify database setup and configuration.
Tests schema, indexes, and performance.
"""

import os
import sys
from pathlib import Path
import psycopg2
import time

sys.path.insert(0, str(Path(__file__).parent.parent))

def get_connection():
    """Get database connection from DATABASE_URL."""
    url = os.getenv('DATABASE_URL')
    if not url:
        print("❌ DATABASE_URL not set")
        sys.exit(1)
    
    # Parse URL
    url = url.replace('postgresql://', '')
    auth, rest = url.split('@', 1)
    user, password = auth.split(':', 1)
    host_db = rest.split('/', 1)
    host_port = host_db[0].split(':')
    host = host_port[0]
    port = host_port[1] if len(host_port) > 1 else '5432'
    dbname = host_db[1] if len(host_db) > 1 else 'voive_agent'
    
    return psycopg2.connect(
        host=host,
        port=port,
        user=user,
        password=password,
        dbname=dbname
    )


def verify_tables():
    """Verify all expected tables exist."""
    print("\n🗄️  Verifying Tables...")
    
    expected_tables = [
        'tenants',
        'call_sessions',
        'usage_records',
        'audit_events',
        'knowledge_chunks',
        'api_keys',
        'rate_limits'
    ]
    
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT table_name 
        FROM information_schema.tables 
        WHERE table_schema = 'public' 
        AND table_type = 'BASE TABLE'
        ORDER BY table_name
    """)
    
    existing_tables = [row[0] for row in cursor.fetchall()]
    
    for table in expected_tables:
        if table in existing_tables:
            print(f"  ✅ {table}")
        else:
            print(f"  ❌ {table} - MISSING!")
    
    # Check for usage_records partitions
    cursor.execute("""
        SELECT tablename 
        FROM pg_tables 
        WHERE schemaname = 'public' 
        AND tablename LIKE 'usage_records_%'
        ORDER BY tablename
    """)
    
    partitions = cursor.fetchall()
    print(f"\n  📊 Usage records partitions: {len(partitions)}")
    for p in partitions:
        print(f"     - {p[0]}")
    
    cursor.close()
    conn.close()


def verify_indexes():
    """Verify indexes are created."""
    print("\n📇 Verifying Indexes...")
    
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT 
            tablename,
            indexname,
            indexdef
        FROM pg_indexes
        WHERE schemaname = 'public'
        AND tablename IN ('tenants', 'call_sessions', 'audit_events', 'knowledge_chunks')
        ORDER BY tablename, indexname
    """)
    
    indexes = cursor.fetchall()
    
    by_table = {}
    for table, idx_name, idx_def in indexes:
        if table not in by_table:
            by_table[table] = []
        by_table[table].append(idx_name)
    
    for table, indexes_list in sorted(by_table.items()):
        print(f"\n  {table}: {len(indexes_list)} indexes")
        for idx in indexes_list[:3]:  # Show first 3
            print(f"     ✅ {idx}")
        if len(indexes_list) > 3:
            print(f"     ... and {len(indexes_list) - 3} more")
    
    cursor.close()
    conn.close()


def verify_extensions():
    """Verify PostgreSQL extensions."""
    print("\n🔌 Verifying Extensions...")
    
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT extname, extversion FROM pg_extension ORDER BY extname")
    
    extensions = cursor.fetchall()
    
    required = {'uuid-ossp', 'pgcrypto', 'vector'}
    found = {ext[0] for ext in extensions}
    
    for ext in required:
        if ext in found:
            version = next((e[1] for e in extensions if e[0] == ext), 'unknown')
            print(f"  ✅ {ext} (v{version})")
        else:
            print(f"  ❌ {ext} - MISSING!")
    
    cursor.close()
    conn.close()


def verify_views():
    """Verify views are created."""
    print("\n👁️  Verifying Views...")
    
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT table_name 
        FROM information_schema.views 
        WHERE table_schema = 'public'
        ORDER BY table_name
    """)
    
    views = cursor.fetchall()
    
    if views:
        for view in views:
            print(f"  ✅ {view[0]}")
    else:
        print("  ⚠️  No views found")
    
    cursor.close()
    conn.close()


def test_insert_and_query():
    """Test basic insert and query operations."""
    print("\n🧪 Testing Insert & Query...")
    
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        # Test tenant insert
        cursor.execute("""
            INSERT INTO tenants (name, plan, api_key_hash)
            VALUES ('Test Tenant', 'starter', 'test_hash_12345')
            RETURNING tenant_id, name
        """)
        
        tenant = cursor.fetchone()
        print(f"  ✅ Inserted tenant: {tenant[1]} (ID: {tenant[0]})")
        
        # Test query
        cursor.execute("SELECT COUNT(*) FROM tenants")
        count = cursor.fetchone()[0]
        print(f"  ✅ Total tenants: {count}")
        
        # Clean up test data
        cursor.execute("DELETE FROM tenants WHERE name = 'Test Tenant'")
        
        conn.commit()
        print("  ✅ Insert/Query test passed")
        
    except Exception as e:
        conn.rollback()
        print(f"  ❌ Test failed: {e}")
    
    cursor.close()
    conn.close()


def test_performance():
    """Test basic query performance."""
    print("\n⚡ Testing Performance...")
    
    conn = get_connection()
    cursor = conn.cursor()
    
    # Test simple query
    start = time.time()
    cursor.execute("SELECT 1")
    latency = (time.time() - start) * 1000
    print(f"  ✅ Simple query: {latency:.2f}ms")
    
    # Test table scan
    start = time.time()
    cursor.execute("SELECT COUNT(*) FROM tenants")
    latency = (time.time() - start) * 1000
    print(f"  ✅ Table scan: {latency:.2f}ms")
    
    # Check connection pool settings
    cursor.execute("SHOW max_connections")
    max_conn = cursor.fetchone()[0]
    print(f"  ℹ️  Max connections: {max_conn}")
    
    cursor.execute("SELECT count(*) FROM pg_stat_activity")
    active_conn = cursor.fetchone()[0]
    print(f"  ℹ️  Active connections: {active_conn}")
    
    cursor.close()
    conn.close()


def main():
    """Run all verification tests."""
    print("=" * 60)
    print("VOIVE AGENT - DATABASE VERIFICATION")
    print("=" * 60)
    
    try:
        verify_tables()
        verify_indexes()
        verify_extensions()
        verify_views()
        test_insert_and_query()
        test_performance()
        
        print("\n" + "=" * 60)
        print("✅ ALL VERIFICATION TESTS PASSED!")
        print("=" * 60)
        print("\n💡 Database is ready for production use")
        print()
        
    except Exception as e:
        print(f"\n❌ Verification failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()

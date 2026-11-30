#!/usr/bin/env python3
"""Database Initialization & Bootstrap Script for Voive Agent.

Creates all database tables, verifies database and Redis connectivity,
and ensures baseline tenant seeding.

Usage:
    python scripts/init_db.py
"""

import sys
import os

# Add root directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.database import get_db_manager, init_db, check_db_health
from core.redis_client import get_redis_wrapper
from core.tenant import get_tenant_manager


def main():
    print("=" * 60)
    print("Callbird Voice AI OS — Database & Infrastructure Bootstrap")
    print("=" * 60)

    # 1. Database Health & Initialization
    db_mgr = get_db_manager()
    db_healthy, db_status = check_db_health()
    print(f"[*] Database Status: {'HEALTHY' if db_healthy else 'UNHEALTHY'} ({db_status})")
    print(f"[*] Database URL: {db_mgr.db_url}")

    if db_mgr.is_available:
        success = init_db()
        print(f"[*] Table Schema Creation: {'SUCCESS' if success else 'FAILED'}")
    else:
        print("[*] SQLAlchemy not detected or DB disabled. Using in-memory / JSON persistence.")

    # 2. Redis Health
    redis_mgr = get_redis_wrapper()
    redis_healthy, redis_status = redis_mgr.health_check()
    print(f"[*] Redis Status: {'HEALTHY' if redis_healthy else 'DEGRADED'} ({redis_status})")
    print(f"[*] Redis URL: {redis_mgr.redis_url}")

    # 3. Seed Tenants
    tm = get_tenant_manager()
    tenants = tm.list_tenants()
    print(f"[*] Active Tenants: {len(tenants)} loaded")
    for t in tenants:
        print(f"    - Tenant ID: {t.tenant_id} | Plan: {t.plan} | Active: {t.is_active}")

    print("=" * 60)
    print("Infrastructure bootstrap complete.")
    print("=" * 60)


if __name__ == "__main__":
    main()


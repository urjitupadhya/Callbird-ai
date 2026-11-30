#!/usr/bin/env python3
"""
Database initialization script.
Creates schema, runs migrations, and verifies setup.
"""

import os
import sys
import logging
from pathlib import Path
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def parse_database_url(url: str) -> dict:
    """Parse DATABASE_URL into connection parameters."""
    # Format: postgresql://user:password@host:port/dbname
    if not url.startswith('postgresql://'):
        raise ValueError("DATABASE_URL must start with postgresql://")
    
    url = url.replace('postgresql://', '')
    
    # Split auth and host
    if '@' in url:
        auth, rest = url.split('@', 1)
        user, password = auth.split(':', 1)
    else:
        raise ValueError("DATABASE_URL must include user:password")
    
    # Split host and database
    if '/' in rest:
        host_port, dbname = rest.split('/', 1)
    else:
        raise ValueError("DATABASE_URL must include database name")
    
    # Split host and port
    if ':' in host_port:
        host, port = host_port.split(':', 1)
    else:
        host = host_port
        port = '5432'
    
    return {
        'host': host,
        'port': int(port),
        'user': user,
        'password': password,
        'dbname': dbname
    }


def create_database_if_not_exists(params: dict):
    """Create database if it doesn't exist."""
    # Connect to postgres database to create new database
    conn_params = params.copy()
    target_db = conn_params.pop('dbname')
    conn_params['dbname'] = 'postgres'
    
    logger.info(f"Connecting to PostgreSQL server at {conn_params['host']}...")
    
    try:
        conn = psycopg2.connect(**conn_params)
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cursor = conn.cursor()
        
        # Check if database exists
        cursor.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s",
            (target_db,)
        )
        
        if cursor.fetchone():
            logger.info(f"✅ Database '{target_db}' already exists")
        else:
            logger.info(f"Creating database '{target_db}'...")
            cursor.execute(f'CREATE DATABASE "{target_db}"')
            logger.info(f"✅ Database '{target_db}' created successfully")
        
        cursor.close()
        conn.close()
        
        return True
        
    except psycopg2.Error as e:
        logger.error(f"❌ Failed to create database: {e}")
        return False


def run_schema(params: dict, schema_file: Path):
    """Run schema.sql to create tables."""
    logger.info("Running database schema...")
    
    try:
        conn = psycopg2.connect(**params)
        cursor = conn.cursor()
        
        # Read schema file
        with open(schema_file, 'r') as f:
            schema_sql = f.read()
        
        # Execute schema
        cursor.execute(schema_sql)
        conn.commit()
        
        logger.info("✅ Database schema created successfully")
        
        # Verify tables
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public' 
            ORDER BY table_name
        """)
        
        tables = cursor.fetchall()
        logger.info(f"✅ Created {len(tables)} tables:")
        for table in tables:
            logger.info(f"   - {table[0]}")
        
        cursor.close()
        conn.close()
        
        return True
        
    except psycopg2.Error as e:
        logger.error(f"❌ Failed to run schema: {e}")
        return False


def apply_migrations(params: dict, migrations_dir: Path):
    """Apply all migration files in order."""
    logger.info("Applying database migrations...")
    
    # List of migrations to apply in order
    migrations = [
        '002_create_knowledge_chunks.sql',
    ]
    
    try:
        conn = psycopg2.connect(**params)
        cursor = conn.cursor()
        
        for migration_file in migrations:
            migration_path = migrations_dir / migration_file
            
            if not migration_path.exists():
                logger.warning(f"⚠️  Migration file not found: {migration_file}")
                continue
            
            logger.info(f"Running migration: {migration_file}")
            
            with open(migration_path, 'r') as f:
                migration_sql = f.read()
            
            # Execute migration
            cursor.execute(migration_sql)
            conn.commit()
            
            logger.info(f"✅ Applied migration: {migration_file}")
        
        cursor.close()
        conn.close()
        
        return True
        
    except psycopg2.Error as e:
        logger.error(f"❌ Failed to apply migrations: {e}")
        return False


def verify_extensions(params: dict):
    """Verify required PostgreSQL extensions are installed."""
    logger.info("Verifying PostgreSQL extensions...")
    
    try:
        conn = psycopg2.connect(**params)
        cursor = conn.cursor()
        
        required_extensions = ['uuid-ossp', 'pgcrypto', 'vector']
        
        for ext in required_extensions:
            cursor.execute(
                "SELECT 1 FROM pg_extension WHERE extname = %s",
                (ext,)
            )
            
            if cursor.fetchone():
                logger.info(f"   ✅ Extension '{ext}' installed")
            else:
                logger.warning(f"   ⚠️  Extension '{ext}' not found, attempting to install...")
                try:
                    cursor.execute(f'CREATE EXTENSION IF NOT EXISTS "{ext}"')
                    conn.commit()
                    logger.info(f"   ✅ Extension '{ext}' installed successfully")
                except psycopg2.Error as e:
                    logger.error(f"   ❌ Failed to install extension '{ext}': {e}")
                    if ext == 'vector':
                        logger.warning("   💡 Install pgvector: https://github.com/pgvector/pgvector#installation")
        
        cursor.close()
        conn.close()
        
        return True
        
    except psycopg2.Error as e:
        logger.error(f"❌ Failed to verify extensions: {e}")
        return False


def test_connection(params: dict):
    """Test database connection and basic operations."""
    logger.info("Testing database connection...")
    
    try:
        conn = psycopg2.connect(**params)
        cursor = conn.cursor()
        
        # Test query
        cursor.execute("SELECT version()")
        version = cursor.fetchone()[0]
        logger.info(f"✅ Connected to: {version.split(',')[0]}")
        
        # Test table access
        cursor.execute("SELECT COUNT(*) FROM tenants")
        tenant_count = cursor.fetchone()[0]
        logger.info(f"✅ Tenants table accessible ({tenant_count} records)")
        
        cursor.close()
        conn.close()
        
        return True
        
    except psycopg2.Error as e:
        logger.error(f"❌ Connection test failed: {e}")
        return False


def main():
    """Main initialization function."""
    print("=" * 60)
    print("VOIVE AGENT - DATABASE INITIALIZATION")
    print("=" * 60)
    print()
    
    # Get database URL from environment
    database_url = os.getenv('DATABASE_URL')
    
    if not database_url:
        logger.error("❌ DATABASE_URL environment variable not set")
        logger.info("💡 Example: export DATABASE_URL='postgresql://user:pass@localhost:5432/voive_agent'")
        sys.exit(1)
    
    logger.info(f"Database URL: {database_url.split('@')[1] if '@' in database_url else 'invalid'}")
    
    try:
        # Parse connection parameters
        params = parse_database_url(database_url)
        
        # Step 1: Create database
        logger.info("\n📦 Step 1: Create database")
        if not create_database_if_not_exists(params):
            sys.exit(1)
        
        # Step 2: Verify extensions
        logger.info("\n🔌 Step 2: Verify extensions")
        if not verify_extensions(params):
            logger.warning("⚠️  Some extensions may not be installed")
        
        # Step 3: Run schema
        logger.info("\n🏗️  Step 3: Create schema")
        schema_file = Path(__file__).parent / 'schema.sql'
        if not schema_file.exists():
            logger.error(f"❌ Schema file not found: {schema_file}")
            sys.exit(1)
        
        if not run_schema(params, schema_file):
            sys.exit(1)
        
        # Step 4: Apply migrations
        logger.info("\n📋 Step 4: Apply migrations")
        migrations_dir = Path(__file__).parent / 'migrations'
        if migrations_dir.exists():
            if not apply_migrations(params, migrations_dir):
                logger.warning("⚠️  Some migrations may not have been applied")
        else:
            logger.info("   No migrations directory found, skipping")
        
        # Step 5: Test connection
        logger.info("\n🧪 Step 5: Test connection")
        if not test_connection(params):
            sys.exit(1)
        
        print()
        print("=" * 60)
        print("✅ DATABASE INITIALIZATION COMPLETE!")
        print("=" * 60)
        print()
        print("Next steps:")
        print("  1. Verify: python database/verify_setup.py")
        print("  2. Start app: uvicorn api.app:app --reload")
        print()
        
    except Exception as e:
        logger.error(f"❌ Initialization failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()

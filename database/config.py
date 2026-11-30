"""
Production Database Configuration
Handles PostgreSQL connection with pooling, retries, and monitoring.
"""

import os
import logging
from typing import Optional, Dict, Any
from contextlib import contextmanager
from sqlalchemy import create_engine, event, pool
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.engine import Engine
from sqlalchemy.pool import QueuePool
import time

logger = logging.getLogger(__name__)


class DatabaseConfig:
    """Production database configuration with connection pooling."""
    
    def __init__(self):
        # Database URL from environment
        self.database_url = os.getenv(
            "DATABASE_URL",
            "postgresql://voive:password@localhost:5432/voive_agent"
        )
        
        # Connection pool settings
        self.pool_size = int(os.getenv("DB_POOL_SIZE", "20"))
        self.max_overflow = int(os.getenv("DB_MAX_OVERFLOW", "10"))
        self.pool_timeout = int(os.getenv("DB_POOL_TIMEOUT", "30"))
        self.pool_recycle = int(os.getenv("DB_POOL_RECYCLE", "3600"))  # 1 hour
        
        # Query settings
        self.statement_timeout = int(os.getenv("DB_STATEMENT_TIMEOUT", "30000"))  # 30 seconds
        self.connect_timeout = int(os.getenv("DB_CONNECT_TIMEOUT", "10"))
        
        # Retry settings
        self.max_retries = int(os.getenv("DB_MAX_RETRIES", "3"))
        self.retry_delay = float(os.getenv("DB_RETRY_DELAY", "1.0"))
        
        # Read replica (optional)
        self.read_replica_url = os.getenv("DATABASE_READ_REPLICA_URL")
        
        self.engine: Optional[Engine] = None
        self.read_engine: Optional[Engine] = None
        self.SessionLocal: Optional[sessionmaker] = None
        self.ReadSessionLocal: Optional[sessionmaker] = None
    
    def create_engine_with_pool(self, url: str, is_read_replica: bool = False) -> Engine:
        """Create SQLAlchemy engine with production settings."""
        
        # Add connection parameters
        connect_args = {
            "connect_timeout": self.connect_timeout,
            "options": f"-c statement_timeout={self.statement_timeout}"
        }
        
        # Create engine with connection pooling
        engine = create_engine(
            url,
            poolclass=QueuePool,
            pool_size=self.pool_size,
            max_overflow=self.max_overflow,
            pool_timeout=self.pool_timeout,
            pool_recycle=self.pool_recycle,
            pool_pre_ping=True,  # Verify connections before using
            connect_args=connect_args,
            echo=os.getenv("DB_ECHO", "false").lower() == "true",  # Log SQL queries
            future=True,  # SQLAlchemy 2.0 style
        )
        
        # Add event listeners for monitoring
        self._add_event_listeners(engine, is_read_replica)
        
        return engine
    
    def _add_event_listeners(self, engine: Engine, is_read_replica: bool = False):
        """Add event listeners for connection pool monitoring."""
        
        replica_tag = "read-replica" if is_read_replica else "primary"
        
        @event.listens_for(engine, "connect")
        def receive_connect(dbapi_conn, connection_record):
            logger.debug(f"[{replica_tag}] New database connection established")
        
        @event.listens_for(engine, "checkout")
        def receive_checkout(dbapi_conn, connection_record, connection_proxy):
            # Track connection checkout time
            connection_record.info['checkout_time'] = time.time()
        
        @event.listens_for(engine, "checkin")
        def receive_checkin(dbapi_conn, connection_record):
            # Track connection usage duration
            if 'checkout_time' in connection_record.info:
                duration = time.time() - connection_record.info['checkout_time']
                if duration > 5.0:  # Log slow connections
                    logger.warning(
                        f"[{replica_tag}] Connection held for {duration:.2f}s "
                        f"(consider shorter transactions)"
                    )
    
    def initialize(self):
        """Initialize database engines and session factories."""
        
        logger.info("Initializing database connections...")
        
        # Primary database (read/write)
        self.engine = self.create_engine_with_pool(self.database_url)
        self.SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine,
            expire_on_commit=False
        )
        
        # Read replica (if configured)
        if self.read_replica_url:
            logger.info("Configuring read replica...")
            self.read_engine = self.create_engine_with_pool(
                self.read_replica_url,
                is_read_replica=True
            )
            self.ReadSessionLocal = sessionmaker(
                autocommit=False,
                autoflush=False,
                bind=self.read_engine,
                expire_on_commit=False
            )
        else:
            # Use primary for reads if no replica
            self.ReadSessionLocal = self.SessionLocal
        
        logger.info("Database connections initialized successfully")
    
    @contextmanager
    def get_session(self, read_only: bool = False):
        """
        Get database session with automatic cleanup.
        
        Args:
            read_only: If True, use read replica (if available)
        
        Yields:
            Session: SQLAlchemy session
        """
        session_factory = self.ReadSessionLocal if read_only else self.SessionLocal
        session = session_factory()
        
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"Database session error: {e}")
            raise
        finally:
            session.close()
    
    def execute_with_retry(
        self,
        operation,
        *args,
        read_only: bool = False,
        **kwargs
    ):
        """
        Execute database operation with automatic retries.
        
        Args:
            operation: Function to execute
            read_only: If True, use read replica
            *args, **kwargs: Arguments for operation
        
        Returns:
            Result of operation
        """
        last_exception = None
        
        for attempt in range(self.max_retries):
            try:
                with self.get_session(read_only=read_only) as session:
                    return operation(session, *args, **kwargs)
            except Exception as e:
                last_exception = e
                logger.warning(
                    f"Database operation failed (attempt {attempt + 1}/{self.max_retries}): {e}"
                )
                
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay * (attempt + 1))  # Exponential backoff
        
        logger.error(f"Database operation failed after {self.max_retries} attempts")
        raise last_exception
    
    def health_check(self) -> Dict[str, Any]:
        """
        Check database health.
        
        Returns:
            Dict with health status
        """
        status = {
            "primary": {"healthy": False, "latency_ms": None},
            "replica": {"healthy": False, "latency_ms": None}
        }
        
        # Check primary
        try:
            start = time.time()
            with self.get_session() as session:
                session.execute("SELECT 1")
            latency = (time.time() - start) * 1000
            status["primary"] = {"healthy": True, "latency_ms": round(latency, 2)}
        except Exception as e:
            logger.error(f"Primary database health check failed: {e}")
        
        # Check replica
        if self.read_replica_url:
            try:
                start = time.time()
                with self.get_session(read_only=True) as session:
                    session.execute("SELECT 1")
                latency = (time.time() - start) * 1000
                status["replica"] = {"healthy": True, "latency_ms": round(latency, 2)}
            except Exception as e:
                logger.error(f"Read replica health check failed: {e}")
        else:
            status["replica"] = {"healthy": True, "latency_ms": None, "note": "Using primary"}
        
        return status
    
    def get_pool_status(self) -> Dict[str, Any]:
        """
        Get connection pool statistics.
        
        Returns:
            Dict with pool stats
        """
        stats = {}
        
        if self.engine:
            pool = self.engine.pool
            stats["primary"] = {
                "size": pool.size(),
                "checked_in": pool.checkedin(),
                "checked_out": pool.checkedout(),
                "overflow": pool.overflow(),
                "total": pool.size() + pool.overflow()
            }
        
        if self.read_engine:
            pool = self.read_engine.pool
            stats["replica"] = {
                "size": pool.size(),
                "checked_in": pool.checkedin(),
                "checked_out": pool.checkedout(),
                "overflow": pool.overflow(),
                "total": pool.size() + pool.overflow()
            }
        
        return stats
    
    def close(self):
        """Close all database connections."""
        if self.engine:
            self.engine.dispose()
            logger.info("Primary database connections closed")
        
        if self.read_engine:
            self.read_engine.dispose()
            logger.info("Read replica connections closed")


# Global database configuration instance
_db_config: Optional[DatabaseConfig] = None


def get_db_config() -> DatabaseConfig:
    """Get global database configuration instance."""
    global _db_config
    
    if _db_config is None:
        _db_config = DatabaseConfig()
        _db_config.initialize()
    
    return _db_config


def get_session(read_only: bool = False):
    """
    Dependency for FastAPI to get database session.
    
    Usage:
        @app.get("/users")
        def get_users(db: Session = Depends(get_session)):
            return db.query(User).all()
    """
    db_config = get_db_config()
    with db_config.get_session(read_only=read_only) as session:
        yield session

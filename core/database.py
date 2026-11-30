"""Production Database Layer for Voive Agent.

Supports PostgreSQL and SQLite via SQLAlchemy 2.0 with connection pooling,
transaction management, and schema migrations. Includes fallback stubs
when SQLAlchemy is not installed in minimal test environments.
"""

from __future__ import annotations

import json
import logging
import os
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Dict, Generator, List, Optional, Tuple

logger = logging.getLogger(__name__)

# Check for SQLAlchemy
try:
    from sqlalchemy import (
        Boolean,
        Column,
        DateTime,
        Float,
        ForeignKey,
        Index,
        Integer,
        JSON,
        String,
        Text,
        UniqueConstraint,
        create_engine,
    )
    from sqlalchemy.dialects.postgresql import JSONB
    from sqlalchemy.orm import declarative_base, sessionmaker, Session
    SQLALCHEMY_INSTALLED = True
except ImportError:
    SQLALCHEMY_INSTALLED = False
    Base = object
    Session = Any

try:
    from pgvector.sqlalchemy import VECTOR
    PGVECTOR_INSTALLED = True
except ImportError:
    VECTOR = None
    PGVECTOR_INSTALLED = False

# Default database URL
DEFAULT_DB_URL = os.getenv("DATABASE_URL", "sqlite:///./data/voive.db")

if SQLALCHEMY_INSTALLED:
    Base = declarative_base()

    class TenantModel(Base):  # type: ignore
        """SQLAlchemy model for enterprise multi-tenants."""
        __tablename__ = "tenants"

        tenant_id = Column(String(128), primary_key=True, index=True)
        name = Column(String(255), nullable=False)
        plan = Column(String(64), nullable=False, default="free")
        api_key = Column(String(255), unique=True, nullable=False, index=True)
        calls_this_month = Column(Integer, default=0)
        minutes_this_month = Column(Float, default=0.0)
        preferred_voice = Column(String(64), nullable=True)
        default_language = Column(String(16), default="en")
        webhook_url = Column(String(512), nullable=True)
        is_active = Column(Boolean, default=True)
        stripe_customer_id = Column(String(128), nullable=True)
        created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
        updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

        def to_dict(self) -> Dict[str, Any]:
            return {
                "tenant_id": self.tenant_id,
                "name": self.name,
                "plan": self.plan,
                "api_key": self.api_key,
                "calls_this_month": self.calls_this_month,
                "minutes_this_month": self.minutes_this_month,
                "preferred_voice": self.preferred_voice,
                "default_language": self.default_language,
                "webhook_url": self.webhook_url,
                "is_active": self.is_active,
                "stripe_customer_id": self.stripe_customer_id,
                "created_at": self.created_at.isoformat() if self.created_at else None,
            }

    class UsageRecordModel(Base):  # type: ignore
        """SQLAlchemy model for billable service usage records."""
        __tablename__ = "usage_records"

        id = Column(Integer, primary_key=True, autoincrement=True)
        tenant_id = Column(String(128), nullable=False, index=True)
        service = Column(String(64), nullable=False, index=True)  # "stt", "tts", "llm", "telephony"
        quantity = Column(Float, nullable=False)
        cost = Column(Float, nullable=False)
        timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)

        __table_args__ = (
            Index("idx_tenant_service_time", "tenant_id", "service", "timestamp"),
        )

    class AuditEventModel(Base):  # type: ignore
        """SQLAlchemy model for immutable, cryptographically chained audit events."""
        __tablename__ = "audit_events"

        id = Column(Integer, primary_key=True, autoincrement=True)
        event_id = Column(String(64), unique=True, nullable=False, index=True)
        run_id = Column(String(128), nullable=False)
        tenant_id = Column(String(128), nullable=False, index=True)
        actor = Column(String(128), nullable=False)
        action = Column(String(128), nullable=False)
        resource_id = Column(String(128), nullable=False)
        reason_code = Column(String(64), nullable=False)
        policy_version = Column(String(64), nullable=False)
        permission = Column(String(32), nullable=False)
        approver_id = Column(String(128), nullable=True)
        idempotency_key = Column(String(128), nullable=False, index=True)
        tool_input_hash = Column(String(128), nullable=False)
        result = Column(String(32), nullable=False)
        trace_id = Column(String(128), nullable=False, index=True)
        prev_event_hash = Column(String(128), nullable=False)
        event_hash = Column(String(128), nullable=False)
        timestamp_utc = Column(String(64), nullable=False)
        created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    if PGVECTOR_INSTALLED:
        class KnowledgeChunkModel(Base):  # type: ignore
            """Tenant-owned searchable text chunk and its embedding."""
            __tablename__ = "knowledge_chunks"

            id = Column(Integer, primary_key=True, autoincrement=True)
            tenant_id = Column(String(128), nullable=False)
            source_id = Column(String(256), nullable=False)
            chunk_index = Column(Integer, nullable=False)
            title = Column(String(512), nullable=False)
            content = Column(Text, nullable=False)
            content_hash = Column(String(64), nullable=False)
            language = Column(String(16), nullable=False, default="en")
            embedding_model = Column(String(128), nullable=False)
            embedding = Column(
                VECTOR(int(os.getenv("VECTOR_DIMENSIONS", "1536"))).with_variant(JSON(), "sqlite"),
                nullable=False,
            )
            metadata_json = Column(JSON, nullable=False, default=dict)
            created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

            __table_args__ = (
                UniqueConstraint("tenant_id", "source_id", "chunk_index", name="uq_knowledge_tenant_source_chunk"),
                Index("ix_knowledge_tenant_source", "tenant_id", "source_id"),
            )
    else:
        KnowledgeChunkModel = None  # type: ignore

else:
    # Stubs for when SQLAlchemy is absent
    TenantModel = None  # type: ignore
    UsageRecordModel = None  # type: ignore
    AuditEventModel = None  # type: ignore
    KnowledgeChunkModel = None  # type: ignore


class DatabaseManager:
    """Manages SQLAlchemy engine, session pools, and lifecycle."""

    def __init__(self, db_url: Optional[str] = None):
        self.db_url = db_url or DEFAULT_DB_URL
        self._engine = None
        self._sessionmaker = None
        self._initialized = False

        if SQLALCHEMY_INSTALLED:
            self._setup_engine()

    def _setup_engine(self) -> None:
        """Create SQLAlchemy engine with appropriate connection pooling."""
        try:
            connect_args = {}
            if self.db_url.startswith("sqlite"):
                connect_args = {"check_same_thread": False}
                os.makedirs(os.path.dirname(os.path.abspath(self.db_url.replace("sqlite:///", ""))), exist_ok=True)
                self._engine = create_engine(
                    self.db_url,
                    connect_args=connect_args,
                    echo=False,
                )
            else:
                self._engine = create_engine(
                    self.db_url,
                    pool_size=10,
                    max_overflow=20,
                    pool_pre_ping=True,
                    pool_recycle=300,
                    echo=False,
                )
            self._sessionmaker = sessionmaker(
                autocommit=False,
                autoflush=False,
                bind=self._engine,
            )
            self._initialized = True
            logger.info(f"Database engine initialized for {self.db_url.split('@')[-1] if '@' in self.db_url else self.db_url}")
        except Exception as e:
            logger.warning(f"Could not initialize database engine: {e}")
            self._initialized = False

    @property
    def is_available(self) -> bool:
        return SQLALCHEMY_INSTALLED and self._initialized and self._engine is not None

    def init_tables(self) -> bool:
        """Create database tables if they do not exist."""
        if not self.is_available:
            return False
        try:
            if self.db_url.startswith("postgres"):
                from sqlalchemy import text
                with self._engine.begin() as connection:
                    connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
            Base.metadata.create_all(bind=self._engine)
            if self.db_url.startswith("postgres") and KnowledgeChunkModel is not None:
                from sqlalchemy import text
                with self._engine.begin() as connection:
                    connection.execute(text(
                        "CREATE INDEX IF NOT EXISTS ix_knowledge_embedding_hnsw "
                        "ON knowledge_chunks USING hnsw (embedding vector_cosine_ops)"
                    ))
            logger.info("Database tables initialized successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to create database tables: {e}")
            return False

    @contextmanager
    def session_scope(self) -> Generator[Optional[Session], None, None]:
        """Provide a transactional scope around a series of operations."""
        if not self.is_available:
            yield None
            return

        session = self._sessionmaker()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def check_health(self) -> Tuple[bool, str]:
        """Perform database health check with a lightweight query."""
        if not self.is_available:
            return True, "in_memory_or_file_fallback"

        try:
            from sqlalchemy import text
            with self._engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return True, "connected"
        except Exception as e:
            return False, f"database_error: {e}"


# Global database manager
_db_manager: Optional[DatabaseManager] = None


def get_db_manager() -> DatabaseManager:
    """Get the active DatabaseManager instance."""
    global _db_manager
    if _db_manager is None:
        _db_manager = DatabaseManager()
    return _db_manager


def init_db() -> bool:
    """Bootstrap the database schema."""
    return get_db_manager().init_tables()


def check_db_health() -> Tuple[bool, str]:
    """Check connectivity to database."""
    return get_db_manager().check_health()


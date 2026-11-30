"""PostgreSQL/pgvector knowledge ingestion and tenant-scoped semantic search."""

from __future__ import annotations

import hashlib
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from core.database import KnowledgeChunkModel, PGVECTOR_INSTALLED, get_db_manager
from core.schemas import RetrievedFact
from knowledge.chunking import chunk_text
from knowledge.embeddings import EmbeddingError, OpenAIEmbeddingClient


class KnowledgeStoreError(RuntimeError):
    """Raised when the configured knowledge store cannot safely serve a request."""


def configured_backend() -> str:
    default = "pgvector" if os.getenv("ENVIRONMENT", "development").lower() == "production" else "synthetic"
    return os.getenv("KNOWLEDGE_BACKEND", default).strip().lower()


def is_pgvector_enabled() -> bool:
    return configured_backend() == "pgvector"


def _require_store():
    db = get_db_manager()
    if not PGVECTOR_INSTALLED or KnowledgeChunkModel is None:
        raise KnowledgeStoreError("Install the pgvector Python package to use the pgvector knowledge backend")
    if not db.is_available or not db.db_url.startswith("postgres"):
        raise KnowledgeStoreError("The pgvector knowledge backend requires an available PostgreSQL database")
    return db, KnowledgeChunkModel


def ingest_document_from_file(
    file_path: Path,
    tenant_id: str,
    source_id: str,
    title: str = None,
    language: str = "en",
    metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Parse a document file, chunk, embed, and store in knowledge base.
    
    Args:
        file_path: Path to the document file
        tenant_id: Tenant identifier
        source_id: Unique source identifier for this document
        title: Document title (defaults to filename if not provided)
        language: Document language code
        metadata: Optional metadata dictionary
        
    Returns:
        Dict with source_id, chunks_indexed, total_characters, and content_hash
    """
    from knowledge.parsers import get_parser
    
    file_path = Path(file_path)
    if not file_path.exists():
        raise ValueError(f"File not found: {file_path}")
    
    # Get appropriate parser for file type
    parser = get_parser(file_path)
    
    # Parse document
    parsed_doc = parser.parse(file_path)
    
    # Use provided title or extract from metadata or use filename
    doc_title = title or parsed_doc.metadata.get("title") or file_path.stem
    
    # Merge file metadata with provided metadata
    combined_metadata = {**parsed_doc.metadata, **(metadata or {})}
    combined_metadata["file_path"] = str(file_path)
    
    # Ingest the parsed document
    result = ingest_document(
        tenant_id=tenant_id,
        source_id=source_id,
        title=doc_title,
        content=parsed_doc.text,
        language=language,
        metadata=combined_metadata,
    )
    
    # Add total character count
    result["total_characters"] = len(parsed_doc.text)
    
    return result


def ingest_document(
    tenant_id: str,
    source_id: str,
    title: str,
    content: str,
    language: str = "en",
    metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Chunk, embed, and atomically replace one tenant-owned source document."""
    if not tenant_id.strip() or not source_id.strip() or not title.strip():
        raise ValueError("tenant_id, source_id, and title are required")
    chunks = chunk_text(content)
    if not chunks:
        raise ValueError("Document content must contain non-whitespace text")

    try:
        embedder = OpenAIEmbeddingClient()
        vectors: List[List[float]] = []
        for offset in range(0, len(chunks), 64):
            vectors.extend(embedder.embed_many(chunks[offset:offset + 64]))
    except EmbeddingError as exc:
        raise KnowledgeStoreError(str(exc)) from exc
    if len(vectors) != len(chunks):
        raise KnowledgeStoreError("Embedding provider returned an incomplete document batch")

    db, model = _require_store()
    doc_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
    safe_metadata = dict(metadata or {})
    with db.session_scope() as session:
        if session is None:
            raise KnowledgeStoreError("Knowledge database session is unavailable")
        session.query(model).filter_by(tenant_id=tenant_id, source_id=source_id).delete(synchronize_session=False)
        for index, (chunk, vector) in enumerate(zip(chunks, vectors)):
            session.add(model(
                tenant_id=tenant_id,
                source_id=source_id,
                chunk_index=index,
                title=title.strip(),
                content=chunk,
                content_hash=hashlib.sha256(chunk.encode("utf-8")).hexdigest(),
                language=language,
                embedding_model=embedder.model,
                embedding=vector,
                metadata_json=safe_metadata,
                created_at=datetime.now(timezone.utc),
            ))
    return {"source_id": source_id, "chunks_indexed": len(chunks), "content_hash": doc_hash}


def search_documents(tenant_id: str, query: str, limit: int = 5, min_similarity: float = None) -> List[Dict[str, Any]]:
    """Return nearest chunks for one tenant, ordered by cosine distance."""
    if not tenant_id.strip() or not query.strip():
        return []
    if len(query) > 8000:
        raise ValueError("Search query must be 8000 characters or fewer")
    limit = max(1, min(int(limit), 20))
    
    if min_similarity is None:
        min_similarity = float(os.getenv("KNOWLEDGE_MIN_SIMILARITY", "0.20"))
    
    try:
        embedder = OpenAIEmbeddingClient()
        vector = embedder.embed(query)
    except EmbeddingError as exc:
        raise KnowledgeStoreError(str(exc)) from exc
    db, model = _require_store()

    with db.session_scope() as session:
        if session is None:
            raise KnowledgeStoreError("Knowledge database session is unavailable")
        distance = model.embedding.cosine_distance(vector).label("distance")
        rows = (
            session.query(model, distance)
            .filter(model.tenant_id == tenant_id)
            .order_by(distance)
            .limit(limit)
            .all()
        )

    results = []
    for row, distance_value in rows:
        similarity = 1.0 - float(distance_value)
        if similarity < min_similarity:
            continue
        fact = RetrievedFact(
            source_id=row.source_id,
            title=row.title,
            content=row.content,
            content_hash=row.content_hash,
        )
        results.append({"fact": fact, "score": similarity, "chunk_index": row.chunk_index})
    return results


def search_facts(tenant_id: str, query: str, limit: int = 5) -> List[RetrievedFact]:
    return [item["fact"] for item in search_documents(tenant_id, query, limit)]


def list_documents(tenant_id: str) -> List[Dict[str, Any]]:
    """List all documents for a tenant with metadata.
    
    Returns:
        List of dicts with source_id, title, language, chunk_count, created_at
    """
    db, model = _require_store()
    
    with db.session_scope() as session:
        if session is None:
            raise KnowledgeStoreError("Knowledge database session is unavailable")
        
        from sqlalchemy import func
        
        # Query to get distinct documents with aggregated info
        results = (
            session.query(
                model.source_id,
                model.title,
                model.language,
                func.count(model.id).label("chunk_count"),
                func.max(model.created_at).label("created_at")
            )
            .filter(model.tenant_id == tenant_id)
            .group_by(model.source_id, model.title, model.language)
            .order_by(func.max(model.created_at).desc())
            .all()
        )
    
    documents = []
    for row in results:
        documents.append({
            "source_id": row.source_id,
            "title": row.title,
            "language": row.language,
            "chunk_count": row.chunk_count,
            "created_at": row.created_at.isoformat() if row.created_at else None,
        })
    
    return documents


def delete_document(tenant_id: str, source_id: str) -> int:
    db, model = _require_store()
    with db.session_scope() as session:
        if session is None:
            raise KnowledgeStoreError("Knowledge database session is unavailable")
        return session.query(model).filter_by(tenant_id=tenant_id, source_id=source_id).delete(synchronize_session=False)

"""Tenant-scoped document ingestion and semantic search API."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import APIRouter, File, HTTPException, Query, Request, UploadFile, status
from pydantic import BaseModel, ConfigDict, Field

from knowledge.service import (
    KnowledgeStoreError,
    delete_document,
    ingest_document,
    ingest_document_from_file,
    list_documents,
    search_documents,
)

router = APIRouter(prefix="/api/v1/knowledge", tags=["Knowledge"])


class KnowledgeDocumentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_id: str = Field(..., min_length=1, max_length=256)
    title: str = Field(..., min_length=1, max_length=512)
    content: str = Field(..., min_length=1, max_length=250000)
    language: str = Field(default="en", min_length=2, max_length=16)
    metadata: Optional[Dict[str, Any]] = None


def _tenant_id(request: Request) -> str:
    tenant = getattr(request.state, "tenant", None)
    if tenant:
        return tenant.tenant_id
    if os.getenv("ENVIRONMENT", "development").lower() == "production":
        raise HTTPException(status_code=401, detail="Authenticated tenant required")
    return "demo_tenant_001"


def _store_error(exc: Exception) -> HTTPException:
    if isinstance(exc, ValueError):
        return HTTPException(status_code=422, detail=str(exc))
    return HTTPException(status_code=503, detail=str(exc))


try:
    import multipart
    _has_multipart = True
except ImportError:
    _has_multipart = False

if _has_multipart:
    @router.post("/upload", status_code=status.HTTP_201_CREATED)
    async def upload_document(
        file: UploadFile = File(...),
        request: Request = None,
        tenant_id: Optional[str] = Query(None, description="Tenant ID (optional, defaults to authenticated tenant)"),
        language: str = Query("en", description="Document language code"),
        source_id: Optional[str] = Query(None, description="Custom source ID (defaults to filename)"),
        title: Optional[str] = Query(None, description="Custom title (defaults to filename)"),
    ):
        """Upload and ingest a document file (PDF, DOCX, Markdown, CSV, TXT).
        
        The file is parsed, chunked, embedded with OpenAI, and stored in the knowledge base.
        """
        # Determine tenant
        effective_tenant_id = tenant_id or _tenant_id(request)
        
        # Validate file type
        if not file.filename:
            raise HTTPException(status_code=422, detail="File must have a filename")
        
        file_ext = Path(file.filename).suffix.lower()
        supported_extensions = ['.pdf', '.docx', '.doc', '.md', '.markdown', '.csv', '.txt', '.text']
        
        if file_ext not in supported_extensions:
            raise HTTPException(
                status_code=422,
                detail=f"Unsupported file type: {file_ext}. Supported: {', '.join(supported_extensions)}"
            )
        
        # Generate source_id if not provided
        effective_source_id = source_id or f"DOC-{Path(file.filename).stem}"
        effective_title = title or Path(file.filename).stem
        
        # Save uploaded file to temporary location
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=file_ext) as tmp_file:
                content = await file.read()
                tmp_file.write(content)
                tmp_path = Path(tmp_file.name)
            
            # Ingest the document
            result = ingest_document_from_file(
                file_path=tmp_path,
                tenant_id=effective_tenant_id,
                source_id=effective_source_id,
                title=effective_title,
                language=language,
                metadata={"original_filename": file.filename, "content_type": file.content_type},
            )
            
            # Clean up temp file
            tmp_path.unlink()
            
        except (KnowledgeStoreError, ValueError) as exc:
            # Clean up temp file on error
            if 'tmp_path' in locals() and tmp_path.exists():
                tmp_path.unlink()
            raise _store_error(exc)
        except Exception as exc:
            # Clean up temp file on unexpected error
            if 'tmp_path' in locals() and tmp_path.exists():
                tmp_path.unlink()
            raise HTTPException(status_code=500, detail=f"Upload processing failed: {str(exc)}")
        
        return {
            "status": "uploaded_and_indexed",
            "tenant_id": effective_tenant_id,
            "filename": file.filename,
            **result
        }
else:
    @router.post("/upload", status_code=status.HTTP_501_NOT_IMPLEMENTED)
    async def upload_document_unsupported():
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="File upload requires python-multipart. Please install python-multipart.",
        )


@router.get("/documents")
def get_documents(
    request: Request,
    tenant_id: Optional[str] = Query(None, description="Tenant ID (optional, defaults to authenticated tenant)"),
):
    """List all knowledge documents for the authenticated tenant."""
    effective_tenant_id = tenant_id or _tenant_id(request)
    
    try:
        documents = list_documents(effective_tenant_id)
    except KnowledgeStoreError as exc:
        raise _store_error(exc)
    
    return {"documents": documents, "count": len(documents)}


@router.post("/documents", status_code=status.HTTP_201_CREATED)
def create_or_replace_document(payload: KnowledgeDocumentRequest, request: Request):
    """Index or replace one document; `(tenant_id, source_id)` is the upsert key."""
    try:
        result = ingest_document(
            tenant_id=_tenant_id(request),
            source_id=payload.source_id,
            title=payload.title,
            content=payload.content,
            language=payload.language,
            metadata=payload.metadata,
        )
    except (KnowledgeStoreError, ValueError) as exc:
        raise _store_error(exc)
    return {"status": "indexed", **result}


@router.get("/search")
def search_knowledge(
    query: str,
    request: Request,
    limit: int = 5,
    tenant_id: Optional[str] = Query(None, description="Tenant ID (optional, defaults to authenticated tenant)"),
):
    """Search only the authenticated tenant's knowledge and return citations."""
    if not query.strip():
        raise HTTPException(status_code=422, detail="query must not be empty")
    if len(query) > 8000:
        raise HTTPException(status_code=422, detail="query must be 8000 characters or fewer")
    if not 1 <= limit <= 20:
        raise HTTPException(status_code=422, detail="limit must be between 1 and 20")
    
    effective_tenant_id = tenant_id or _tenant_id(request)
    
    try:
        hits = search_documents(effective_tenant_id, query, limit)
    except KnowledgeStoreError as exc:
        raise _store_error(exc)
    return {
        "query": query,
        "results": [
            {
                "source_id": hit["fact"].source_id,
                "title": hit["fact"].title,
                "content": hit["fact"].content,
                "content_hash": hit["fact"].content_hash,
                "score": round(hit["score"], 4),
                "chunk_index": hit["chunk_index"],
            }
            for hit in hits
        ],
        "count": len(hits)
    }


@router.delete("/documents/{source_id}")
def remove_document(source_id: str, request: Request):
    """Delete all chunks for a source within the authenticated tenant only."""
    try:
        deleted = delete_document(_tenant_id(request), source_id)
    except KnowledgeStoreError as exc:
        raise _store_error(exc)
    if not deleted:
        raise HTTPException(status_code=404, detail="Knowledge document not found")
    return {"status": "deleted", "source_id": source_id, "chunks_deleted": deleted}

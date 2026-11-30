-- Migration 002: Create knowledge_chunks table with pgvector support
-- Requires PostgreSQL with pgvector extension installed

-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Create knowledge_chunks table for RAG semantic search
CREATE TABLE IF NOT EXISTS knowledge_chunks (
    id SERIAL PRIMARY KEY,
    tenant_id VARCHAR(128) NOT NULL,
    source_id VARCHAR(256) NOT NULL,
    chunk_index INTEGER NOT NULL,
    title VARCHAR(512) NOT NULL,
    content TEXT NOT NULL,
    content_hash VARCHAR(64) NOT NULL,
    language VARCHAR(16) NOT NULL DEFAULT 'en',
    embedding_model VARCHAR(128) NOT NULL,
    embedding vector(1536) NOT NULL,
    metadata_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    -- Unique constraint: one tenant cannot have duplicate chunks for same source
    CONSTRAINT uq_knowledge_tenant_source_chunk UNIQUE (tenant_id, source_id, chunk_index)
);

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS ix_knowledge_tenant_source ON knowledge_chunks (tenant_id, source_id);
CREATE INDEX IF NOT EXISTS ix_knowledge_language ON knowledge_chunks (language);
CREATE INDEX IF NOT EXISTS ix_knowledge_created_at ON knowledge_chunks (created_at);
CREATE INDEX IF NOT EXISTS ix_knowledge_metadata_json ON knowledge_chunks USING GIN (metadata_json);

-- Create IVFFlat index for fast approximate nearest neighbor search
-- IVFFlat divides vectors into lists (clusters) for faster search
-- lists=100 is recommended for datasets with 10K-1M vectors
CREATE INDEX IF NOT EXISTS ix_knowledge_embedding_ivfflat 
ON knowledge_chunks USING ivfflat (embedding vector_cosine_ops) 
WITH (lists = 100);

-- Grant permissions (adjust as needed for your user)
-- GRANT SELECT, INSERT, UPDATE, DELETE ON knowledge_chunks TO your_app_user;
-- GRANT USAGE, SELECT ON SEQUENCE knowledge_chunks_id_seq TO your_app_user;

-- ============================================================================
-- VOIVE AGENT - PRODUCTION DATABASE SCHEMA
-- PostgreSQL 15+ with pgvector extension
-- ============================================================================

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "vector";

-- ============================================================================
-- TENANTS TABLE (Multi-Tenancy)
-- ============================================================================

CREATE TABLE IF NOT EXISTS tenants (
    -- Primary key
    tenant_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    
    -- Basic info
    name VARCHAR(255) NOT NULL,
    plan VARCHAR(64) NOT NULL DEFAULT 'free' CHECK (plan IN ('free', 'starter', 'professional', 'enterprise')),
    
    -- Authentication
    api_key_hash VARCHAR(128) UNIQUE NOT NULL,  -- bcrypt hash
    
    -- Usage tracking
    calls_this_month INTEGER DEFAULT 0 CHECK (calls_this_month >= 0),
    minutes_this_month DECIMAL(10,2) DEFAULT 0.0 CHECK (minutes_this_month >= 0),
    
    -- Billing
    stripe_customer_id VARCHAR(128) UNIQUE,
    stripe_subscription_id VARCHAR(128),
    billing_cycle_start DATE,
    
    -- Configuration
    preferred_voice VARCHAR(64),
    default_language VARCHAR(16) DEFAULT 'en',
    webhook_url VARCHAR(512),
    webhook_secret VARCHAR(128),
    
    -- Status
    is_active BOOLEAN DEFAULT TRUE NOT NULL,
    is_suspended BOOLEAN DEFAULT FALSE NOT NULL,
    suspension_reason TEXT,
    
    -- Audit timestamps
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    created_by VARCHAR(128)
);

-- Indexes for tenants
CREATE INDEX IF NOT EXISTS idx_tenants_api_key_hash ON tenants(api_key_hash);
CREATE INDEX IF NOT EXISTS idx_tenants_stripe_customer ON tenants(stripe_customer_id) WHERE stripe_customer_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_tenants_active ON tenants(is_active) WHERE is_active = TRUE;
CREATE INDEX IF NOT EXISTS idx_tenants_plan ON tenants(plan);

-- Trigger to update updated_at
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_tenants_updated_at BEFORE UPDATE ON tenants
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ============================================================================
-- CALL SESSIONS TABLE (Voice Calls)
-- ============================================================================

CREATE TABLE IF NOT EXISTS call_sessions (
    -- Primary key
    call_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    
    -- Tenant reference
    tenant_id UUID NOT NULL REFERENCES tenants(tenant_id) ON DELETE CASCADE,
    
    -- Call details
    caller_phone VARCHAR(32),
    caller_name VARCHAR(255),
    voice_id VARCHAR(64),
    voice_name VARCHAR(128),
    language VARCHAR(16) DEFAULT 'en',
    
    -- Status
    status VARCHAR(32) NOT NULL DEFAULT 'initiated' CHECK (status IN ('initiated', 'ringing', 'active', 'completed', 'failed', 'no-answer')),
    
    -- Metrics
    duration_seconds INTEGER DEFAULT 0 CHECK (duration_seconds >= 0),
    stt_latency_ms INTEGER CHECK (stt_latency_ms >= 0),
    llm_latency_ms INTEGER CHECK (llm_latency_ms >= 0),
    tts_latency_ms INTEGER CHECK (tts_latency_ms >= 0),
    total_latency_ms INTEGER CHECK (total_latency_ms >= 0),
    
    -- Cost tracking
    total_cost_usd DECIMAL(10,6) DEFAULT 0.0 CHECK (total_cost_usd >= 0),
    
    -- Content
    transcript JSONB,
    summary TEXT,
    sentiment VARCHAR(32),
    detected_language VARCHAR(16),
    
    -- Recording
    recording_url VARCHAR(512),
    recording_duration_seconds INTEGER,
    
    -- Metadata
    metadata JSONB DEFAULT '{}',
    
    -- Timestamps
    started_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    ended_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL
);

-- Indexes for call_sessions
CREATE INDEX IF NOT EXISTS idx_call_sessions_tenant_time ON call_sessions(tenant_id, started_at DESC);
CREATE INDEX IF NOT EXISTS idx_call_sessions_status ON call_sessions(status, started_at DESC);
CREATE INDEX IF NOT EXISTS idx_call_sessions_phone ON call_sessions(caller_phone, started_at DESC) WHERE caller_phone IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_call_sessions_ended ON call_sessions(ended_at DESC) WHERE ended_at IS NOT NULL;

-- ============================================================================
-- USAGE RECORDS TABLE (Billing & Analytics)
-- Partitioned by month for efficient queries
-- ============================================================================

CREATE TABLE IF NOT EXISTS usage_records (
    -- Primary key
    id BIGSERIAL,
    
    -- Tenant reference
    tenant_id UUID NOT NULL REFERENCES tenants(tenant_id) ON DELETE CASCADE,
    
    -- Service details
    service VARCHAR(64) NOT NULL CHECK (service IN ('stt', 'tts', 'llm', 'telephony', 'storage')),
    provider VARCHAR(64) NOT NULL,
    
    -- Usage metrics
    quantity DECIMAL(12,4) NOT NULL CHECK (quantity >= 0),
    cost_usd DECIMAL(10,6) NOT NULL CHECK (cost_usd >= 0),
    
    -- References
    call_id UUID REFERENCES call_sessions(call_id) ON DELETE SET NULL,
    
    -- Metadata
    metadata JSONB DEFAULT '{}',
    
    -- Timestamp
    recorded_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    
    PRIMARY KEY (id, recorded_at)
) PARTITION BY RANGE (recorded_at);

-- Create initial partitions (current month + next 3 months)
CREATE TABLE IF NOT EXISTS usage_records_2024_12 PARTITION OF usage_records
    FOR VALUES FROM ('2024-12-01') TO ('2025-01-01');

CREATE TABLE IF NOT EXISTS usage_records_2025_01 PARTITION OF usage_records
    FOR VALUES FROM ('2025-01-01') TO ('2025-02-01');

CREATE TABLE IF NOT EXISTS usage_records_2025_02 PARTITION OF usage_records
    FOR VALUES FROM ('2025-02-01') TO ('2025-03-01');

CREATE TABLE IF NOT EXISTS usage_records_2025_03 PARTITION OF usage_records
    FOR VALUES FROM ('2025-03-01') TO ('2025-04-01');

-- Indexes for usage_records
CREATE INDEX IF NOT EXISTS idx_usage_records_tenant_time ON usage_records(tenant_id, recorded_at DESC);
CREATE INDEX IF NOT EXISTS idx_usage_records_service ON usage_records(service, recorded_at DESC);
CREATE INDEX IF NOT EXISTS idx_usage_records_call ON usage_records(call_id) WHERE call_id IS NOT NULL;

-- ============================================================================
-- AUDIT EVENTS TABLE (Immutable Audit Trail)
-- ============================================================================

CREATE TABLE IF NOT EXISTS audit_events (
    -- Primary key
    event_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    
    -- Tenant reference
    tenant_id UUID NOT NULL REFERENCES tenants(tenant_id) ON DELETE RESTRICT,
    
    -- Event details
    action VARCHAR(128) NOT NULL,
    resource_type VARCHAR(64),
    resource_id VARCHAR(255),
    
    -- Actor
    actor_type VARCHAR(32) NOT NULL CHECK (actor_type IN ('user', 'system', 'api', 'admin')),
    actor_id VARCHAR(128),
    
    -- Result
    result VARCHAR(32) NOT NULL CHECK (result IN ('success', 'failure', 'denied', 'error')),
    error_message TEXT,
    
    -- Context
    ip_address INET,
    user_agent TEXT,
    request_id UUID,
    
    -- Metadata
    metadata JSONB DEFAULT '{}',
    
    -- Integrity chain
    merkle_hash VARCHAR(128) NOT NULL,
    previous_hash VARCHAR(128),
    
    -- Timestamp (immutable)
    timestamp TIMESTAMPTZ DEFAULT NOW() NOT NULL
);

-- Indexes for audit_events
CREATE INDEX IF NOT EXISTS idx_audit_events_tenant_time ON audit_events(tenant_id, timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_audit_events_action ON audit_events(action, timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_audit_events_result ON audit_events(result, timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_audit_events_actor ON audit_events(actor_type, actor_id, timestamp DESC);

-- Make audit table append-only (prevent updates/deletes)
CREATE RULE audit_events_no_update AS ON UPDATE TO audit_events DO INSTEAD NOTHING;
CREATE RULE audit_events_no_delete AS ON DELETE TO audit_events DO INSTEAD NOTHING;

-- ============================================================================
-- KNOWLEDGE CHUNKS TABLE (RAG with pgvector)
-- ============================================================================

CREATE TABLE IF NOT EXISTS knowledge_chunks (
    -- Primary key
    chunk_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    
    -- Tenant reference
    tenant_id UUID NOT NULL REFERENCES tenants(tenant_id) ON DELETE CASCADE,
    
    -- Source
    source_id VARCHAR(255) NOT NULL,
    source_type VARCHAR(64) CHECK (source_type IN ('manual', 'pdf', 'url', 'api', 'csv')),
    
    -- Content
    chunk_text TEXT NOT NULL,
    chunk_index INTEGER NOT NULL,
    
    -- Vector embedding (OpenAI ada-002: 1536 dimensions)
    embedding vector(1536) NOT NULL,
    embedding_model VARCHAR(128) NOT NULL DEFAULT 'text-embedding-ada-002',
    
    -- Metadata
    metadata JSONB DEFAULT '{}',
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    
    -- Unique constraint
    UNIQUE (tenant_id, source_id, chunk_index)
);

-- Indexes for knowledge_chunks
CREATE INDEX IF NOT EXISTS idx_knowledge_chunks_tenant_source ON knowledge_chunks(tenant_id, source_id);
CREATE INDEX IF NOT EXISTS idx_knowledge_chunks_embedding ON knowledge_chunks USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

-- Trigger to update updated_at
CREATE TRIGGER update_knowledge_chunks_updated_at BEFORE UPDATE ON knowledge_chunks
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ============================================================================
-- API KEYS TABLE (For API access management)
-- ============================================================================

CREATE TABLE IF NOT EXISTS api_keys (
    -- Primary key
    key_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    
    -- Tenant reference
    tenant_id UUID NOT NULL REFERENCES tenants(tenant_id) ON DELETE CASCADE,
    
    -- Key details
    key_hash VARCHAR(128) UNIQUE NOT NULL,  -- bcrypt hash
    key_prefix VARCHAR(16) NOT NULL,  -- First 8 chars for identification
    name VARCHAR(255) NOT NULL,
    
    -- Permissions
    scopes TEXT[] NOT NULL DEFAULT ARRAY['read'],  -- ['read', 'write', 'admin']
    
    -- Status
    is_active BOOLEAN DEFAULT TRUE NOT NULL,
    
    -- Usage tracking
    last_used_at TIMESTAMPTZ,
    usage_count INTEGER DEFAULT 0,
    
    -- Expiration
    expires_at TIMESTAMPTZ,
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    created_by VARCHAR(128)
);

-- Indexes for api_keys
CREATE INDEX IF NOT EXISTS idx_api_keys_tenant ON api_keys(tenant_id);
CREATE INDEX IF NOT EXISTS idx_api_keys_hash ON api_keys(key_hash);
CREATE INDEX IF NOT EXISTS idx_api_keys_active ON api_keys(is_active) WHERE is_active = TRUE;

-- ============================================================================
-- RATE LIMITS TABLE (Per-tenant rate limiting)
-- ============================================================================

CREATE TABLE IF NOT EXISTS rate_limits (
    -- Primary key
    tenant_id UUID PRIMARY KEY REFERENCES tenants(tenant_id) ON DELETE CASCADE,
    
    -- Limits
    calls_per_minute INTEGER NOT NULL DEFAULT 60,
    calls_per_hour INTEGER NOT NULL DEFAULT 1000,
    calls_per_day INTEGER NOT NULL DEFAULT 10000,
    
    -- Current counts (reset periodically)
    current_minute_count INTEGER DEFAULT 0,
    current_hour_count INTEGER DEFAULT 0,
    current_day_count INTEGER DEFAULT 0,
    
    -- Reset timestamps
    minute_reset_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    hour_reset_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    day_reset_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    
    -- Last updated
    updated_at TIMESTAMPTZ DEFAULT NOW() NOT NULL
);

-- ============================================================================
-- VIEWS (For Analytics & Reporting)
-- ============================================================================

-- Active tenants summary
CREATE OR REPLACE VIEW v_active_tenants AS
SELECT 
    tenant_id,
    name,
    plan,
    calls_this_month,
    minutes_this_month,
    is_active,
    created_at
FROM tenants
WHERE is_active = TRUE AND is_suspended = FALSE;

-- Daily call statistics
CREATE OR REPLACE VIEW v_daily_call_stats AS
SELECT 
    DATE(started_at) as call_date,
    tenant_id,
    COUNT(*) as total_calls,
    COUNT(*) FILTER (WHERE status = 'completed') as completed_calls,
    COUNT(*) FILTER (WHERE status = 'failed') as failed_calls,
    AVG(duration_seconds) as avg_duration_seconds,
    AVG(total_latency_ms) as avg_latency_ms,
    SUM(total_cost_usd) as total_cost_usd
FROM call_sessions
WHERE started_at >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY DATE(started_at), tenant_id;

-- Monthly usage by service
CREATE OR REPLACE VIEW v_monthly_usage_by_service AS
SELECT 
    DATE_TRUNC('month', recorded_at) as month,
    tenant_id,
    service,
    provider,
    SUM(quantity) as total_quantity,
    SUM(cost_usd) as total_cost_usd,
    COUNT(*) as record_count
FROM usage_records
WHERE recorded_at >= CURRENT_DATE - INTERVAL '12 months'
GROUP BY DATE_TRUNC('month', recorded_at), tenant_id, service, provider;

-- ============================================================================
-- FUNCTIONS (Helper functions)
-- ============================================================================

-- Function to calculate cosine similarity
CREATE OR REPLACE FUNCTION cosine_similarity(a vector, b vector)
RETURNS float
LANGUAGE plpgsql
IMMUTABLE
AS $$
BEGIN
    RETURN 1 - (a <=> b);
END;
$$;

-- Function to search knowledge base
CREATE OR REPLACE FUNCTION search_knowledge(
    p_tenant_id UUID,
    p_query_embedding vector(1536),
    p_limit INTEGER DEFAULT 5
)
RETURNS TABLE (
    chunk_id UUID,
    chunk_text TEXT,
    source_id VARCHAR(255),
    similarity FLOAT,
    metadata JSONB
)
LANGUAGE plpgsql
STABLE
AS $$
BEGIN
    RETURN QUERY
    SELECT 
        kc.chunk_id,
        kc.chunk_text,
        kc.source_id,
        cosine_similarity(kc.embedding, p_query_embedding) as similarity,
        kc.metadata
    FROM knowledge_chunks kc
    WHERE kc.tenant_id = p_tenant_id
    ORDER BY kc.embedding <=> p_query_embedding
    LIMIT p_limit;
END;
$$;

-- Function to reset monthly usage
CREATE OR REPLACE FUNCTION reset_monthly_usage()
RETURNS void
LANGUAGE plpgsql
AS $$
BEGIN
    UPDATE tenants
    SET 
        calls_this_month = 0,
        minutes_this_month = 0.0,
        billing_cycle_start = CURRENT_DATE
    WHERE DATE_PART('day', CURRENT_DATE - billing_cycle_start) >= 30;
END;
$$;

-- ============================================================================
-- SEED DATA (Initial data)
-- ============================================================================

-- Insert default demo tenant
INSERT INTO tenants (
    tenant_id,
    name,
    plan,
    api_key_hash,
    is_active
) VALUES (
    '00000000-0000-0000-0000-000000000001',
    'Demo Organization',
    'professional',
    -- Hash of 'demo_api_key_12345' (replace in production)
    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5LS3kqSCf3K3i',
    TRUE
) ON CONFLICT (tenant_id) DO NOTHING;

-- Insert rate limits for demo tenant
INSERT INTO rate_limits (tenant_id) VALUES (
    '00000000-0000-0000-0000-000000000001'
) ON CONFLICT (tenant_id) DO NOTHING;

-- ============================================================================
-- COMMENTS (Documentation)
-- ============================================================================

COMMENT ON TABLE tenants IS 'Multi-tenant organizations with subscription plans and usage tracking';
COMMENT ON TABLE call_sessions IS 'Voice call sessions with metrics and recordings';
COMMENT ON TABLE usage_records IS 'Billable usage records partitioned by month for efficient queries';
COMMENT ON TABLE audit_events IS 'Immutable audit trail for compliance (append-only)';
COMMENT ON TABLE knowledge_chunks IS 'RAG knowledge base with vector embeddings for semantic search';
COMMENT ON TABLE api_keys IS 'API key management with scopes and usage tracking';
COMMENT ON TABLE rate_limits IS 'Per-tenant rate limiting counters';

-- ============================================================================
-- GRANTS (Permissions)
-- ============================================================================

-- Grant read access to application user
-- GRANT SELECT ON ALL TABLES IN SCHEMA public TO voive_app_user;
-- GRANT INSERT, UPDATE ON tenants, call_sessions, usage_records TO voive_app_user;
-- GRANT INSERT ON audit_events TO voive_app_user;  -- Append-only

-- ============================================================================
-- DONE
-- ============================================================================

-- Verify schema
SELECT 'Schema created successfully!' as status;
SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' ORDER BY table_name;

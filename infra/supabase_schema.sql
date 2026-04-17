-- Extension for vector embeddings
CREATE EXTENSION IF NOT EXISTS vector;

-- 1. Base Tables (Multi-tenant)
CREATE TABLE public.tenants (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE public.drivers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID REFERENCES public.tenants(id) NOT NULL,
    name VARCHAR(255) NOT NULL,
    status VARCHAR(50) DEFAULT 'offline',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE public.orders (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID REFERENCES public.tenants(id) NOT NULL,
    pickup_address TEXT NOT NULL,
    pickup_lat DOUBLE PRECISION,
    pickup_lng DOUBLE PRECISION,
    dropoff_address TEXT NOT NULL,
    dropoff_lat DOUBLE PRECISION,
    dropoff_lng DOUBLE PRECISION,
    status VARCHAR(50) DEFAULT 'unassigned',
    payout NUMERIC(10, 2),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 2. Row Level Security Policies
ALTER TABLE public.tenants ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.drivers ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.orders ENABLE ROW LEVEL SECURITY;

-- Note: Policies enforce that users/agents can only view data bound to their tenant_id.
CREATE POLICY "Tenant Isolation" ON public.drivers
    FOR ALL
    USING (tenant_id = auth.uid()); -- Assumes JWT passes tenant_id to auth.uid or similar custom claim

-- 3. Dedicated Memories Schema for AI Access
CREATE SCHEMA IF NOT EXISTS ai_memories;

-- Note: The role would be restricted in production so agents only run within this schema
-- CREATE ROLE memories_role NOINHERIT;
-- GRANT USAGE ON SCHEMA ai_memories TO memories_role;

CREATE TABLE ai_memories.driver_notes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    driver_id UUID REFERENCES public.drivers(id) NOT NULL,
    content TEXT NOT NULL,
    embedding vector(768), -- Gemini 1.5 embeddings
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 4. Vector Search Function for the Traffic/Safety Agent
CREATE OR REPLACE FUNCTION ai_memories.match_driver_notes(
    query_embedding vector(768),
    match_threshold float,
    match_count int
)
RETURNS TABLE (
    id UUID,
    driver_id UUID,
    content TEXT,
    similarity float
)
LANGUAGE plpgsql
AS $$
BEGIN
    RETURN QUERY
    SELECT
        notes.id,
        notes.driver_id,
        notes.content,
        1 - (notes.embedding <=> query_embedding) AS similarity
    FROM ai_memories.driver_notes AS notes
    WHERE 1 - (notes.embedding <=> query_embedding) > match_threshold
    ORDER BY notes.embedding <=> query_embedding
    LIMIT match_count;
END;
$$;

-- 1. Optimize Tables for Hybrid Search
-- Ensure JSONB columns are indexed for fast filtering
CREATE INDEX IF NOT EXISTS idx_kb_metadata ON public.knowledge_base USING gin (metadata);
CREATE INDEX IF NOT EXISTS idx_pw_metadata ON public.past_work USING gin (metadata);

-- 2. Enterprise Search Function (Vector + Metadata Filter)
CREATE OR REPLACE FUNCTION match_knowledge_advanced(
  query_embedding vector(1536),
  match_threshold float,
  match_count int,
  filter jsonb DEFAULT '{}'::jsonb
)
RETURNS TABLE (
  id bigint,
  content text,
  category text,
  similarity float
)
LANGUAGE plpgsql
AS $$
BEGIN
  RETURN QUERY
  SELECT
    kb.id,
    kb.content,
    kb.category,
    1 - (kb.embedding <=> query_embedding) as similarity
  FROM knowledge_base kb
  WHERE 1 - (kb.embedding <=> query_embedding) > match_threshold
  AND kb.metadata @> filter -- High-performance JSONB containment check
  ORDER BY kb.embedding <=> query_embedding
  LIMIT match_count;
END;
$$;

-- 3. Episodic Memory Search with Scope
CREATE OR REPLACE FUNCTION match_past_work_advanced(
  query_embedding vector(1536),
  match_threshold float,
  match_count int,
  filter jsonb DEFAULT '{}'::jsonb
)
RETURNS TABLE (
  id bigint,
  final_output text,
  metadata jsonb,
  similarity float
)
LANGUAGE plpgsql
AS $$
BEGIN
  RETURN QUERY
  SELECT
    pw.id,
    pw.final_output,
    pw.metadata,
    1 - (pw.embedding <=> query_embedding) as similarity
  FROM past_work pw
  WHERE 1 - (pw.embedding <=> query_embedding) > match_threshold
  AND pw.metadata @> filter
  ORDER BY pw.embedding <=> query_embedding
  LIMIT match_count;
END;
$$;
-- FUNCTION: Semantic Search for Knowledge Base
-- Sorts by similarity (1 - cosine_distance)
CREATE OR REPLACE FUNCTION match_knowledge(
  query_embedding vector(1536),
  match_threshold float,
  match_count int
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
  ORDER BY kb.embedding <=> query_embedding
  LIMIT match_count;
END;
$$;

-- FUNCTION: Semantic Search for Past Work (Episodic Memory)
CREATE OR REPLACE FUNCTION match_past_work(
  query_embedding vector(1536),
  match_threshold float,
  match_count int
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
  ORDER BY pw.embedding <=> query_embedding
  LIMIT match_count;
END;
$$;
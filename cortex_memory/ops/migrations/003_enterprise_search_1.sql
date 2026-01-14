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
  similarity float,
  recency_score float -- New return field
)
LANGUAGE plpgsql
AS $$
BEGIN
  RETURN QUERY
  SELECT
    pw.id,
    pw.final_output,
    pw.metadata,
    (1 - (pw.embedding <=> query_embedding)) as similarity,
    -- OPTIMIZATION: Recency Boost
    -- Newer items get a small multiplier. 
    -- Logic: 10% boost if created within last 30 days.
    (1 - (pw.embedding <=> query_embedding)) * (
        CASE 
            WHEN pw.created_at > NOW() - INTERVAL '30 days' THEN 1.1 
            ELSE 1.0 
        END
    ) as recency_score
  FROM past_work pw
  WHERE 1 - (pw.embedding <=> query_embedding) > match_threshold
  AND pw.metadata @> filter
  -- Order by the boosted score, not raw similarity
  ORDER BY recency_score DESC
  LIMIT match_count;
END;
$$;
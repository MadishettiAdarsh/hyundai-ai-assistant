-- 003_vector_search_functions.sql
-- Vector similarity retrieval functions using pgvector cosine distance.

CREATE OR REPLACE FUNCTION public.match_document_chunks(
    query_embedding vector(1536),
    match_threshold DOUBLE PRECISION DEFAULT 0.25,
    match_count INTEGER DEFAULT 10,
    filter_user_id UUID DEFAULT auth.uid(),
    filter_vehicle_models TEXT[] DEFAULT NULL,
    filter_document_ids UUID[] DEFAULT NULL
)
RETURNS TABLE (
    id UUID,
    document_id UUID,
    original_filename TEXT,
    vehicle_model TEXT,
    page_number INTEGER,
    chunk_number INTEGER,
    content TEXT,
    metadata JSONB,
    similarity DOUBLE PRECISION
)
LANGUAGE plpgsql
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
BEGIN
    IF filter_user_id IS NULL THEN
        RAISE EXCEPTION 'filter_user_id must not be null';
    END IF;

    RETURN QUERY
    SELECT
        dc.id,
        dc.document_id,
        d.original_filename,
        dc.vehicle_model,
        dc.page_number,
        dc.chunk_number,
        dc.content,
        dc.metadata,
        1 - (dc.embedding <=> query_embedding) AS similarity
    FROM public.document_chunks dc
    INNER JOIN public.documents d
        ON d.id = dc.document_id
    WHERE dc.user_id = filter_user_id
      AND d.user_id = filter_user_id
      AND d.processing_status = 'completed'
      AND (
          filter_vehicle_models IS NULL
          OR cardinality(filter_vehicle_models) = 0
          OR EXISTS (
              SELECT 1
              FROM unnest(filter_vehicle_models) AS fm
              WHERE lower(dc.vehicle_model) = lower(fm)
                 OR lower(dc.vehicle_model) LIKE '%' || lower(fm) || '%'
          )
      )
      AND (
          filter_document_ids IS NULL
          OR cardinality(filter_document_ids) = 0
          OR dc.document_id = ANY(filter_document_ids)
      )
      AND (1 - (dc.embedding <=> query_embedding)) >= match_threshold
    ORDER BY dc.embedding <=> query_embedding ASC
    LIMIT GREATEST(1, LEAST(match_count, 50));
END;
$$;

-- Helper function to retrieve distinct available vehicle models for a user
CREATE OR REPLACE FUNCTION public.get_user_vehicle_models(
    target_user_id UUID DEFAULT auth.uid()
)
RETURNS TABLE (
    vehicle_model TEXT,
    document_count BIGINT,
    total_chunks BIGINT
)
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT
        d.vehicle_model,
        COUNT(DISTINCT d.id) AS document_count,
        COALESCE(SUM(d.chunk_count), 0) AS total_chunks
    FROM public.documents d
    WHERE d.user_id = target_user_id
      AND d.processing_status = 'completed'
    GROUP BY d.vehicle_model
    ORDER BY d.vehicle_model ASC;
$$;

-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Enable Thai full-text search support (if needed later)
-- Note: PostgreSQL doesn't have native Thai tokenizer
-- Will use simple text search initially, can add custom tokenizer in Phase 2

-- Verify
SELECT extname, extversion FROM pg_extension WHERE extname = 'vector';

-- Run against civicpulse_db as civicpulse_user (database owner).
-- Separate table: no changes to the existing users or complaints tables.
CREATE TABLE IF NOT EXISTS public.complaint_ai_snapshots (
    complaint_id UUID PRIMARY KEY,
    record_updated_at TIMESTAMPTZ NOT NULL,
    saved_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    result JSONB NOT NULL CHECK (jsonb_typeof(result) = 'object'),
    priority_score DOUBLE PRECISION CHECK (priority_score BETWEEN 0 AND 100),
    priority_level TEXT CHECK (priority_level IN ('low','medium','high','critical')),
    CHECK ((priority_score IS NULL) = (priority_level IS NULL))
);

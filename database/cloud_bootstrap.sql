-- Fresh-demo bootstrap for PostgreSQL 17. Contains structure only.
BEGIN;
SET LOCAL lock_timeout = '5s';

DO $guard$
BEGIN
    IF current_database() <> 'civicpulse_demo' THEN
        RAISE EXCEPTION 'Select the civicpulse_demo database before running this bootstrap.';
    END IF;
    IF to_regclass('public.users') IS NOT NULL OR to_regclass('public.complaints') IS NOT NULL
        OR to_regclass('public.complaint_ai_snapshots') IS NOT NULL
        OR to_regclass('public.complaint_notes') IS NOT NULL
        OR to_regclass('public.complaint_status_history') IS NOT NULL THEN
        RAISE EXCEPTION 'This bootstrap requires a fresh CivicPulse database.';
    END IF;
END;
$guard$;

CREATE TABLE public.users (
    user_id UUID PRIMARY KEY,
    full_name VARCHAR(150) NOT NULL,
    email VARCHAR(255) NOT NULL,
    password_hash TEXT NOT NULL,
    role VARCHAR(20) NOT NULL CHECK (role IN ('resident', 'officer')),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX idx_users_email_lower ON public.users (lower(email));

CREATE TABLE public.complaints (
    complaint_id UUID PRIMARY KEY,
    user_id UUID REFERENCES public.users(user_id),
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    category TEXT NOT NULL CHECK (category IN (
        'blocked_drain', 'flooding', 'pothole', 'illegal_dumping', 'streetlight_out', 'bad_odour'
    )),
    latitude DOUBLE PRECISION CHECK (latitude BETWEEN -90 AND 90),
    longitude DOUBLE PRECISION CHECK (longitude BETWEEN -180 AND 180),
    address TEXT,
    region TEXT CHECK (region IN ('island', 'mainland')),
    council TEXT CHECK (council IN ('MBPP', 'MBSP')),
    image_path TEXT,
    status TEXT NOT NULL DEFAULT 'submitted'
        CHECK (status IN ('submitted', 'under_review', 'in_progress', 'resolved', 'rejected')),
    data_origin TEXT NOT NULL DEFAULT 'resident_submission'
        CHECK (data_origin IN ('synthetic', 'nyc311', 'resident_submission', 'municipal_record')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    resolved_at TIMESTAMPTZ
);

CREATE INDEX idx_complaints_user_created ON public.complaints (user_id, created_at DESC);
CREATE INDEX idx_complaints_created_at ON public.complaints (created_at);
CREATE INDEX idx_complaints_category ON public.complaints (category);
CREATE INDEX idx_complaints_status ON public.complaints (status);

CREATE TABLE public.complaint_ai_snapshots (
    complaint_id UUID PRIMARY KEY REFERENCES public.complaints(complaint_id) ON DELETE CASCADE,
    record_updated_at TIMESTAMPTZ NOT NULL,
    saved_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    result JSONB NOT NULL CHECK (jsonb_typeof(result) = 'object'),
    priority_score DOUBLE PRECISION CHECK (priority_score BETWEEN 0 AND 100),
    priority_level TEXT CHECK (priority_level IN ('low', 'medium', 'high', 'critical')),
    CHECK ((priority_score IS NULL) = (priority_level IS NULL))
);

CREATE TABLE public.complaint_notes (
    note_id UUID PRIMARY KEY,
    complaint_id UUID NOT NULL REFERENCES public.complaints(complaint_id) ON DELETE CASCADE,
    officer_id UUID NOT NULL REFERENCES public.users(user_id),
    note_text TEXT NOT NULL CHECK (char_length(note_text) BETWEEN 1 AND 4000 AND note_text ~ '[^[:space:]]'),
    created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp()
);

CREATE INDEX idx_complaint_notes_complaint_created ON public.complaint_notes (complaint_id, created_at, note_id);
CREATE INDEX idx_complaint_notes_officer ON public.complaint_notes (officer_id);

CREATE TABLE public.complaint_status_history (
    history_id UUID PRIMARY KEY,
    complaint_id UUID NOT NULL REFERENCES public.complaints(complaint_id) ON DELETE CASCADE,
    previous_status TEXT NOT NULL CHECK (previous_status IN ('submitted', 'under_review', 'in_progress', 'resolved', 'rejected')),
    new_status TEXT NOT NULL CHECK (new_status IN ('submitted', 'under_review', 'in_progress', 'resolved', 'rejected')),
    changed_by UUID NOT NULL REFERENCES public.users(user_id),
    changed_at TIMESTAMPTZ NOT NULL,
    CHECK (previous_status <> new_status)
);

CREATE INDEX idx_complaint_status_history_complaint_changed ON public.complaint_status_history (complaint_id, changed_at, history_id);
CREATE INDEX idx_complaint_status_history_actor ON public.complaint_status_history (changed_by);

COMMIT;

-- Read-only Phase 6 compatibility checks. Output contains schema metadata and booleans only.
BEGIN READ ONLY;
SET LOCAL statement_timeout = '30s';

SELECT current_database() AS database_name, current_user AS database_role;

WITH required(table_name, column_name, type_name) AS (
    VALUES
        ('complaints', 'complaint_id', 'uuid'),
        ('complaints', 'user_id', 'uuid'),
        ('complaints', 'updated_at', 'timestamptz'),
        ('complaints', 'resolved_at', 'timestamptz'),
        ('users', 'user_id', 'uuid'),
        ('users', 'full_name', 'text')
)
SELECT r.table_name, r.column_name, c.udt_name AS actual_type,
       COALESCE(c.udt_name = r.type_name OR
           (r.table_name = 'users' AND r.column_name = 'full_name' AND c.udt_name = 'varchar'), FALSE) AS compatible
FROM required r
LEFT JOIN information_schema.columns c
  ON c.table_schema = 'public' AND c.table_name = r.table_name AND c.column_name = r.column_name
ORDER BY r.table_name, r.column_name;

SELECT table_name, column_name, udt_name AS status_type
FROM information_schema.columns
WHERE table_schema = 'public' AND table_name = 'complaints' AND column_name = 'status';

SELECT e.enumlabel AS allowed_enum_status
FROM pg_attribute a
JOIN pg_enum e ON e.enumtypid = a.atttypid
WHERE a.attrelid = 'public.complaints'::regclass AND a.attname = 'status'
ORDER BY e.enumsortorder;

SELECT pg_get_constraintdef(k.oid) AS status_check_definition
FROM pg_constraint k
JOIN pg_attribute a ON a.attrelid = k.conrelid AND a.attnum = ANY(k.conkey)
WHERE k.conrelid = 'public.complaints'::regclass AND k.contype = 'c' AND a.attname = 'status';

SELECT c.relname AS referenced_table, pg_get_constraintdef(k.oid) AS key_definition
FROM pg_constraint k
JOIN pg_class c ON c.oid = k.conrelid
WHERE k.conrelid IN ('public.complaints'::regclass, 'public.users'::regclass)
  AND k.contype IN ('p', 'u')
ORDER BY referenced_table, key_definition;

SELECT NOT EXISTS (
    SELECT 1 FROM public.complaints
    WHERE status IS NULL OR status::text NOT IN ('submitted', 'under_review', 'in_progress', 'resolved', 'rejected')
) AS existing_statuses_compatible;

SELECT to_regclass('public.complaint_notes') AS existing_notes_table,
       to_regclass('public.complaint_status_history') AS existing_history_table;

ROLLBACK;

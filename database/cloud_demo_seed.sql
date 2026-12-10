-- Optional fictional reports for a fresh cloud demo, after the resident registers.
-- Run only after deployment and seed approval. No accounts or images are imported.
BEGIN;

DO $guard$
BEGIN
    IF current_database() <> 'civicpulse_demo' THEN
        RAISE EXCEPTION 'Select civicpulse_demo before seeding fictional complaints.';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM public.users
        WHERE lower(email) = 'resident@demo.example' AND role = 'resident' AND is_active) THEN
        RAISE EXCEPTION 'Register the fictional resident at resident@demo.example first.';
    END IF;
END;
$guard$;

INSERT INTO public.complaints (
    complaint_id, user_id, title, description, category, region, council,
    latitude, longitude, data_origin, created_at, updated_at
)
SELECT seed.id::uuid, u.user_id, '[DEMO] ' || seed.title, seed.description, seed.category,
    seed.region, seed.council, seed.lat, seed.lon, 'resident_submission',
    CURRENT_TIMESTAMP - make_interval(days => seed.age), CURRENT_TIMESTAMP - make_interval(days => seed.age)
FROM public.users AS u
CROSS JOIN (VALUES
    ('c41d0d63-75ea-4a95-8a81-400000000001', 'School crossing drain blocked',
     'Leaves cover a drain grate near a school crossing.', 'blocked_drain', 'island', 'MBPP', 5.4144, 100.3306, 3),
    ('c41d0d63-75ea-4a95-8a81-400000000002', 'Water pooling at a market entrance',
     'Water is pooling at the pedestrian entrance after rain.', 'flooding', 'island', 'MBPP', 5.4146, 100.3307, 2),
    ('c41d0d63-75ea-4a95-8a81-400000000003', 'Debris blocking an inlet',
     'Food wrappers and leaves block a grate along the service lane.', 'blocked_drain', 'island', 'MBPP', 5.4147, 100.3308, 1),
    ('c41d0d63-75ea-4a95-8a81-400000000004', 'Pothole near a bus bay',
     'A pothole fills with water and makes the bus approach uneven.', 'pothole', 'mainland', 'MBSP', 5.3976, 100.3924, 4),
    ('c41d0d63-75ea-4a95-8a81-400000000005', 'Waste beside a service lane',
     'Discarded furniture partly blocks access to a collection point.', 'illegal_dumping', 'mainland', 'MBSP', 5.3805, 100.4071, 6),
    ('c41d0d63-75ea-4a95-8a81-400000000006', 'Streetlight out by a crossing',
     'A lamp beside the crossing has stayed dark for three evenings.', 'streetlight_out', 'island', 'MBPP', 5.3731, 100.3104, 8),
    ('c41d0d63-75ea-4a95-8a81-400000000007', 'Odour near a drainage outlet',
     'A sewage-like smell persists near the outlet in warm weather.', 'bad_odour', 'mainland', 'MBSP', 5.3781, 100.4113, 3)
) AS seed(id, title, description, category, region, council, lat, lon, age)
WHERE lower(u.email) = 'resident@demo.example' AND u.role = 'resident' AND u.is_active
ON CONFLICT (complaint_id) DO NOTHING;

COMMIT;

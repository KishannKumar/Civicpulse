-- Initial PostgreSQL reference only. Bala: implement migrations and integration.
CREATE TABLE IF NOT EXISTS complaints (
 complaint_id TEXT PRIMARY KEY,
 description TEXT NOT NULL,
 category TEXT NOT NULL CHECK (category IN ('blocked_drain','flooding','pothole','illegal_dumping','streetlight_out','bad_odour')),
 latitude DOUBLE PRECISION NOT NULL CHECK(latitude BETWEEN -90 AND 90),
 longitude DOUBLE PRECISION NOT NULL CHECK(longitude BETWEEN -180 AND 180),
 created_at TIMESTAMPTZ NOT NULL,
 status TEXT NOT NULL CHECK(status IN ('submitted','resolved')),
 resolved_at TIMESTAMPTZ,
 data_origin TEXT NOT NULL CHECK(data_origin IN ('synthetic','nyc311','resident_submission'))
);

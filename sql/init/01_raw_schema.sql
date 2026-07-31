-- Landing zone for raw TfL API responses. Schema-on-read via JSONB;
-- dbt staging models are responsible for typing/flattening.
CREATE SCHEMA IF NOT EXISTS raw;

CREATE TABLE IF NOT EXISTS raw.tfl_arrivals (
    id BIGSERIAL PRIMARY KEY,
    stop_point_id TEXT NOT NULL,
    payload JSONB NOT NULL,
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS raw.tfl_line_status (
    id BIGSERIAL PRIMARY KEY,
    line_id TEXT NOT NULL,
    payload JSONB NOT NULL,
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_tfl_arrivals_ingested_at ON raw.tfl_arrivals (ingested_at);
CREATE INDEX IF NOT EXISTS idx_tfl_arrivals_stop_point ON raw.tfl_arrivals (stop_point_id);
CREATE INDEX IF NOT EXISTS idx_tfl_line_status_ingested_at ON raw.tfl_line_status (ingested_at);
CREATE INDEX IF NOT EXISTS idx_tfl_line_status_line ON raw.tfl_line_status (line_id);

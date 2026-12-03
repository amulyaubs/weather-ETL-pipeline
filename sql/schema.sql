-- Schema for the weather ETL project (PostgreSQL)
CREATE TABLE IF NOT EXISTS cities (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(100) NOT NULL UNIQUE,
    country     VARCHAR(100) NOT NULL,
    latitude    DOUBLE PRECISION NOT NULL,
    longitude   DOUBLE PRECISION NOT NULL
);

CREATE TABLE IF NOT EXISTS weather_readings (
    id               BIGSERIAL PRIMARY KEY,
    city_id          INTEGER NOT NULL REFERENCES cities(id) ON DELETE CASCADE,
    observed_at      TIMESTAMP NOT NULL,
    temperature_c    DOUBLE PRECISION,
    humidity_pct     DOUBLE PRECISION,
    precipitation_mm DOUBLE PRECISION,
    wind_speed_kmh   DOUBLE PRECISION,
    CONSTRAINT uq_city_observed UNIQUE (city_id, observed_at)
);

-- Speeds up "readings for a city in a time range" queries
CREATE INDEX IF NOT EXISTS ix_readings_city_time
    ON weather_readings (city_id, observed_at);

CREATE TABLE IF NOT EXISTS etl_runs (
    id              SERIAL PRIMARY KEY,
    started_at      TIMESTAMP NOT NULL,
    finished_at     TIMESTAMP,
    status          VARCHAR(20) NOT NULL DEFAULT 'running',
    rows_extracted  INTEGER NOT NULL DEFAULT 0,
    rows_loaded     INTEGER NOT NULL DEFAULT 0,
    error           TEXT
);

-- Canonical PostgreSQL + PostGIS Schema for Heuro Land & Knowledge Graph Challenge
-- Requires PostgreSQL 15+ and PostGIS 3+

CREATE EXTENSION IF NOT EXISTS postgis;

-- 1. Data Sources
CREATE TABLE IF NOT EXISTS data_sources (
    source_name VARCHAR(100) PRIMARY KEY,
    source_url TEXT NOT NULL,
    description TEXT,
    last_status VARCHAR(32) NOT NULL,
    last_accessed_at TIMESTAMPTZ
);

-- 2. Extraction Runs
CREATE TABLE IF NOT EXISTS extraction_runs (
    extraction_run_id VARCHAR(64) PRIMARY KEY,
    source_name VARCHAR(100) NOT NULL REFERENCES data_sources(source_name),
    started_at TIMESTAMPTZ NOT NULL,
    status VARCHAR(32) NOT NULL,
    raw_file_path TEXT,
    sha256 VARCHAR(64),
    record_count INTEGER,
    notes TEXT
);

-- 3. States
CREATE TABLE IF NOT EXISTS states (
    state_code VARCHAR(10) PRIMARY KEY,
    state_name VARCHAR(150) NOT NULL
);

-- 4. Districts
CREATE TABLE IF NOT EXISTS districts (
    district_code VARCHAR(10) PRIMARY KEY,
    district_name VARCHAR(150) NOT NULL,
    state_code VARCHAR(10) NOT NULL REFERENCES states(state_code)
);

-- 5. Tehsils
CREATE TABLE IF NOT EXISTS tehsils (
    tehsil_code VARCHAR(16) PRIMARY KEY,
    tehsil_name VARCHAR(150) NOT NULL,
    district_code VARCHAR(10) NOT NULL REFERENCES districts(district_code)
);

-- 6. Villages
CREATE TABLE IF NOT EXISTS villages (
    village_code VARCHAR(20) PRIMARY KEY,
    village_name_canonical VARCHAR(150) NOT NULL,
    village_name_original VARCHAR(150),
    village_name_devanagari VARCHAR(150),
    tehsil_code VARCHAR(16) NOT NULL REFERENCES tehsils(tehsil_code),
    latitude DOUBLE PRECISION NOT NULL,
    longitude DOUBLE PRECISION NOT NULL,
    recorded_area_hectares DOUBLE PRECISION,
    recorded_area_sqm DOUBLE PRECISION,
    centroid_geom geometry(Point, 4326)
);

-- 7. Parcels
CREATE TABLE IF NOT EXISTS parcels (
    parcel_id VARCHAR(64) PRIMARY KEY,
    village_code VARCHAR(20) NOT NULL REFERENCES villages(village_code),
    khasra_no_original VARCHAR(64),
    khasra_no_normalized VARCHAR(64) NOT NULL,
    khata_no VARCHAR(64),
    original_area DOUBLE PRECISION,
    original_unit VARCHAR(32),
    area_hectares DOUBLE PRECISION,
    area_sqm DOUBLE PRECISION,
    conversion_method TEXT,
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    geometry_source_type VARCHAR(64) NOT NULL,
    verification_status VARCHAR(32) NOT NULL,
    source_name VARCHAR(100) REFERENCES data_sources(source_name),
    notes TEXT,
    geom geometry(Geometry, 4326)
);

-- 8. Owners
CREATE TABLE IF NOT EXISTS owners (
    owner_id VARCHAR(64) PRIMARY KEY,
    owner_name_original TEXT NOT NULL,
    owner_name_script TEXT,
    owner_name_normalized TEXT NOT NULL,
    owner_type VARCHAR(64) DEFAULT 'UNKNOWN',
    source_name VARCHAR(100) REFERENCES data_sources(source_name),
    verification_status VARCHAR(32) NOT NULL
);

-- 9. Parcel <-> Owners (Many-to-Many)
CREATE TABLE IF NOT EXISTS parcel_owners (
    parcel_id VARCHAR(64) NOT NULL REFERENCES parcels(parcel_id) ON DELETE CASCADE,
    owner_id VARCHAR(64) NOT NULL REFERENCES owners(owner_id) ON DELETE CASCADE,
    PRIMARY KEY (parcel_id, owner_id)
);

-- 10. Infrastructure
CREATE TABLE IF NOT EXISTS infrastructure (
    asset_id VARCHAR(64) PRIMARY KEY,
    osm_id VARCHAR(64) NOT NULL,
    asset_name TEXT NOT NULL,
    alt_name TEXT,
    asset_type VARCHAR(64) NOT NULL,
    osm_tags JSONB,
    latitude DOUBLE PRECISION NOT NULL,
    longitude DOUBLE PRECISION NOT NULL,
    distance_meters DOUBLE PRECISION,
    distance_method TEXT,
    source_name VARCHAR(100) REFERENCES data_sources(source_name),
    verification_status VARCHAR(32) NOT NULL,
    geom geometry(Point, 4326)
);

-- 11. Climate Observations (NASA POWER)
CREATE TABLE IF NOT EXISTS climate_observations (
    observation_id VARCHAR(64) PRIMARY KEY,
    parcel_id VARCHAR(64) NOT NULL REFERENCES parcels(parcel_id) ON DELETE CASCADE,
    observation_date DATE NOT NULL,
    temp_c DOUBLE PRECISION,
    precip_mm DOUBLE PRECISION,
    solar_kwh_m2 DOUBLE PRECISION,
    temp_c_raw DOUBLE PRECISION,
    precip_mm_raw DOUBLE PRECISION,
    solar_kwh_m2_raw DOUBLE PRECISION,
    source_name VARCHAR(100) REFERENCES data_sources(source_name),
    verification_status VARCHAR(32) NOT NULL,
    UNIQUE (parcel_id, observation_date)
);

-- 12. Satellite / Earth Observations (NASA AppEEARS / GIBS)
CREATE TABLE IF NOT EXISTS satellite_observations (
    eo_id VARCHAR(64) PRIMARY KEY,
    parcel_id VARCHAR(64) NOT NULL REFERENCES parcels(parcel_id) ON DELETE CASCADE,
    observation_period VARCHAR(64) NOT NULL,
    ndvi_value DOUBLE PRECISION,
    land_cover_class TEXT,
    elevation_m DOUBLE PRECISION,
    gibs_tile_reference_url TEXT,
    source_name VARCHAR(100) REFERENCES data_sources(source_name),
    verification_status VARCHAR(32) NOT NULL,
    notes TEXT
);

-- 13. Provenance & Data Lineage
CREATE TABLE IF NOT EXISTS provenance (
    provenance_id VARCHAR(64) PRIMARY KEY,
    entity_type VARCHAR(64) NOT NULL,
    entity_id VARCHAR(128) NOT NULL,
    field_name VARCHAR(128) NOT NULL,
    source_name VARCHAR(100) NOT NULL,
    source_url TEXT NOT NULL,
    access_date TIMESTAMPTZ NOT NULL,
    source_record_id VARCHAR(128),
    original_value TEXT,
    normalized_value TEXT,
    transformation_rule TEXT NOT NULL,
    extraction_run_id VARCHAR(64) NOT NULL,
    verification_status VARCHAR(32) NOT NULL
);

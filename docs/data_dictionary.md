# Data Dictionary — Canonical Database Schema

All tables are defined in [schema.sql](file:///C:/Users/subha/.gemini/antigravity/scratch/HeuroChallenge/sql/schema.sql) and mirrored in [models.py](file:///C:/Users/subha/.gemini/antigravity/scratch/HeuroChallenge/src/heuro/database/models.py).

## 1. `states`
| Column | Type | Key | Nullable | Meaning |
|---|---|---|---|---|
| `state_code` | VARCHAR(10) | PK | NO | Official 2-digit Indian state code (`09`) |
| `state_name` | VARCHAR(150) | | NO | State name (`Uttar Pradesh`) |

## 2. `districts`
| Column | Type | Key | Nullable | Meaning |
|---|---|---|---|---|
| `district_code` | VARCHAR(10) | PK | NO | Official district code (`138`) |
| `district_name` | VARCHAR(150) | | NO | District name (`Meerut`) |
| `state_code` | VARCHAR(10) | FK -> `states.state_code` | NO | Parent state |

## 3. `tehsils`
| Column | Type | Key | Nullable | Meaning |
|---|---|---|---|---|
| `tehsil_code` | VARCHAR(16) | PK | NO | Official tehsil code (`00732`) |
| `tehsil_name` | VARCHAR(150) | | NO | Tehsil name (`Sardhana`) |
| `district_code` | VARCHAR(10) | FK -> `districts.district_code` | NO | Parent district |

## 4. `villages`
| Column | Type | Key | Nullable | Meaning / Units |
|---|---|---|---|---|
| `village_code` | VARCHAR(20) | PK | NO | Official census/revenue village code (`118661`) |
| `village_name_canonical` | VARCHAR(150) | | NO | Standardized Latin name (`Mataur`) |
| `village_name_original` | VARCHAR(150) | | YES | Original source string |
| `village_name_devanagari` | VARCHAR(150) | | YES | Devanagari script (`मटौर`) |
| `tehsil_code` | VARCHAR(16) | FK -> `tehsils.tehsil_code` | NO | Parent tehsil |
| `latitude` | DOUBLE PRECISION | | NO | Village centroid latitude (WGS84, degrees) |
| `longitude` | DOUBLE PRECISION | | NO | Village centroid longitude (WGS84, degrees) |
| `recorded_area_hectares` | DOUBLE PRECISION | | YES | Total village area (hectares) |
| `recorded_area_sqm` | DOUBLE PRECISION | | YES | Total village area (square metres) |
| `centroid_geom` | geometry(Point, 4326) | GIST | YES | PostGIS point geometry |

## 5. `parcels`
| Column | Type | Key | Nullable | Meaning / Units |
|---|---|---|---|---|
| `parcel_id` | VARCHAR(64) | PK | NO | Composite key `<village_code>_<khasra_no_normalized>` |
| `village_code` | VARCHAR(20) | FK -> `villages.village_code` | NO | Parent village |
| `khasra_no_original` | VARCHAR(64) | | YES | Raw Khasra string |
| `khasra_no_normalized` | VARCHAR(64) | | NO | Normalized Khasra identifier |
| `khata_no` | VARCHAR(64) | | YES | Khata number |
| `original_area` | DOUBLE PRECISION | | YES | Recorded area in source unit |
| `original_unit` | VARCHAR(32) | | YES | Source unit |
| `area_hectares` | DOUBLE PRECISION | | YES | Canonical area (hectares) |
| `area_sqm` | DOUBLE PRECISION | | YES | Canonical area (square metres) |
| `conversion_method` | TEXT | | YES | Conversion rule applied |
| `latitude` | DOUBLE PRECISION | | YES | Representative latitude (WGS84) |
| `longitude` | DOUBLE PRECISION | | YES | Representative longitude (WGS84) |
| `geometry_source_type` | VARCHAR(64) | | NO | `VERIFIED_PARCEL_POLYGON` or `APPROXIMATE_VILLAGE_CENTROID` |
| `verification_status` | VARCHAR(32) | | NO | `VERIFIED`, `DERIVED`, `ESTIMATED`, `UNKNOWN`, `BLOCKED` |
| `source_name` | VARCHAR(100) | FK -> `data_sources` | YES | Upstream source |
| `notes` | TEXT | | YES | Limitations or notes |
| `geom` | geometry(Geometry, 4326) | GIST | YES | PostGIS parcel polygon or centroid point |

## 6. `owners` & 7. `parcel_owners`
- `owners`: `owner_id` (PK), `owner_name_original`, `owner_name_script`, `owner_name_normalized`, `owner_type`, `source_name` (FK), `verification_status`.
- `parcel_owners`: Composite PK (`parcel_id` FK, `owner_id` FK) modeling many-to-many ownership.

## 8. `infrastructure`
| Column | Type | Key | Nullable | Meaning / Units |
|---|---|---|---|---|
| `asset_id` | VARCHAR(64) | PK | NO | `OSM_<type>_<id>` |
| `osm_id` | VARCHAR(64) | | NO | `<type>/<id>` |
| `asset_name` | TEXT | | NO | Canonical asset name |
| `alt_name` | TEXT | | YES | Alternative/historical name (e.g., `NH-58`) |
| `asset_type` | VARCHAR(64) | | NO | `Road`, `RailwayStation`, `RailwayLine`, `WaterBody`, `Settlement` |
| `osm_tags` | JSONB / TEXT | | YES | Raw OSM tags |
| `latitude` | DOUBLE PRECISION | | NO | WGS84 latitude |
| `longitude` | DOUBLE PRECISION | | NO | WGS84 longitude |
| `distance_meters` | DOUBLE PRECISION | | YES | Distance from parcel/centroid (metres) |
| `distance_method` | TEXT | | YES | Calculation method description |
| `source_name` | VARCHAR(100) | FK -> `data_sources` | YES | `osm_overpass` |
| `verification_status` | VARCHAR(32) | | NO | Verification status |
| `geom` | geometry(Point, 4326) | GIST | YES | PostGIS point |

## 9. `climate_observations`
| Column | Type | Key | Nullable | Meaning / Units |
|---|---|---|---|---|
| `observation_id` | VARCHAR(64) | PK | NO | `CLIM_<parcel_id>_<YYYYMMDD>` |
| `parcel_id` | VARCHAR(64) | FK -> `parcels` | NO | Target parcel |
| `observation_date` | DATE / VARCHAR(16) | UNIQUE(parcel_id, observation_date) | NO | ISO date (`YYYY-MM-DD`) |
| `temp_c` | DOUBLE PRECISION | | YES | Daily 2m temperature (°C); NULL if sentinel `-999` |
| `precip_mm` | DOUBLE PRECISION | | YES | Daily corrected precipitation (mm/day) |
| `solar_kwh_m2` | DOUBLE PRECISION | | YES | All-sky surface shortwave irradiance (kW-hr/m²/day) |
| `temp_c_raw`, `precip_mm_raw`, `solar_kwh_m2_raw` | DOUBLE PRECISION | | YES | Untouched raw values |
| `source_name` | VARCHAR(100) | FK -> `data_sources` | YES | `nasa_power` |
| `verification_status` | VARCHAR(32) | | NO | `VERIFIED` |

## 10. `satellite_observations`, 11. `data_sources`, 12. `extraction_runs`, 13. `provenance`
- `satellite_observations`: `eo_id` (PK), `parcel_id` (FK), `observation_period`, `ndvi_value`, `land_cover_class`, `elevation_m`, `gibs_tile_reference_url`, `source_name` (FK), `verification_status`, `notes`.
- `data_sources`: `source_name` (PK), `source_url`, `description`, `last_status`, `last_accessed_at`.
- `extraction_runs`: `extraction_run_id` (PK), `source_name` (FK), `started_at`, `status`, `raw_file_path`, `sha256`, `record_count`, `notes`.
- `provenance`: `provenance_id` (PK), `entity_type`, `entity_id`, `field_name`, `source_name`, `source_url`, `access_date`, `source_record_id`, `original_value`, `normalized_value`, `transformation_rule`, `extraction_run_id`, `verification_status`.

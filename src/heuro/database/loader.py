"""Database initialization and idempotent loading from processed datasets."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from heuro.config.settings import Settings
from heuro.database.connection import DatabaseConnection, get_database_connection
from heuro.database.models import (
    Base,
    ClimateObservation,
    DataSource,
    District,
    ExtractionRun,
    Infrastructure,
    Owner,
    Parcel,
    ParcelOwner,
    Provenance,
    SatelliteObservation,
    State,
    Tehsil,
    Village,
)

logger = logging.getLogger(__name__)


def init_database(settings: Settings) -> DatabaseConnection:
    """Create tables (and PostGIS geometry columns if on PostgreSQL)."""
    db = get_database_connection(settings)
    Base.metadata.create_all(db.engine)
    if db.dialect == "postgresql" and db.is_postgis_enabled:
        with db.engine.connect() as conn:
            conn.execute(text("ALTER TABLE villages ADD COLUMN IF NOT EXISTS centroid_geom geometry(Point, 4326)"))
            conn.execute(text("ALTER TABLE parcels ADD COLUMN IF NOT EXISTS geom geometry(Geometry, 4326)"))
            conn.execute(text("ALTER TABLE infrastructure ADD COLUMN IF NOT EXISTS geom geometry(Point, 4326)"))
            conn.commit()
    logger.info("Database initialized: %s", db.connection_note)
    return db


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def load_processed_to_db(settings: Settings) -> dict[str, Any]:
    """Load processed JSON artifacts into the canonical database."""
    db = init_database(settings)
    proc = settings.data_processed_dir

    admin = _read_json(proc / "administrative" / "administrative_hierarchy.json", {})
    parcels = _read_json(proc / "parcels" / "parcels.json", [])
    owners = _read_json(proc / "owners" / "owners.json", [])
    parcel_owners = _read_json(proc / "owners" / "parcel_owners.json", [])
    infra = _read_json(proc / "infrastructure" / "infrastructure.json", [])
    climate = _read_json(proc / "climate" / "climate_observations.json", [])
    eo_list = _read_json(proc / "earth_observation" / "earth_observations.json", [])
    prov_rows = _read_json(proc / "provenance.json", [])
    manifest = _read_json(settings.data_raw_dir / "acquisition_manifest.json", {"entries": []})

    counts: dict[str, int] = {}
    with Session(db.engine) as session:
        # 1. Data sources & extraction runs from manifest
        known_sources = {
            "up_bhulekh": "https://upbhulekh.gov.in/",
            "up_bhunaksha": "https://upbhunaksha.gov.in/",
            "up_geodashboard": "https://upbhulekh.gov.in/GeoDashboard/public_report?distCode=138&tehsilCode=00732",
            "nasa_power": "https://power.larc.nasa.gov/api/temporal/daily/point",
            "nasa_appeears_gibs": "https://appeears.earthdatacloud.nasa.gov/api/product",
            "osm_overpass": "https://overpass-api.de/api/interpreter",
        }
        for sname, surl in known_sources.items():
            session.merge(
                DataSource(
                    source_name=sname,
                    source_url=surl,
                    description=f"Official source connector: {sname}",
                    last_status="CONFIGURED",
                )
            )

        for entry in manifest.get("entries", []):
            sname = entry.get("source_name", "unknown")
            session.merge(
                DataSource(
                    source_name=sname,
                    source_url=entry.get("source_url", ""),
                    last_status=entry.get("status", "UNKNOWN"),
                    last_accessed_at=entry.get("timestamp"),
                )
            )
            session.merge(
                ExtractionRun(
                    extraction_run_id=entry.get("extraction_run_id", ""),
                    source_name=sname,
                    started_at=entry.get("timestamp", ""),
                    status=entry.get("status", "UNKNOWN"),
                    raw_file_path=entry.get("filename"),
                    sha256=entry.get("sha256"),
                    record_count=entry.get("record_count"),
                    notes=entry.get("notes"),
                )
            )

        # 2. Administrative hierarchy
        if admin:
            st = admin["state"]
            di = admin["district"]
            te = admin["tehsil"]
            vi = admin["village"]
            session.merge(State(**st))
            session.merge(District(**di))
            session.merge(Tehsil(**te))
            session.merge(Village(**vi))
            counts["villages"] = 1

        # 3. Parcels
        for p in parcels:
            session.merge(
                Parcel(
                    parcel_id=p["parcel_id"],
                    village_code=p["village_code"],
                    khasra_no_original=p.get("khasra_no_original"),
                    khasra_no_normalized=p["khasra_no_normalized"],
                    khata_no=p.get("khata_no"),
                    original_area=p.get("original_area"),
                    original_unit=p.get("original_unit"),
                    area_hectares=p.get("area_hectares"),
                    area_sqm=p.get("area_sqm"),
                    conversion_method=p.get("conversion_method"),
                    latitude=p.get("latitude"),
                    longitude=p.get("longitude"),
                    geometry_wkt=p.get("geometry_wkt"),
                    geometry_source_type=p["geometry_source_type"],
                    verification_status=p["verification_status"],
                    source_name=p.get("source_name"),
                    notes=p.get("notes"),
                )
            )
        counts["parcels"] = len(parcels)

        # 4. Owners & Parcel-Owner links
        for o in owners:
            session.merge(
                Owner(
                    owner_id=o["owner_id"],
                    owner_name_original=o["owner_name_original"],
                    owner_name_script=o.get("owner_name_script"),
                    owner_name_normalized=o["owner_name_normalized"],
                    owner_type=o.get("owner_type", "UNKNOWN"),
                    source_name=o.get("source_name"),
                    verification_status=o["verification_status"],
                )
            )
        for link in parcel_owners:
            session.merge(ParcelOwner(parcel_id=link["parcel_id"], owner_id=link["owner_id"]))
        counts["owners"] = len(owners)

        # 5. Infrastructure
        for item in infra:
            session.merge(
                Infrastructure(
                    asset_id=item["asset_id"],
                    osm_id=item["osm_id"],
                    asset_name=item["asset_name"],
                    alt_name=item.get("alt_name"),
                    asset_type=item["asset_type"],
                    osm_tags=item.get("osm_tags"),
                    latitude=item["latitude"],
                    longitude=item["longitude"],
                    distance_meters=item.get("distance_meters"),
                    distance_method=item.get("distance_method"),
                    source_name=item.get("source_name"),
                    verification_status=item["verification_status"],
                )
            )
        counts["infrastructure"] = len(infra)

        # 6. Climate observations
        for c in climate:
            session.merge(
                ClimateObservation(
                    observation_id=c["observation_id"],
                    parcel_id=c["parcel_id"],
                    observation_date=c["observation_date"],
                    temp_c=c.get("temp_c"),
                    precip_mm=c.get("precip_mm"),
                    solar_kwh_m2=c.get("solar_kwh_m2"),
                    temp_c_raw=c.get("temp_c_raw"),
                    precip_mm_raw=c.get("precip_mm_raw"),
                    solar_kwh_m2_raw=c.get("solar_kwh_m2_raw"),
                    source_name=c.get("source_name"),
                    verification_status=c["verification_status"],
                )
            )
        counts["climate_observations"] = len(climate)

        # 7. Satellite observations
        for eo in eo_list:
            session.merge(
                SatelliteObservation(
                    eo_id=eo["eo_id"],
                    parcel_id=eo["parcel_id"],
                    observation_period=eo["observation_period"],
                    ndvi_value=eo.get("ndvi_value"),
                    land_cover_class=eo.get("land_cover_class"),
                    elevation_m=eo.get("elevation_m"),
                    gibs_tile_reference_url=eo.get("gibs_tile_reference_url"),
                    source_name=eo.get("source_name"),
                    verification_status=eo["verification_status"],
                    notes=eo.get("notes"),
                )
            )
        counts["satellite_observations"] = len(eo_list)

        # 8. Provenance
        for pr in prov_rows:
            session.merge(Provenance(**pr))
        counts["provenance"] = len(prov_rows)

        session.commit()

    # Populate PostGIS geometry columns if PostgreSQL + PostGIS is active
    if db.dialect == "postgresql" and db.is_postgis_enabled:
        with db.engine.connect() as conn:
            conn.execute(
                text(
                    "UPDATE villages SET centroid_geom = ST_SetSRID(ST_MakePoint(longitude, latitude), 4326) "
                    "WHERE centroid_geom IS NULL"
                )
            )
            conn.execute(
                text(
                    "UPDATE parcels SET geom = CASE "
                    "WHEN geometry_wkt IS NOT NULL THEN ST_GeomFromText(geometry_wkt, 4326) "
                    "ELSE ST_SetSRID(ST_MakePoint(longitude, latitude), 4326) END"
                )
            )
            conn.execute(
                text(
                    "UPDATE infrastructure SET geom = ST_SetSRID(ST_MakePoint(longitude, latitude), 4326) "
                    "WHERE geom IS NULL"
                )
            )
            conn.commit()

    return {"database_mode": db.connection_note, "dialect": db.dialect, "counts": counts}

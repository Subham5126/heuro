"""Question 5: NASA climate and Earth-observation metrics query."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from sqlalchemy.engine import Engine

from heuro.database.repository import fetch_climate_observations, fetch_parcel_with_admin, fetch_satellite_observations


def answer_question_5_observations(
    engine: Engine,
    khasra_no: str,
    climate_meta_path: Path | None = None,
) -> dict[str, Any]:
    parcel = fetch_parcel_with_admin(engine, khasra_no)
    if not parcel:
        return {
            "question": "What NASA climate and Earth-observation metrics are recorded for the parcel coordinates?",
            "khasra_no": khasra_no,
            "verification_status": "UNKNOWN",
        }

    pid = parcel["parcel_id"]
    climate_rows = fetch_climate_observations(engine, pid)
    eo_rows = fetch_satellite_observations(engine, pid)

    units_meta: dict[str, Any] = {}
    if climate_meta_path and climate_meta_path.exists():
        units_meta = json.loads(climate_meta_path.read_text(encoding="utf-8"))

    temps = [r["temp_c"] for r in climate_rows if r.get("temp_c") is not None]
    precips = [r["precip_mm"] for r in climate_rows if r.get("precip_mm") is not None]
    solars = [r["solar_kwh_m2"] for r in climate_rows if r.get("solar_kwh_m2") is not None]

    return {
        "question": "What NASA climate and Earth-observation metrics are recorded for the parcel coordinates?",
        "parcel_id": pid,
        "coordinates": {"latitude": parcel.get("latitude"), "longitude": parcel.get("longitude")},
        "climate": {
            "dataset_source": "NASA POWER Daily Point API",
            "observation_count": len(climate_rows),
            "date_range": {
                "start": climate_rows[0]["observation_date"] if climate_rows else None,
                "end": climate_rows[-1]["observation_date"] if climate_rows else None,
            },
            "units": units_meta,
            "summary_stats": {
                "temp_c_mean": round(sum(temps) / len(temps), 2) if temps else None,
                "temp_c_min": min(temps) if temps else None,
                "temp_c_max": max(temps) if temps else None,
                "precip_mm_total": round(sum(precips), 2) if precips else None,
                "solar_kwh_m2_mean": round(sum(solars) / len(solars), 2) if solars else None,
            },
            "daily_observations": [
                {
                    "observation_date": r["observation_date"],
                    "temp_c": r["temp_c"],
                    "precip_mm": r["precip_mm"],
                    "solar_kwh_m2": r["solar_kwh_m2"],
                    "verification_status": r["verification_status"],
                }
                for r in climate_rows
            ],
            "missing_data_status": (
                "NONE_IN_BASELINE" if len(temps) == len(climate_rows) and climate_rows else "UNKNOWN_OR_EMPTY"
            ),
        },
        "earth_observation": [
            {
                "eo_id": eo["eo_id"],
                "observation_period": eo["observation_period"],
                "ndvi_value": eo["ndvi_value"],
                "land_cover_class": eo["land_cover_class"],
                "elevation_m": eo["elevation_m"],
                "gibs_tile_reference_url": eo.get("gibs_tile_reference_url"),
                "dataset_source": eo.get("source_name"),
                "verification_status": eo["verification_status"],
                "notes": eo.get("notes"),
            }
            for eo in eo_rows
        ],
    }

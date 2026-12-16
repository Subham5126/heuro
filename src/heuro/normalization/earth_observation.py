"""NASA AppEEARS / GIBS Earth-observation normalization without fabricating NDVI or land cover."""

from __future__ import annotations

import json
from typing import Any

from heuro.config.settings import Settings
from heuro.provenance.tracker import ProvenanceRecord, VerificationStatus, utc_now_iso


def normalize_earth_observation(
    settings: Settings,
    extraction_run_id: str,
) -> tuple[list[dict[str, Any]], list[ProvenanceRecord]]:
    """Normalize AppEEARS product metadata and GIBS reference; keep NDVI/land cover UNKNOWN if unauthenticated."""
    now = utc_now_iso()
    prov: list[ProvenanceRecord] = []

    raw_file = settings.data_raw_dir / "nasa_appeears" / "appeears_products_and_gibs_ref.json"
    village_code = str(settings.study_area["village"]["code"])
    parcel_id = f"{village_code}_{settings.target_khasra}"

    if not raw_file.exists():
        return [], prov

    payload = json.loads(raw_file.read_text(encoding="utf-8"))
    gibs_ref = payload.get("gibs_true_color_tile_reference")
    products = payload.get("relevant_products", [])

    obs_id = f"EO_{parcel_id}_{settings.climate_start_date}_{settings.climate_end_date}"
    record = {
        "eo_id": obs_id,
        "parcel_id": parcel_id,
        "observation_period": f"{settings.climate_start_date} to {settings.climate_end_date}",
        "ndvi_value": None,
        "land_cover_class": None,
        "elevation_m": None,
        "gibs_tile_reference_url": gibs_ref,
        "available_appeears_products": [p.get("ProductAndVersion") for p in products],
        "source_name": "nasa_appeears_gibs",
        "source_url": payload.get("appeears_catalog_url", "https://appeears.earthdatacloud.nasa.gov/"),
        "verification_status": VerificationStatus.BLOCKED.value,
        "notes": (
            "GIBS true-color WMTS tile URL recorded as visual imagery reference only. "
            "Parcel-level NDVI, land cover, and elevation require authenticated NASA Earthdata "
            "AppEEARS extraction and are NOT fabricated."
        ),
    }

    prov.append(
        ProvenanceRecord(
            entity_type="SatelliteObservation",
            entity_id=obs_id,
            field_name="ndvi_value,land_cover_class",
            source_name="nasa_appeears_gibs",
            source_url=record["source_url"],
            access_date=now,
            source_record_id=obs_id,
            original_value=f"catalog_products={len(products)}",
            normalized_value=None,
            transformation_rule="require_authenticated_appeears_task_never_fabricate_ndvi",
            extraction_run_id=extraction_run_id,
            verification_status=VerificationStatus.BLOCKED,
        )
    )

    return [record], prov

"""NASA AppEEARS & GIBS Earth-observation metadata and reference connector."""

from __future__ import annotations

import json
import logging

from heuro.config.settings import Settings
from heuro.extraction import fetch_with_retries, record_manifest, save_raw_bytes
from heuro.provenance.manifest import AcquisitionEntry, AcquisitionManifest

logger = logging.getLogger(__name__)

APPEEARS_PRODUCTS_URL = "https://appeears.earthdatacloud.nasa.gov/api/product"
GIBS_CAPABILITIES_URL = (
    "https://gibs.earthdata.nasa.gov/wmts/epsg4326/best/1.0.0/WMTSCapabilities.xml"
)


def acquire_nasa_appeears(settings: Settings, manifest: AcquisitionManifest) -> AcquisitionEntry:
    """Query public AppEEARS product catalog & build GIBS reference; never fabricate NDVI."""
    out_file = settings.data_raw_dir / "nasa_appeears" / "appeears_products_and_gibs_ref.json"
    notes_list: list[str] = []
    products_summary: list[dict[str, str]] = []
    http_status: int | None = None

    try:
        resp = fetch_with_retries(APPEEARS_PRODUCTS_URL, timeout=30, max_retries=2)
        http_status = resp.status_code
        all_products = resp.json()
        target_prefixes = ("MOD13Q1", "MYD13Q1", "SRTMGL1", "MCD12Q1", "HLSL30")
        for prod in all_products:
            pid = str(prod.get("ProductAndVersion", ""))
            if any(pid.startswith(p) for p in target_prefixes):
                products_summary.append(
                    {
                        "ProductAndVersion": pid,
                        "Description": str(prod.get("Description", "")),
                        "TemporalExtentStart": str(prod.get("TemporalExtentStart", "")),
                        "TemporalExtentEnd": str(prod.get("TemporalExtentEnd", "")),
                        "SpatialResolution": str(prod.get("Resolution", "")),
                    }
                )
        notes_list.append(f"Retrieved {len(all_products)} AppEEARS products ({len(products_summary)} relevant).")
    except Exception as exc:
        notes_list.append(f"AppEEARS product catalog query failed: {exc}")

    # GIBS tile reference URL (visual tile reference only, NOT parcel-level NDVI)
    gibs_tile_ref = (
        f"https://gibs.earthdata.nasa.gov/wmts/epsg4326/best/"
        f"MODIS_Terra_CorrectedReflectance_TrueColor/default/2026-10-15/250m/6/24/55.jpg"
    )

    has_auth = bool(settings.nasa_earthdata_token or (settings.nasa_earthdata_username and settings.nasa_earthdata_password))
    if not has_auth:
        notes_list.append(
            "NASA_EARTHDATA_TOKEN not configured; authenticated AppEEARS point/area extraction "
            "for parcel-level NDVI/land-cover/elevation was not executed. "
            "GIBS imagery reference recorded (not a validated NDVI dataset)."
        )
        status = "PARTIAL" if products_summary else "BLOCKED"
    else:
        notes_list.append(
            "Earthdata credentials detected; AppEEARS asynchronous task submission requires "
            "explicit job polling. Recorded catalog + GIBS reference."
        )
        status = "PARTIAL"

    payload = {
        "study_area": {
            "latitude": settings.village_lat,
            "longitude": settings.village_lon,
            "start_date": settings.climate_start_date,
            "end_date": settings.climate_end_date,
        },
        "appeears_catalog_url": APPEEARS_PRODUCTS_URL,
        "relevant_products": products_summary,
        "gibs_capabilities_url": GIBS_CAPABILITIES_URL,
        "gibs_true_color_tile_reference": gibs_tile_ref,
        "authenticated_extraction_executed": False,
        "notes": " ".join(notes_list),
    }

    raw_bytes = json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")
    saved_path, sha, _ = save_raw_bytes(out_file, raw_bytes, overwrite=True)

    return record_manifest(
        manifest,
        source_name="nasa_appeears_gibs",
        source_url=APPEEARS_PRODUCTS_URL,
        status=status,
        file_path=saved_path,
        sha256=sha,
        http_status=http_status,
        record_count=len(products_summary),
        notes=" ".join(notes_list),
    )

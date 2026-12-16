"""UP BhuNaksha connector and official GeoJSON import check."""

from __future__ import annotations

import logging

from heuro.config.settings import Settings
from heuro.extraction import fetch_with_retries, record_manifest, save_raw_bytes
from heuro.provenance.manifest import AcquisitionEntry, AcquisitionManifest, compute_sha256

logger = logging.getLogger(__name__)

UP_BHUNAKSHA_URL = "https://upbhunaksha.gov.in/"


def acquire_bhunaksha(settings: Settings, manifest: AcquisitionManifest) -> AcquisitionEntry:
    """Check UP BhuNaksha portal accessibility or load official GeoJSON export if present."""
    landing_file = settings.data_raw_dir / "bhunaksha" / "bhunaksha_landing.html"
    manual_geojson = settings.data_raw_dir / "bhunaksha" / "bhunaksha_official_export.geojson"

    if manual_geojson.exists():
        return record_manifest(
            manifest,
            source_name="up_bhunaksha",
            source_url=UP_BHUNAKSHA_URL,
            status="SUCCESS",
            file_path=manual_geojson,
            sha256=compute_sha256(manual_geojson),
            notes="Using user-supplied official UP BhuNaksha GeoJSON export.",
        )

    logger.info("Checking UP BhuNaksha public portal: %s", UP_BHUNAKSHA_URL)
    try:
        resp = fetch_with_retries(UP_BHUNAKSHA_URL, timeout=25, max_retries=2)
        saved_path, sha, _ = save_raw_bytes(landing_file, resp.content)
        return record_manifest(
            manifest,
            source_name="up_bhunaksha",
            source_url=UP_BHUNAKSHA_URL,
            status="BLOCKED",
            file_path=saved_path,
            sha256=sha,
            http_status=resp.status_code,
            notes=(
                "Portal landing page retrieved, but cadastral parcel polygon export requires "
                "interactive map/session selection (138 -> 00732 -> 118661). "
                "Supply official GeoJSON in data/raw/bhunaksha/bhunaksha_official_export.geojson "
                "using data/templates/bhunaksha_parcel_template.geojson."
            ),
        )
    except Exception as exc:
        logger.warning("UP BhuNaksha portal unreachable: %s", exc)
        return record_manifest(
            manifest,
            source_name="up_bhunaksha",
            source_url=UP_BHUNAKSHA_URL,
            status="BLOCKED",
            notes=f"Portal request failed ({exc}). Supply official GeoJSON in data/raw/bhunaksha/.",
        )

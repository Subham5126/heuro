"""NASA POWER daily agroclimatology API connector."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from heuro.config.settings import Settings
from heuro.extraction import fetch_with_retries, record_manifest, save_raw_bytes
from heuro.provenance.manifest import AcquisitionEntry, AcquisitionManifest

logger = logging.getLogger(__name__)

NASA_POWER_BASE_URL = "https://power.larc.nasa.gov/api/temporal/daily/point"


def build_nasa_power_url(settings: Settings) -> str:
    params = ",".join(settings.study_area["climate_baseline"]["parameters"])
    community = settings.study_area["climate_baseline"]["community"]
    lon = f"{settings.village_lon:.4f}"
    lat = f"{settings.village_lat:.4f}"
    return (
        f"{NASA_POWER_BASE_URL}"
        f"?parameters={params}"
        f"&community={community}"
        f"&longitude={lon}"
        f"&latitude={lat}"
        f"&start={settings.climate_start_date}"
        f"&end={settings.climate_end_date}"
        f"&format=JSON"
    )


def acquire_nasa_power(settings: Settings, manifest: AcquisitionManifest) -> AcquisitionEntry:
    url = build_nasa_power_url(settings)
    out_file = (
        settings.data_raw_dir
        / "nasa_power"
        / f"nasa_power_{settings.climate_start_date}_{settings.climate_end_date}.json"
    )
    logger.info("Acquiring NASA POWER data from %s", url)
    try:
        resp = fetch_with_retries(url, timeout=45, max_retries=3)
        payload = resp.json()
        if "properties" not in payload or "parameter" not in payload["properties"]:
            raise ValueError("NASA POWER response missing properties.parameter")

        params_dict = payload["properties"]["parameter"]
        first_param = next(iter(params_dict.values()), {})
        record_count = len(first_param) if isinstance(first_param, dict) else 0

        saved_path, sha, skipped = save_raw_bytes(out_file, resp.content)
        note = "Duplicate skipped (identical SHA-256)." if skipped else "Downloaded and validated JSON."
        return record_manifest(
            manifest,
            source_name="nasa_power",
            source_url=url,
            status="SUCCESS",
            file_path=saved_path,
            sha256=sha,
            http_status=resp.status_code,
            record_count=record_count,
            notes=note,
        )
    except Exception as exc:
        logger.error("NASA POWER acquisition failed: %s", exc)
        return record_manifest(
            manifest,
            source_name="nasa_power",
            source_url=url,
            status="FAILED",
            notes=str(exc),
        )

"""UP GeoDashboard public report connector."""

from __future__ import annotations

import logging

from heuro.config.settings import Settings
from heuro.extraction import fetch_with_retries, record_manifest, save_raw_bytes
from heuro.provenance.manifest import AcquisitionEntry, AcquisitionManifest

logger = logging.getLogger(__name__)


def build_geodashboard_url(settings: Settings) -> str:
    dist_code = settings.study_area["district"]["code"]
    tehsil_code = settings.study_area["tehsil"]["code"]
    return f"https://upbhulekh.gov.in/GeoDashboard/public_report?distCode={dist_code}&tehsilCode={tehsil_code}"


def acquire_geodashboard(settings: Settings, manifest: AcquisitionManifest) -> AcquisitionEntry:
    url = build_geodashboard_url(settings)
    dist_code = settings.study_area["district"]["code"]
    tehsil_code = settings.study_area["tehsil"]["code"]
    out_file = settings.data_raw_dir / "geodashboard" / f"public_report_{dist_code}_{tehsil_code}.html"

    logger.info("Fetching UP GeoDashboard public report: %s", url)
    try:
        resp = fetch_with_retries(url, timeout=30, max_retries=3)
        content_type = resp.headers.get("Content-Type", "")
        if "json" in content_type.lower():
            out_file = out_file.with_suffix(".json")
        saved_path, sha, skipped = save_raw_bytes(out_file, resp.content)
        note = (
            f"Saved GeoDashboard response ({content_type or 'unknown content-type'}). "
            + ("Duplicate skipped." if skipped else "")
        ).strip()
        return record_manifest(
            manifest,
            source_name="up_geodashboard",
            source_url=url,
            status="SUCCESS",
            file_path=saved_path,
            sha256=sha,
            http_status=resp.status_code,
            notes=note,
        )
    except Exception as exc:
        logger.warning("UP GeoDashboard acquisition failed/blocked: %s", exc)
        return record_manifest(
            manifest,
            source_name="up_geodashboard",
            source_url=url,
            status="BLOCKED",
            notes=f"Public endpoint could not be retrieved automatically: {exc}",
        )

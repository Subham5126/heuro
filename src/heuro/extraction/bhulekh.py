"""UP Bhulekh connector and official-record import check."""

from __future__ import annotations

import logging

from heuro.config.settings import Settings
from heuro.extraction import fetch_with_retries, record_manifest, save_raw_bytes
from heuro.provenance.manifest import AcquisitionEntry, AcquisitionManifest

logger = logging.getLogger(__name__)

UP_BHULEKH_URL = "https://upbhulekh.gov.in/"


def acquire_bhulekh(settings: Settings, manifest: AcquisitionManifest) -> AcquisitionEntry:
    """Check UP Bhulekh portal accessibility; never bypass CAPTCHA or session controls."""
    landing_file = settings.data_raw_dir / "bhulekh" / "bhulekh_landing.html"
    manual_import_json = settings.data_raw_dir / "bhulekh" / "bhulekh_official_export.json"
    manual_import_csv = settings.data_raw_dir / "bhulekh" / "bhulekh_official_export.csv"

    if manual_import_json.exists() or manual_import_csv.exists():
        found = manual_import_json if manual_import_json.exists() else manual_import_csv
        from heuro.provenance.manifest import compute_sha256

        return record_manifest(
            manifest,
            source_name="up_bhulekh",
            source_url=UP_BHULEKH_URL,
            status="SUCCESS",
            file_path=found,
            sha256=compute_sha256(found),
            notes="Using user-supplied official UP Bhulekh export file.",
        )

    logger.info("Checking UP Bhulekh public portal: %s", UP_BHULEKH_URL)
    try:
        resp = fetch_with_retries(UP_BHULEKH_URL, timeout=25, max_retries=2)
        saved_path, sha, _ = save_raw_bytes(landing_file, resp.content)
        html_lower = resp.text.lower()
        has_captcha_or_interactive = any(
            tok in html_lower for tok in ("captcha", "khatauni", "csrf", "select", "distcode")
        )
        note = (
            "Portal landing page retrieved, but Khatauni/Khasra lookup requires interactive "
            "session/CAPTCHA navigation (Meerut 138 -> Sardhana 00732 -> Mataur 118661). "
            "Automated CAPTCHA bypass is prohibited; use data/templates/bhulekh_export_template.csv "
            "to supply official records."
            if has_captcha_or_interactive
            else "Portal landing page retrieved; no direct unauthenticated Khasra JSON API exposed."
        )
        return record_manifest(
            manifest,
            source_name="up_bhulekh",
            source_url=UP_BHULEKH_URL,
            status="BLOCKED",
            file_path=saved_path,
            sha256=sha,
            http_status=resp.status_code,
            notes=note,
        )
    except Exception as exc:
        logger.warning("UP Bhulekh portal unreachable: %s", exc)
        return record_manifest(
            manifest,
            source_name="up_bhulekh",
            source_url=UP_BHULEKH_URL,
            status="BLOCKED",
            notes=f"Portal request failed ({exc}). Supply official export in data/raw/bhulekh/.",
        )

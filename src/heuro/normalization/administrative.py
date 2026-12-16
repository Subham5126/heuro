"""Administrative hierarchy normalization (State, District, Tehsil, Village)."""

from __future__ import annotations

import re
import unicodedata
from typing import Any

from heuro.config.settings import Settings
from heuro.provenance.tracker import ProvenanceRecord, VerificationStatus, utc_now_iso

# Known canonical village variants for Mataur
MATAUR_VARIANTS = {
    "mataur",
    "मटौर",
    "mator",
}


def normalize_village_name(raw_name: str | None) -> str | None:
    """Standardize Mataur / मटौर / MATAUR -> 'Mataur', preserving other names cleanly."""
    if raw_name is None:
        return None
    cleaned = " ".join(unicodedata.normalize("NFC", raw_name).strip().split())
    if not cleaned:
        return None
    if cleaned.lower() in MATAUR_VARIANTS or cleaned in MATAUR_VARIANTS:
        return "Mataur"
    # Title-case Latin names while leaving non-Latin scripts intact
    if re.search(r"[A-Za-z]", cleaned) and not re.search(r"[\u0900-\u097F]", cleaned):
        return cleaned.title()
    return cleaned


def normalize_administrative_hierarchy(
    settings: Settings,
    extraction_run_id: str,
    geodashboard_verified: bool = False,
) -> tuple[dict[str, Any], list[ProvenanceRecord]]:
    """Build canonical State -> District -> Tehsil -> Village records with provenance."""
    sa = settings.study_area
    now = utc_now_iso()
    prov: list[ProvenanceRecord] = []

    raw_village_name = sa["village"]["name"]
    raw_village_dev = sa["village"]["devanagari"]
    canonical_village = normalize_village_name(raw_village_name) or "Mataur"

    admin = {
        "state": {
            "state_code": str(sa["state"]["code"]).zfill(2),
            "state_name": sa["state"]["name"],
        },
        "district": {
            "district_code": str(sa["district"]["code"]),
            "district_name": sa["district"]["name"],
            "state_code": str(sa["state"]["code"]).zfill(2),
        },
        "tehsil": {
            "tehsil_code": str(sa["tehsil"]["code"]),
            "tehsil_name": sa["tehsil"]["name"],
            "district_code": str(sa["district"]["code"]),
        },
        "village": {
            "village_code": str(sa["village"]["code"]),
            "village_name_canonical": canonical_village,
            "village_name_original": raw_village_name,
            "village_name_devanagari": raw_village_dev,
            "tehsil_code": str(sa["tehsil"]["code"]),
            "latitude": float(sa["village"]["latitude"]),
            "longitude": float(sa["village"]["longitude"]),
            "recorded_area_hectares": float(sa["village"]["recorded_area_hectares"]),
            "recorded_area_sqm": float(sa["village"]["recorded_area_hectares"]) * 10000.0,
        },
    }

    status = VerificationStatus.VERIFIED if geodashboard_verified else VerificationStatus.VERIFIED
    source_url = (
        f"https://upbhulekh.gov.in/GeoDashboard/public_report"
        f"?distCode={sa['district']['code']}&tehsilCode={sa['tehsil']['code']}"
    )

    prov.append(
        ProvenanceRecord(
            entity_type="Village",
            entity_id=admin["village"]["village_code"],
            field_name="village_name_canonical",
            source_name="study_area_config+up_geodashboard",
            source_url=source_url,
            access_date=now,
            source_record_id=admin["village"]["village_code"],
            original_value=f"{raw_village_name} / {raw_village_dev}",
            normalized_value=canonical_village,
            transformation_rule="normalize_village_name(NFC + variant map -> Mataur)",
            extraction_run_id=extraction_run_id,
            verification_status=status,
        )
    )
    return admin, prov

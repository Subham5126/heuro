"""Parcel, Khasra, Khata, and Area normalization."""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from typing import Any

from heuro.config.settings import Settings
from heuro.normalization.validators import clean_whitespace
from heuro.provenance.tracker import ProvenanceRecord, VerificationStatus, utc_now_iso

HECTARE_TO_SQM = 10000.0


def normalize_khasra_number(raw_khasra: str | None) -> str | None:
    """Normalize Khasra identifiers: e.g. '798 / 1 ' -> '798/1', preserving sub-parts."""
    if raw_khasra is None:
        return None
    text = clean_whitespace(raw_khasra)
    if not text:
        return None
    # Collapse spaces around slash or hyphen separators
    text = re.sub(r"\s*/\s*", "/", text)
    text = re.sub(r"\s*-\s*", "-", text)
    return text


def normalize_area(
    area_value: float | str | None,
    area_unit: str | None,
) -> dict[str, Any]:
    """Convert verified hectare/sqm area to canonical hectares and square metres.

    Does NOT invent area or convert unverified regional bigha units.
    """
    if area_value is None or str(area_value).strip() == "" or str(area_value).strip().upper() == "REPLACE_WITH_AREA":
        return {
            "original_area": None,
            "original_unit": clean_whitespace(area_unit),
            "area_hectares": None,
            "area_sqm": None,
            "conversion_method": "NONE (area unavailable)",
            "verification_status": VerificationStatus.BLOCKED.value,
        }

    val = float(area_value)
    unit_norm = (clean_whitespace(area_unit) or "").lower()
    if unit_norm in ("ha", "hectare", "hectares", "हेक्टेयर"):
        return {
            "original_area": val,
            "original_unit": area_unit,
            "area_hectares": round(val, 6),
            "area_sqm": round(val * HECTARE_TO_SQM, 2),
            "conversion_method": "1 hectare = 10,000 square metres",
            "verification_status": VerificationStatus.VERIFIED.value,
        }
    if unit_norm in ("sqm", "m2", "sq_m", "square_metre", "square_metres", "square_meter"):
        return {
            "original_area": val,
            "original_unit": area_unit,
            "area_hectares": round(val / HECTARE_TO_SQM, 6),
            "area_sqm": round(val, 2),
            "conversion_method": "1 hectare = 10,000 square metres (sqm / 10,000)",
            "verification_status": VerificationStatus.VERIFIED.value,
        }
    return {
        "original_area": val,
        "original_unit": area_unit,
        "area_hectares": None,
        "area_sqm": None,
        "conversion_method": f"UNVERIFIED_REGIONAL_UNIT ({area_unit}): regional bigha/biswa ratio not verified",
        "verification_status": VerificationStatus.UNKNOWN.value,
    }


def detect_duplicate_parcels(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Deduplicate exact (village_code, normalized_khasra, khata_number) tuples while flagging duplicates."""
    seen: set[tuple[str, str, str]] = set()
    unique: list[dict[str, Any]] = []
    for rec in records:
        key = (
            str(rec.get("village_code", "")),
            str(rec.get("khasra_no_normalized", "")),
            str(rec.get("khata_no", "") or ""),
        )
        if key in seen:
            rec["is_duplicate"] = True
        else:
            rec["is_duplicate"] = False
            seen.add(key)
            unique.append(rec)
    return unique


def normalize_parcels(
    settings: Settings,
    extraction_run_id: str,
) -> tuple[list[dict[str, Any]], list[ProvenanceRecord], dict[str, int]]:
    """Normalize parcels from official Bhulekh/BhuNaksha exports if present, else target config."""
    now = utc_now_iso()
    prov: list[ProvenanceRecord] = []
    stats = {"raw_count": 0, "normalized_count": 0, "duplicates_detected": 0}

    village_code = str(settings.study_area["village"]["code"])
    target_khasra = normalize_khasra_number(settings.target_khasra) or "798"

    csv_export = settings.data_raw_dir / "bhulekh" / "bhulekh_official_export.csv"
    json_export = settings.data_raw_dir / "bhulekh" / "bhulekh_official_export.json"
    geojson_export = settings.data_raw_dir / "bhunaksha" / "bhunaksha_official_export.geojson"

    raw_rows: list[dict[str, Any]] = []
    source_url = "https://upbhulekh.gov.in/"
    source_name = "up_bhulekh"

    if csv_export.exists():
        with csv_export.open("r", encoding="utf-8") as fh:
            raw_rows = list(csv.DictReader(fh))
    elif json_export.exists():
        data = json.loads(json_export.read_text(encoding="utf-8"))
        raw_rows = data.get("records", [])

    # Check if official GeoJSON has polygon geometry for target parcel
    parcel_geom_wkt: str | None = None
    geometry_type_label = "APPROXIMATE_VILLAGE_CENTROID"
    geom_status = VerificationStatus.ESTIMATED
    if geojson_export.exists():
        gdata = json.loads(geojson_export.read_text(encoding="utf-8"))
        for feat in gdata.get("features", []):
            props = feat.get("properties", {})
            if normalize_khasra_number(props.get("khasra_number")) == target_khasra and feat.get("geometry"):
                from shapely.geometry import shape

                geom = shape(feat["geometry"])
                if geom.is_valid and not geom.is_empty:
                    parcel_geom_wkt = geom.wkt
                    geometry_type_label = "VERIFIED_PARCEL_POLYGON"
                    geom_status = VerificationStatus.VERIFIED

    if not raw_rows:
        # No official Bhulekh export exists; create configurable unverified target parcel
        parcel_id = f"{village_code}_{target_khasra}"
        area_info = normalize_area(None, None)
        parcel = {
            "parcel_id": parcel_id,
            "village_code": village_code,
            "khasra_no_original": settings.target_khasra,
            "khasra_no_normalized": target_khasra,
            "khata_no": None,
            "original_area": area_info["original_area"],
            "original_unit": area_info["original_unit"],
            "area_hectares": area_info["area_hectares"],
            "area_sqm": area_info["area_sqm"],
            "conversion_method": area_info["conversion_method"],
            "latitude": settings.village_lat,
            "longitude": settings.village_lon,
            "geometry_wkt": parcel_geom_wkt,
            "geometry_source_type": geometry_type_label,
            "verification_status": VerificationStatus.BLOCKED.value,
            "source_name": source_name,
            "source_url": source_url,
            "notes": (
                "UP Bhulekh Khatauni/Khasra lookup requires interactive CAPTCHA/session; "
                "official area and ownership are BLOCKED until official export is supplied."
            ),
        }
        prov.append(
            ProvenanceRecord(
                entity_type="Parcel",
                entity_id=parcel_id,
                field_name="area_hectares",
                source_name=source_name,
                source_url=source_url,
                access_date=now,
                source_record_id=target_khasra,
                original_value=None,
                normalized_value=None,
                transformation_rule="normalize_area(blocked_missing_official_export)",
                extraction_run_id=extraction_run_id,
                verification_status=VerificationStatus.BLOCKED,
            )
        )
        prov.append(
            ProvenanceRecord(
                entity_type="Parcel",
                entity_id=parcel_id,
                field_name="geometry",
                source_name="up_bhunaksha" if parcel_geom_wkt else "study_area_village_centroid",
                source_url="https://upbhunaksha.gov.in/",
                access_date=now,
                source_record_id=target_khasra,
                original_value=geometry_type_label,
                normalized_value=f"POINT({settings.village_lon} {settings.village_lat})" if not parcel_geom_wkt else "POLYGON",
                transformation_rule="preserve_centroid_vs_polygon_distinction",
                extraction_run_id=extraction_run_id,
                verification_status=geom_status,
            )
        )
        stats["normalized_count"] = 1
        return [parcel], prov, stats

    stats["raw_count"] = len(raw_rows)
    parsed: list[dict[str, Any]] = []
    for row in raw_rows:
        k_orig = row.get("khasra_number") or row.get("khasra_no")
        k_norm = normalize_khasra_number(k_orig)
        if not k_norm:
            continue
        khata = clean_whitespace(row.get("khata_number") or row.get("khata_no"))
        area_info = normalize_area(row.get("area_value"), row.get("area_unit"))
        parcel_id = f"{village_code}_{k_norm}"
        parsed.append(
            {
                "parcel_id": parcel_id,
                "village_code": village_code,
                "khasra_no_original": k_orig,
                "khasra_no_normalized": k_norm,
                "khata_no": khata,
                "original_area": area_info["original_area"],
                "original_unit": area_info["original_unit"],
                "area_hectares": area_info["area_hectares"],
                "area_sqm": area_info["area_sqm"],
                "conversion_method": area_info["conversion_method"],
                "latitude": settings.village_lat,
                "longitude": settings.village_lon,
                "geometry_wkt": parcel_geom_wkt if k_norm == target_khasra else None,
                "geometry_source_type": geometry_type_label if k_norm == target_khasra else "APPROXIMATE_VILLAGE_CENTROID",
                "verification_status": area_info["verification_status"],
                "source_name": source_name,
                "source_url": source_url,
                "notes": "Normalized from official UP Bhulekh export.",
            }
        )

    deduped = detect_duplicate_parcels(parsed)
    stats["duplicates_detected"] = len(parsed) - len(deduped)
    stats["normalized_count"] = len(deduped)
    return deduped, prov, stats

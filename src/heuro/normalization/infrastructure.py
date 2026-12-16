"""OpenStreetMap Overpass infrastructure normalization and highway alias resolution."""

from __future__ import annotations

import json
from typing import Any

from heuro.config.settings import Settings
from heuro.normalization.validators import clean_whitespace, haversine_meters, is_valid_lat_lon
from heuro.provenance.tracker import ProvenanceRecord, VerificationStatus, utc_now_iso

# Documented highway alias mappings for Meerut / Sardhana / Daurala corridor
HIGHWAY_ALIASES = {
    "NH334": ("NH-334", "NH-58"),
    "NH 334": ("NH-334", "NH-58"),
    "NH-334": ("NH-334", "NH-58"),
    "NH58": ("NH-334", "NH-58"),
    "NH 58": ("NH-334", "NH-58"),
    "NH-58": ("NH-334", "NH-58"),
}


def normalize_highway_aliases(name: str | None, ref: str | None) -> tuple[str | None, str | None]:
    """Return (canonical_name, alt_name) preserving NH-334 <-> NH-58 aliases."""
    ref_clean = clean_whitespace(ref)
    name_clean = clean_whitespace(name)

    for candidate in (ref_clean, name_clean):
        if candidate:
            upper = candidate.upper().replace("–", "-")
            if upper in HIGHWAY_ALIASES:
                canon, alt = HIGHWAY_ALIASES[upper]
                display_name = name_clean if name_clean and name_clean != alt else canon
                return display_name, alt
    return name_clean or ref_clean, None


def classify_osm_element(tags: dict[str, Any]) -> str:
    if tags.get("railway") in ("station", "halt"):
        return "RailwayStation"
    if "railway" in tags:
        return "RailwayLine"
    if "waterway" in tags:
        return "WaterBody"
    if "highway" in tags:
        return "Road"
    if "place" in tags:
        return "Settlement"
    return "Infrastructure"


def normalize_osm_infrastructure(
    settings: Settings,
    extraction_run_id: str,
) -> tuple[list[dict[str, Any]], list[ProvenanceRecord], dict[str, int]]:
    """Normalize OSM Overpass JSON elements into canonical infrastructure records."""
    now = utc_now_iso()
    prov: list[ProvenanceRecord] = []
    stats = {"raw_count": 0, "normalized_count": 0, "rejected_count": 0, "duplicates_detected": 0}

    osm_file = settings.data_raw_dir / "osm" / f"osm_overpass_{settings.osm_radius_meters}m.json"
    if not osm_file.exists():
        return [], prov, stats

    payload = json.loads(osm_file.read_text(encoding="utf-8"))
    elements = payload.get("elements", [])
    stats["raw_count"] = len(elements)

    seen_assets: dict[tuple[str, str], dict[str, Any]] = {}
    p_lat, p_lon = settings.village_lat, settings.village_lon

    for el in elements:
        tags = el.get("tags") or {}
        lat = el.get("lat") if "lat" in el else (el.get("center") or {}).get("lat")
        lon = el.get("lon") if "lon" in el else (el.get("center") or {}).get("lon")
        if not is_valid_lat_lon(lat, lon):
            stats["rejected_count"] += 1
            continue

        category = classify_osm_element(tags)
        raw_name = tags.get("name") or tags.get("name:en")
        raw_ref = tags.get("ref")
        canon_name, alt_name = normalize_highway_aliases(raw_name, raw_ref)
        if not canon_name:
            # Keep unnamed major infrastructure only with descriptive tag
            sub = tags.get("highway") or tags.get("waterway") or tags.get("railway") or "asset"
            canon_name = f"Unnamed {sub} ({el.get('type')}/{el.get('id')})"

        if not alt_name and tags.get("old_name"):
            alt_name = clean_whitespace(tags.get("old_name"))
        if not alt_name and tags.get("alt_name"):
            alt_name = clean_whitespace(tags.get("alt_name"))

        dist_m = round(haversine_meters(p_lat, p_lon, float(lat), float(lon)), 2)
        osm_id = f"{el.get('type')}/{el.get('id')}"

        record = {
            "asset_id": f"OSM_{el.get('type')}_{el.get('id')}",
            "osm_id": osm_id,
            "asset_name": canon_name,
            "alt_name": alt_name,
            "asset_type": category,
            "osm_tags": json.dumps(tags, ensure_ascii=False),
            "latitude": float(lat),
            "longitude": float(lon),
            "distance_meters": dist_m,
            "distance_method": "Haversine WGS84 from approximate Mataur village centroid (parcel polygon unavailable)",
            "source_name": "osm_overpass",
            "source_url": "https://overpass-api.de/api/interpreter",
            "verification_status": VerificationStatus.VERIFIED.value,
            "distance_verification_status": VerificationStatus.DERIVED.value,
        }

        # Deduplicate multi-segment ways sharing the exact same named road/canal by keeping nearest segment
        dedup_key = (category, canon_name)
        if dedup_key in seen_assets and not canon_name.startswith("Unnamed"):
            stats["duplicates_detected"] += 1
            if dist_m < seen_assets[dedup_key]["distance_meters"]:
                seen_assets[dedup_key] = record
        else:
            seen_assets[dedup_key] = record

    normalized = sorted(seen_assets.values(), key=lambda x: x["distance_meters"])
    stats["normalized_count"] = len(normalized)

    for rec in normalized[:25]:
        prov.append(
            ProvenanceRecord(
                entity_type="Infrastructure",
                entity_id=rec["asset_id"],
                field_name="distance_meters",
                source_name="osm_overpass",
                source_url=rec["source_url"],
                access_date=now,
                source_record_id=rec["osm_id"],
                original_value=f"({rec['latitude']}, {rec['longitude']})",
                normalized_value=f"{rec['distance_meters']} m",
                transformation_rule=rec["distance_method"],
                extraction_run_id=extraction_run_id,
                verification_status=VerificationStatus.DERIVED,
            )
        )

    return normalized, prov, stats

"""OpenStreetMap Overpass API connector for nearby infrastructure."""

from __future__ import annotations

import logging
from pathlib import Path

from heuro.config.settings import Settings
from heuro.extraction import fetch_with_retries, record_manifest, save_raw_bytes
from heuro.provenance.manifest import AcquisitionEntry, AcquisitionManifest

logger = logging.getLogger(__name__)

OVERPASS_ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]


def build_overpass_query(lat: float, lon: float, radius_m: int) -> str:
    return f"""[out:json][timeout:45];
(
  way["highway"~"motorway|trunk|primary|secondary|tertiary"](around:{radius_m},{lat},{lon});
  way["railway"~"rail|narrow_gauge"](around:{radius_m},{lat},{lon});
  node["railway"~"station|halt"](around:{radius_m},{lat},{lon});
  way["railway"~"station|halt"](around:{radius_m},{lat},{lon});
  way["waterway"~"canal|river|stream|drain"](around:{radius_m},{lat},{lon});
  node["place"~"town|village|suburb"](around:{radius_m},{lat},{lon});
);
out center tags;
"""


def acquire_osm(settings: Settings, manifest: AcquisitionManifest) -> AcquisitionEntry:
    lat = settings.village_lat
    lon = settings.village_lon
    radius = settings.osm_radius_meters
    query = build_overpass_query(lat, lon, radius)
    out_file = settings.data_raw_dir / "osm" / f"osm_overpass_{radius}m.json"

    last_error = ""
    for endpoint in OVERPASS_ENDPOINTS:
        logger.info("Querying Overpass API (%s) within %dm of (%s, %s)", endpoint, radius, lat, lon)
        try:
            resp = fetch_with_retries(
                endpoint,
                method="POST",
                data={"data": query},
                timeout=60,
                max_retries=2,
            )
            payload = resp.json()
            elements = payload.get("elements")
            if not isinstance(elements, list):
                raise ValueError("Overpass response missing 'elements' list")

            saved_path, sha, skipped = save_raw_bytes(out_file, resp.content)
            note = (
                f"Duplicate skipped (identical SHA-256) from {endpoint}."
                if skipped
                else f"Downloaded {len(elements)} OSM elements from {endpoint}."
            )
            return record_manifest(
                manifest,
                source_name="osm_overpass",
                source_url=endpoint,
                status="SUCCESS",
                file_path=saved_path,
                sha256=sha,
                http_status=resp.status_code,
                record_count=len(elements),
                notes=note,
            )
        except Exception as exc:
            last_error = f"{endpoint}: {exc}"
            logger.warning("Overpass endpoint failed: %s", last_error)

    return record_manifest(
        manifest,
        source_name="osm_overpass",
        source_url=OVERPASS_ENDPOINTS[0],
        status="FAILED",
        notes=last_error,
    )

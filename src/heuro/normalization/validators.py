"""Shared validation helpers for normalization."""

from __future__ import annotations

import math
from typing import Any

from shapely.geometry.base import BaseGeometry


def is_valid_lat_lon(lat: float | None, lon: float | None) -> bool:
    if lat is None or lon is None:
        return False
    return -90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0


def validate_geometry(geom: BaseGeometry | None) -> tuple[bool, str]:
    if geom is None:
        return False, "Geometry is None"
    if geom.is_empty:
        return False, "Geometry is empty"
    if not geom.is_valid:
        return False, "Geometry failed Shapely is_valid check"
    return True, "OK"


def haversine_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance in meters between two WGS84 points."""
    r = 6371000.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    return 2.0 * r * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


def clean_whitespace(value: Any) -> str | None:
    if value is None:
        return None
    text = " ".join(str(value).strip().split())
    return text if text else None

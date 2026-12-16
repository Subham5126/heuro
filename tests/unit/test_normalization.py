"""Unit tests for all normalization and validation rules."""

from __future__ import annotations

import json

from shapely.geometry import Point, Polygon

from heuro.normalization.administrative import normalize_administrative_hierarchy, normalize_village_name
from heuro.normalization.climate import normalize_nasa_power
from heuro.normalization.infrastructure import normalize_highway_aliases, normalize_osm_infrastructure
from heuro.normalization.parcel import detect_duplicate_parcels, normalize_area, normalize_khasra_number
from heuro.normalization.validators import clean_whitespace, haversine_meters, validate_geometry


def test_village_name_standardization():
    assert normalize_village_name("Mataur") == "Mataur"
    assert normalize_village_name("MATAUR") == "Mataur"
    assert normalize_village_name("  मटौर  ") == "Mataur"
    assert normalize_village_name("") is None
    assert normalize_village_name(None) is None


def test_devanagari_and_latin_preservation(temp_settings):
    admin, prov = normalize_administrative_hierarchy(temp_settings, "run-1")
    assert admin["village"]["village_name_canonical"] == "Mataur"
    assert admin["village"]["village_name_devanagari"] == "मटौर"
    assert admin["village"]["village_code"] == "118661"
    assert len(prov) == 1


def test_khasra_normalization_and_whitespace():
    assert normalize_khasra_number(" 798 / 1 ") == "798/1"
    assert normalize_khasra_number("800 - 2") == "800-2"
    assert normalize_khasra_number("  1361  ") == "1361"
    assert normalize_khasra_number("   ") is None
    assert clean_whitespace("  hello   world  ") == "hello world"


def test_duplicate_parcel_detection():
    records = [
        {"village_code": "118661", "khasra_no_normalized": "798", "khata_no": "12"},
        {"village_code": "118661", "khasra_no_normalized": "798", "khata_no": "12"},
        {"village_code": "118661", "khasra_no_normalized": "798/1", "khata_no": "12"},
    ]
    deduped = detect_duplicate_parcels(records)
    assert len(deduped) == 2
    assert records[1]["is_duplicate"] is True


def test_area_normalization_and_missing_values():
    res_ha = normalize_area(1.5, "hectare")
    assert res_ha["area_hectares"] == 1.5
    assert res_ha["area_sqm"] == 15000.0
    assert res_ha["verification_status"] == "VERIFIED"

    res_missing = normalize_area(None, "hectare")
    assert res_missing["area_hectares"] is None
    assert res_missing["verification_status"] == "BLOCKED"

    res_bigha = normalize_area(2.0, "bigha")
    assert res_bigha["area_hectares"] is None
    assert res_bigha["verification_status"] == "UNKNOWN"


def test_nasa_sentinel_conversion_and_units(temp_settings, synthetic_nasa_power_payload):
    raw_path = temp_settings.data_raw_dir / "nasa_power" / "nasa_power_20261001_20261002.json"
    raw_path.write_text(json.dumps(synthetic_nasa_power_payload), encoding="utf-8")

    records, units_meta, prov, stats = normalize_nasa_power(temp_settings, "run-clim")
    assert len(records) == 2
    assert records[0]["temp_c"] == 26.5
    assert records[1]["temp_c"] is None  # -999 converted to None
    assert records[1]["solar_kwh_m2"] is None
    assert records[1]["precip_mm"] == 4.2
    assert stats["missing_sentinels_converted"] == 2
    assert units_meta["T2M"]["units"] == "C"
    assert len(prov) == 1


def test_highway_alias_normalization():
    name, alt = normalize_highway_aliases("Delhi-Haridwar Highway", "NH334")
    assert name == "Delhi-Haridwar Highway"
    assert alt == "NH-58"

    name2, alt2 = normalize_highway_aliases("NH-58", None)
    assert name2 == "NH-334"
    assert alt2 == "NH-58"


def test_osm_normalization_and_rejected_invalid_coords(temp_settings, synthetic_osm_payload):
    raw_path = temp_settings.data_raw_dir / "osm" / "osm_overpass_5000m.json"
    raw_path.write_text(json.dumps(synthetic_osm_payload), encoding="utf-8")

    assets, prov, stats = normalize_osm_infrastructure(temp_settings, "run-osm")
    assert stats["raw_count"] == 3
    assert stats["rejected_count"] == 1
    assert len(assets) == 2
    assert assets[0]["asset_type"] in ("Road", "RailwayStation")


def test_geometry_and_haversine_validation():
    ok, msg = validate_geometry(Point(77.71622, 29.137756))
    assert ok is True
    assert msg == "OK"

    bad_poly = Polygon([(0, 0), (1, 1), (1, 0), (0, 1)])  # self-intersecting bowtie
    ok2, _ = validate_geometry(bad_poly)
    assert ok2 is False

    dist = haversine_meters(29.137756, 77.716220, 29.137756, 77.716220)
    assert dist == 0.0

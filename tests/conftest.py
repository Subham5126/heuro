"""Shared pytest fixtures for unit and integration tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from heuro.config.settings import Settings, load_study_area


@pytest.fixture()
def temp_settings(tmp_path: Path) -> Settings:
    """Isolated Settings pointing to a temporary directory (never touches real raw/processed data)."""
    study_area = load_study_area()
    raw_dir = tmp_path / "data" / "raw"
    proc_dir = tmp_path / "data" / "processed"
    tmpl_dir = tmp_path / "data" / "templates"
    out_dir = tmp_path / "outputs"
    onto_dir = tmp_path / "ontology"
    sql_dir = tmp_path / "sql"
    for d in (
        raw_dir / "nasa_power",
        raw_dir / "osm",
        raw_dir / "bhulekh",
        raw_dir / "bhunaksha",
        raw_dir / "nasa_appeears",
        proc_dir,
        tmpl_dir,
        out_dir,
        onto_dir,
        sql_dir,
    ):
        d.mkdir(parents=True, exist_ok=True)

    return Settings(
        project_root=tmp_path,
        data_raw_dir=raw_dir,
        data_processed_dir=proc_dir,
        data_templates_dir=tmpl_dir,
        outputs_dir=out_dir,
        ontology_dir=onto_dir,
        sql_dir=sql_dir,
        database_url=f"sqlite:///{(tmp_path / 'test.db').as_posix()}",
        allow_sqlite_fallback=True,
        sqlite_path=tmp_path / "test.db",
        target_khasra="798",
        climate_start_date="20261001",
        climate_end_date="20261002",
        osm_radius_meters=5000,
        nasa_earthdata_token=None,
        nasa_earthdata_username=None,
        nasa_earthdata_password=None,
        study_area=study_area,
    )


@pytest.fixture()
def synthetic_nasa_power_payload() -> dict:
    """SYNTHETIC TEST FIXTURE: mimics NASA POWER response including -999 sentinel."""
    return {
        "header": {"fill_value": -999.0},
        "parameters": {
            "T2M": {"units": "C", "longname": "Temperature at 2 Meters"},
            "PRECTOTCORR": {"units": "mm/day", "longname": "Precipitation Corrected"},
            "ALLSKY_SFC_SW_DWN": {"units": "kW-hr/m^2/day", "longname": "Solar Irradiance"},
        },
        "properties": {
            "parameter": {
                "T2M": {"20261001": 26.5, "20261002": -999.0},
                "PRECTOTCORR": {"20261001": 0.0, "20261002": 4.2},
                "ALLSKY_SFC_SW_DWN": {"20261001": 5.1, "20261002": -999.0},
            }
        },
    }


@pytest.fixture()
def synthetic_osm_payload() -> dict:
    """SYNTHETIC TEST FIXTURE: mimics Overpass API JSON elements."""
    return {
        "elements": [
            {
                "type": "way",
                "id": 1001,
                "center": {"lat": 29.1400, "lon": 77.7200},
                "tags": {"highway": "trunk", "ref": "NH334", "name": "Delhi-Haridwar Highway"},
            },
            {
                "type": "node",
                "id": 2001,
                "lat": 29.1310,
                "lon": 77.7100,
                "tags": {"railway": "station", "name": "Daurala"},
            },
            {
                "type": "node",
                "id": 9999,
                "lat": 999.0,  # invalid lat
                "lon": 77.71,
                "tags": {"highway": "primary"},
            },
        ]
    }

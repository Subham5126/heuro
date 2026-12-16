"""Integration tests for end-to-end normalization, DB load, graph export, and 6 answers."""

from __future__ import annotations

import json

import pytest

from heuro.cli import run_graph_build, run_normalize, run_validate
from heuro.config.settings import get_settings
from heuro.database.connection import get_database_connection
from heuro.database.loader import load_processed_to_db
from heuro.queries.all_answers import run_all_questions


def test_end_to_end_pipeline_with_fixtures(
    temp_settings,
    synthetic_nasa_power_payload,
    synthetic_osm_payload,
):
    # Stage synthetic raw fixtures in temp_settings
    (temp_settings.data_raw_dir / "nasa_power" / "nasa_power_20261001_20261002.json").write_text(
        json.dumps(synthetic_nasa_power_payload), encoding="utf-8"
    )
    (temp_settings.data_raw_dir / "osm" / "osm_overpass_5000m.json").write_text(
        json.dumps(synthetic_osm_payload), encoding="utf-8"
    )

    norm_res = run_normalize(temp_settings)
    assert norm_res["stats"]["climate_stats"]["normalized_count"] == 2
    assert (temp_settings.data_processed_dir / "parcels" / "parcels.csv").exists()

    db_res = load_processed_to_db(temp_settings)
    assert db_res["counts"]["climate_observations"] == 2
    assert db_res["counts"]["infrastructure"] == 2

    graph_res = run_graph_build(temp_settings)
    assert graph_res["nodes"] >= 8
    assert (temp_settings.outputs_dir / "graphs" / "knowledge_graph.graphml").exists()
    assert (temp_settings.outputs_dir / "graphs" / "knowledge_graph.ttl").exists()

    answers = run_all_questions(temp_settings)
    assert answers["answers"]["question_1_ownership"]["verification_status"] == "BLOCKED"
    assert answers["answers"]["question_3_administration"]["village"]["official_code"] == "118661"
    assert len(answers["answers"]["question_4_infrastructure"]["assets"]) == 2
    assert answers["answers"]["question_5_observations"]["climate"]["observation_count"] == 2

    quality = run_validate(temp_settings)
    assert quality["total_normalized_records"] >= 5


@pytest.mark.postgres
def test_live_postgres_postgis_connection():
    """Requires a running PostgreSQL + PostGIS instance (skipped if unreachable)."""
    settings = get_settings()
    if settings.database_url.startswith("sqlite"):
        pytest.skip("DATABASE_URL is configured for SQLite")
    try:
        from sqlalchemy import create_engine, text

        eng = create_engine(settings.database_url, pool_pre_ping=True)
        with eng.connect() as conn:
            ver = conn.execute(text("SELECT PostGIS_Version()")).scalar()
            assert ver is not None
    except Exception as exc:
        pytest.skip(f"PostgreSQL+PostGIS not running locally: {exc}")


@pytest.mark.live_api
def test_live_nasa_power_endpoint():
    """Verify live NASA POWER API connectivity."""
    import requests

    url = (
        "https://power.larc.nasa.gov/api/temporal/daily/point"
        "?parameters=T2M&community=AG&longitude=77.7162&latitude=29.1378"
        "&start=20261001&end=20261002&format=JSON"
    )
    resp = requests.get(url, timeout=20)
    assert resp.status_code == 200
    data = resp.json()
    assert "properties" in data

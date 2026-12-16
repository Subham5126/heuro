"""Centralized configuration and study-area settings loaded from environment and JSON."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from dotenv import load_dotenv


def _find_project_root() -> Path:
    """Locate the repository root containing pyproject.toml."""
    current = Path(__file__).resolve()
    for parent in [current, *current.parents]:
        if (parent / "pyproject.toml").exists():
            return parent
    return Path.cwd()


PROJECT_ROOT = _find_project_root()
load_dotenv(PROJECT_ROOT / ".env", override=False)


@dataclass(frozen=True)
class Settings:
    project_root: Path
    data_raw_dir: Path
    data_processed_dir: Path
    data_templates_dir: Path
    outputs_dir: Path
    ontology_dir: Path
    sql_dir: Path

    database_url: str
    allow_sqlite_fallback: bool
    sqlite_path: Path

    target_khasra: str
    climate_start_date: str
    climate_end_date: str
    osm_radius_meters: int

    nasa_earthdata_token: str | None
    nasa_earthdata_username: str | None
    nasa_earthdata_password: str | None

    study_area: dict[str, Any]

    @property
    def village_lat(self) -> float:
        return float(self.study_area["village"]["latitude"])

    @property
    def village_lon(self) -> float:
        return float(self.study_area["village"]["longitude"])


def load_study_area(path: Path | None = None) -> dict[str, Any]:
    target = path or (Path(__file__).resolve().parent / "study_area.json")
    with target.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def get_settings() -> Settings:
    study_area = load_study_area()
    pg_user = os.getenv("POSTGRES_USER", "heuro_user")
    pg_pass = os.getenv("POSTGRES_PASSWORD", "changeme_local_only")
    pg_host = os.getenv("POSTGRES_HOST", "localhost")
    pg_port = os.getenv("POSTGRES_PORT", "5432")
    pg_db = os.getenv("POSTGRES_DB", "heuro_kg")
    default_db_url = f"postgresql+psycopg://{pg_user}:{pg_pass}@{pg_host}:{pg_port}/{pg_db}"

    sqlite_rel = os.getenv("SQLITE_PATH", "data/processed/heuro_fallback.db")
    sqlite_path = Path(sqlite_rel)
    if not sqlite_path.is_absolute():
        sqlite_path = PROJECT_ROOT / sqlite_path

    return Settings(
        project_root=PROJECT_ROOT,
        data_raw_dir=PROJECT_ROOT / "data" / "raw",
        data_processed_dir=PROJECT_ROOT / "data" / "processed",
        data_templates_dir=PROJECT_ROOT / "data" / "templates",
        outputs_dir=PROJECT_ROOT / "outputs",
        ontology_dir=PROJECT_ROOT / "ontology",
        sql_dir=PROJECT_ROOT / "sql",
        database_url=os.getenv("DATABASE_URL", default_db_url),
        allow_sqlite_fallback=os.getenv("ALLOW_SQLITE_FALLBACK", "true").lower() in ("1", "true", "yes"),
        sqlite_path=sqlite_path,
        target_khasra=os.getenv("TARGET_KHASRA", study_area["default_target_khasra"]),
        climate_start_date=os.getenv("CLIMATE_START_DATE", study_area["climate_baseline"]["start_date"]),
        climate_end_date=os.getenv("CLIMATE_END_DATE", study_area["climate_baseline"]["end_date"]),
        osm_radius_meters=int(os.getenv("OSM_RADIUS_METERS", str(study_area["osm_search_radius_meters"]))),
        nasa_earthdata_token=os.getenv("NASA_EARTHDATA_TOKEN") or None,
        nasa_earthdata_username=os.getenv("NASA_EARTHDATA_USERNAME") or None,
        nasa_earthdata_password=os.getenv("NASA_EARTHDATA_PASSWORD") or None,
        study_area=study_area,
    )

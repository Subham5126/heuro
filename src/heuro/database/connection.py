"""Database connection management supporting PostgreSQL+PostGIS and optional SQLite fallback."""

from __future__ import annotations

import logging
from dataclasses import dataclass

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from heuro.config.settings import Settings

logger = logging.getLogger(__name__)


@dataclass
class DatabaseConnection:
    engine: Engine
    dialect: str  # "postgresql" or "sqlite"
    is_postgis_enabled: bool
    connection_note: str


def get_database_connection(settings: Settings) -> DatabaseConnection:
    """Connect to PostgreSQL+PostGIS, or fall back to local SQLite if configured and PG is down."""
    try:
        engine = create_engine(settings.database_url, pool_pre_ping=True, future=True)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
            has_postgis = False
            try:
                conn.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))
                conn.commit()
                has_postgis = True
            except Exception as exc:
                logger.warning("PostGIS extension check failed: %s", exc)
        return DatabaseConnection(
            engine=engine,
            dialect="postgresql",
            is_postgis_enabled=has_postgis,
            connection_note="Connected to PostgreSQL" + (" + PostGIS" if has_postgis else " (no PostGIS)"),
        )
    except Exception as pg_exc:
        if not settings.allow_sqlite_fallback:
            raise RuntimeError(
                f"PostgreSQL connection failed ({pg_exc}) and ALLOW_SQLITE_FALLBACK=false."
            ) from pg_exc

        logger.warning(
            "PostgreSQL unreachable (%s). Falling back to local SQLite at %s",
            pg_exc,
            settings.sqlite_path,
        )
        settings.sqlite_path.parent.mkdir(parents=True, exist_ok=True)
        sqlite_url = f"sqlite:///{settings.sqlite_path.as_posix()}"
        engine = create_engine(sqlite_url, future=True)
        with engine.connect() as conn:
            conn.execute(text("PRAGMA foreign_keys = ON"))
        return DatabaseConnection(
            engine=engine,
            dialect="sqlite",
            is_postgis_enabled=False,
            connection_note=f"SQLite fallback ({settings.sqlite_path.name}); PostgreSQL unavailable: {pg_exc}",
        )

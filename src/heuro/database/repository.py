"""Read-only database query repository for answers and graph building."""

from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Engine


def fetch_parcel_with_admin(engine: Engine, khasra_no: str) -> dict[str, Any] | None:
    sql = text(
        """
        SELECT p.*, v.village_name_canonical, v.village_name_original, v.village_name_devanagari,
               v.recorded_area_hectares AS village_area_ha,
               t.tehsil_code, t.tehsil_name,
               d.district_code, d.district_name,
               s.state_code, s.state_name
        FROM parcels p
        JOIN villages v ON p.village_code = v.village_code
        JOIN tehsils t ON v.tehsil_code = t.tehsil_code
        JOIN districts d ON t.district_code = d.district_code
        JOIN states s ON d.state_code = s.state_code
        WHERE p.khasra_no_normalized = :khasra
        LIMIT 1
        """
    )
    with engine.connect() as conn:
        row = conn.execute(sql, {"khasra": khasra_no}).mappings().first()
        return dict(row) if row else None


def fetch_parcel_owners(engine: Engine, parcel_id: str) -> list[dict[str, Any]]:
    sql = text(
        """
        SELECT o.*
        FROM owners o
        JOIN parcel_owners po ON o.owner_id = po.owner_id
        WHERE po.parcel_id = :pid
        """
    )
    with engine.connect() as conn:
        return [dict(r) for r in conn.execute(sql, {"pid": parcel_id}).mappings().all()]


def fetch_nearby_infrastructure(engine: Engine, limit: int = 50) -> list[dict[str, Any]]:
    sql = text(
        """
        SELECT *
        FROM infrastructure
        ORDER BY distance_meters ASC
        LIMIT :lim
        """
    )
    with engine.connect() as conn:
        return [dict(r) for r in conn.execute(sql, {"lim": limit}).mappings().all()]


def fetch_climate_observations(engine: Engine, parcel_id: str) -> list[dict[str, Any]]:
    sql = text(
        """
        SELECT *
        FROM climate_observations
        WHERE parcel_id = :pid
        ORDER BY observation_date ASC
        """
    )
    with engine.connect() as conn:
        return [dict(r) for r in conn.execute(sql, {"pid": parcel_id}).mappings().all()]


def fetch_satellite_observations(engine: Engine, parcel_id: str) -> list[dict[str, Any]]:
    sql = text(
        """
        SELECT *
        FROM satellite_observations
        WHERE parcel_id = :pid
        """
    )
    with engine.connect() as conn:
        return [dict(r) for r in conn.execute(sql, {"pid": parcel_id}).mappings().all()]


def fetch_provenance_for_entity(engine: Engine, entity_id: str) -> list[dict[str, Any]]:
    sql = text(
        """
        SELECT *
        FROM provenance
        WHERE entity_id LIKE :eid
        ORDER BY access_date DESC
        """
    )
    with engine.connect() as conn:
        return [dict(r) for r in conn.execute(sql, {"eid": f"%{entity_id}%"}).mappings().all()]

"""Question 4: Nearby mapped infrastructure query."""

from __future__ import annotations

from typing import Any

from sqlalchemy.engine import Engine

from heuro.database.repository import fetch_nearby_infrastructure


def answer_question_4_infrastructure(engine: Engine, limit: int = 25) -> dict[str, Any]:
    assets = fetch_nearby_infrastructure(engine, limit=limit)
    return {
        "question": "Which mapped infrastructure is nearby and at what approximate distance?",
        "total_assets_returned": len(assets),
        "source": "OpenStreetMap Overpass API",
        "assets": [
            {
                "asset_id": a["asset_id"],
                "osm_id": a["osm_id"],
                "asset_name": a["asset_name"],
                "alt_name": a.get("alt_name"),
                "asset_type": a["asset_type"],
                "distance_meters": a.get("distance_meters"),
                "distance_km": round(a["distance_meters"] / 1000.0, 3) if a.get("distance_meters") is not None else None,
                "distance_calculation_method": a.get("distance_method"),
                "source": a.get("source_name"),
                "verification_status": a["verification_status"],
            }
            for a in assets
        ],
    }

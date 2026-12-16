"""Build a NetworkX MultiDiGraph directly from canonical database records."""

from __future__ import annotations

from typing import Any

import networkx as nx
from sqlalchemy.engine import Engine

from heuro.database.repository import (
    fetch_climate_observations,
    fetch_nearby_infrastructure,
    fetch_parcel_owners,
    fetch_parcel_with_admin,
    fetch_satellite_observations,
)


def build_knowledge_graph(
    engine: Engine,
    khasra_no: str,
    *,
    max_infra_nodes: int = 20,
    max_climate_nodes: int = 10,
) -> nx.MultiDiGraph:
    """Construct the knowledge graph from real database records; never invent fake edges."""
    g = nx.MultiDiGraph(name=f"HeuroKnowledgeGraph_Khasra_{khasra_no}")

    parcel = fetch_parcel_with_admin(engine, khasra_no)
    if not parcel:
        return g

    parcel_id = parcel["parcel_id"]
    village_code = parcel["village_code"]
    tehsil_code = parcel["tehsil_code"]
    district_code = parcel["district_code"]
    state_code = parcel["state_code"]

    # Administrative Hierarchy Nodes
    st_node = f"State:{state_code}"
    di_node = f"District:{district_code}"
    te_node = f"Tehsil:{tehsil_code}"
    vi_node = f"Village:{village_code}"
    pa_node = f"Parcel:{parcel_id}"
    kh_node = f"Khasra:{parcel['khasra_no_normalized']}"

    g.add_node(st_node, node_type="State", label=parcel["state_name"], code=state_code)
    g.add_node(di_node, node_type="District", label=parcel["district_name"], code=district_code)
    g.add_node(te_node, node_type="Tehsil", label=parcel["tehsil_name"], code=tehsil_code)
    g.add_node(
        vi_node,
        node_type="Village",
        label=parcel["village_name_canonical"],
        devanagari=parcel["village_name_devanagari"] or "",
        code=village_code,
    )
    g.add_node(
        pa_node,
        node_type="Parcel",
        label=f"Parcel {parcel['khasra_no_normalized']}",
        parcel_id=parcel_id,
        area_hectares=parcel["area_hectares"],
        verification_status=parcel["verification_status"],
        geometry_source_type=parcel["geometry_source_type"],
    )
    g.add_node(
        kh_node,
        node_type="Khasra",
        label=f"Khasra {parcel['khasra_no_normalized']}",
        khasra_no=parcel["khasra_no_normalized"],
    )

    g.add_edge(di_node, st_node, relationship_type="located_in", source="administrative_hierarchy")
    g.add_edge(te_node, di_node, relationship_type="located_in", source="administrative_hierarchy")
    g.add_edge(vi_node, te_node, relationship_type="located_in", source="administrative_hierarchy")
    g.add_edge(pa_node, vi_node, relationship_type="located_in", source="administrative_hierarchy")
    g.add_edge(pa_node, kh_node, relationship_type="has_khasra", source=parcel.get("source_name") or "config")

    # Owners (only if verified/present in DB)
    for owner in fetch_parcel_owners(engine, parcel_id):
        ow_node = f"Owner:{owner['owner_id']}"
        g.add_node(
            ow_node,
            node_type="Owner",
            label=owner["owner_name_normalized"],
            verification_status=owner["verification_status"],
        )
        g.add_edge(
            pa_node,
            ow_node,
            relationship_type="owned_by",
            source=owner.get("source_name") or "up_bhulekh",
        )

    # Nearby Infrastructure (OSM)
    for asset in fetch_nearby_infrastructure(engine, limit=max_infra_nodes):
        inf_node = f"Infrastructure:{asset['asset_id']}"
        g.add_node(
            inf_node,
            node_type=asset["asset_type"],
            category="Infrastructure",
            label=asset["asset_name"],
            alt_name=asset.get("alt_name") or "",
            distance_meters=asset.get("distance_meters"),
            verification_status=asset["verification_status"],
        )
        g.add_edge(
            pa_node,
            inf_node,
            relationship_type="near",
            distance_meters=asset.get("distance_meters"),
            distance_method=asset.get("distance_method") or "",
            source=asset.get("source_name") or "osm_overpass",
        )

    # Climate Observations (NASA POWER)
    climate_rows = fetch_climate_observations(engine, parcel_id)
    for obs in climate_rows[:max_climate_nodes]:
        cl_node = f"ClimateObservation:{obs['observation_id']}"
        g.add_node(
            cl_node,
            node_type="ClimateObservation",
            label=obs["observation_date"],
            temp_c=obs.get("temp_c"),
            precip_mm=obs.get("precip_mm"),
            solar_kwh_m2=obs.get("solar_kwh_m2"),
            verification_status=obs["verification_status"],
        )
        g.add_edge(
            pa_node,
            cl_node,
            relationship_type="has_climate_observation",
            source=obs.get("source_name") or "nasa_power",
        )

    # Satellite / Earth Observations (NASA AppEEARS / GIBS)
    for eo in fetch_satellite_observations(engine, parcel_id):
        eo_node = f"SatelliteObservation:{eo['eo_id']}"
        g.add_node(
            eo_node,
            node_type="SatelliteObservation",
            label=f"EO ({eo['verification_status']})",
            verification_status=eo["verification_status"],
            gibs_tile_reference_url=eo.get("gibs_tile_reference_url") or "",
        )
        g.add_edge(
            pa_node,
            eo_node,
            relationship_type="observed_in",
            source=eo.get("source_name") or "nasa_appeears_gibs",
        )

    return g

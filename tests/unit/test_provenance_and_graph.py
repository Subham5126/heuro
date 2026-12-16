"""Unit tests for provenance tracking and knowledge graph node/edge generation."""

from __future__ import annotations

import networkx as nx
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from heuro.database.models import Base, District, Infrastructure, Parcel, State, Tehsil, Village
from heuro.graph.builder import build_knowledge_graph
from heuro.provenance.tracker import ProvenanceRecord, VerificationStatus


def test_provenance_record_generation():
    rec = ProvenanceRecord(
        entity_type="Parcel",
        entity_id="118661_798",
        field_name="area_hectares",
        source_name="up_bhulekh",
        source_url="https://upbhulekh.gov.in/",
        access_date="2026-12-14T00:00:00Z",
        source_record_id="798",
        original_value=None,
        normalized_value=None,
        transformation_rule="require_official_export",
        extraction_run_id="run-123",
        verification_status=VerificationStatus.BLOCKED,
    )
    d = rec.to_dict()
    assert d["verification_status"] == "BLOCKED"
    assert d["entity_id"] == "118661_798"


def test_graph_node_and_edge_generation():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as s:
        s.add(State(state_code="09", state_name="Uttar Pradesh"))
        s.add(District(district_code="138", district_name="Meerut", state_code="09"))
        s.add(Tehsil(tehsil_code="00732", tehsil_name="Sardhana", district_code="138"))
        s.add(
            Village(
                village_code="118661",
                village_name_canonical="Mataur",
                village_name_original="Mataur",
                village_name_devanagari="मटौर",
                tehsil_code="00732",
                latitude=29.137756,
                longitude=77.716220,
                recorded_area_hectares=489.94,
                recorded_area_sqm=4899400.0,
            )
        )
        s.add(
            Parcel(
                parcel_id="118661_798",
                village_code="118661",
                khasra_no_original="798",
                khasra_no_normalized="798",
                geometry_source_type="APPROXIMATE_VILLAGE_CENTROID",
                verification_status="BLOCKED",
            )
        )
        s.add(
            Infrastructure(
                asset_id="OSM_node_2001",
                osm_id="node/2001",
                asset_name="Daurala",
                asset_type="RailwayStation",
                latitude=29.1310,
                longitude=77.7100,
                distance_meters=960.0,
                verification_status="VERIFIED",
            )
        )
        s.commit()

    g = build_knowledge_graph(engine, "798")
    assert isinstance(g, nx.MultiDiGraph)
    assert "Parcel:118661_798" in g.nodes
    assert "Village:118661" in g.nodes
    assert "Infrastructure:OSM_node_2001" in g.nodes
    rels = [d["relationship_type"] for _, _, d in g.edges(data=True)]
    assert "located_in" in rels
    assert "has_khasra" in rels
    assert "near" in rels

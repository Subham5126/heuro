"""Formal ontology definition and RDF/Turtle + JSON export for the Heuro Land Knowledge Graph."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from rdflib import Graph, Literal, Namespace, RDF, RDFS, OWL, XSD

HEURO_NS = Namespace("http://heuro.org/ontology/land#")

ONTOLOGY_SPEC: dict[str, Any] = {
    "ontology_iri": "http://heuro.org/ontology/land",
    "version": "1.0.0",
    "classes": [
        {"name": "State", "description": "Top-level Indian administrative state (e.g., Uttar Pradesh, code 09)."},
        {"name": "District", "description": "Administrative district within a State (e.g., Meerut, code 138)."},
        {"name": "Tehsil", "description": "Sub-district revenue unit within a District (e.g., Sardhana, code 00732)."},
        {"name": "Village", "description": "Revenue village within a Tehsil (e.g., Mataur / मटौर, code 118661)."},
        {"name": "Parcel", "description": "Cadastral land parcel within a Village."},
        {"name": "Khasra", "description": "Official Khasra survey plot identifier associated with a Parcel."},
        {"name": "Owner", "description": "Recorded landholder associated with a Parcel via Khatauni."},
        {"name": "Infrastructure", "description": "Mapped physical infrastructure asset near a Parcel."},
        {"name": "Road", "subClassOf": "Infrastructure", "description": "Highway or road segment (e.g., NH-334 / NH-58)."},
        {"name": "RailwayStation", "subClassOf": "Infrastructure", "description": "Railway station or halt (e.g., Daurala DRLA)."},
        {"name": "WaterBody", "subClassOf": "Infrastructure", "description": "Canal, distributary, river, or drain."},
        {"name": "ClimateObservation", "description": "Daily agroclimatological measurement from NASA POWER."},
        {"name": "SatelliteObservation", "description": "Earth observation metadata/metrics from NASA AppEEARS or GIBS."},
        {"name": "DataSource", "description": "Authoritative upstream system providing source records."},
    ],
    "object_properties": [
        {"name": "owned_by", "domain": "Parcel", "range": "Owner"},
        {"name": "has_khasra", "domain": "Parcel", "range": "Khasra"},
        {"name": "located_in", "domain": "Parcel|Village|Tehsil|District", "range": "Village|Tehsil|District|State"},
        {"name": "near", "domain": "Parcel", "range": "Infrastructure"},
        {"name": "has_climate_observation", "domain": "Parcel", "range": "ClimateObservation"},
        {"name": "observed_in", "domain": "Parcel", "range": "SatelliteObservation"},
        {"name": "sourced_from", "domain": "Parcel|Owner|Infrastructure|ClimateObservation|SatelliteObservation", "range": "DataSource"},
    ],
    "data_properties": [
        {"name": "parcel_id", "datatype": "xsd:string"},
        {"name": "khasra_no", "datatype": "xsd:string"},
        {"name": "area_hectares", "datatype": "xsd:decimal"},
        {"name": "latitude", "datatype": "xsd:decimal"},
        {"name": "longitude", "datatype": "xsd:decimal"},
        {"name": "owner_name", "datatype": "xsd:string"},
        {"name": "observation_date", "datatype": "xsd:date"},
        {"name": "temperature", "datatype": "xsd:decimal"},
        {"name": "precipitation", "datatype": "xsd:decimal"},
        {"name": "solar_irradiance", "datatype": "xsd:decimal"},
        {"name": "source_url", "datatype": "xsd:anyURI"},
    ],
}


def build_ontology_rdf() -> Graph:
    g = Graph()
    g.bind("heuro", HEURO_NS)
    g.bind("owl", OWL)
    g.bind("rdfs", RDFS)
    g.bind("xsd", XSD)

    onto_uri = HEURO_NS[""]
    g.add((onto_uri, RDF.type, OWL.Ontology))
    g.add((onto_uri, RDFS.label, Literal("Heuro Land & Geospatial Knowledge Graph Ontology")))

    for cls in ONTOLOGY_SPEC["classes"]:
        c_uri = HEURO_NS[cls["name"]]
        g.add((c_uri, RDF.type, OWL.Class))
        g.add((c_uri, RDFS.label, Literal(cls["name"])))
        g.add((c_uri, RDFS.comment, Literal(cls["description"])))
        if "subClassOf" in cls:
            g.add((c_uri, RDFS.subClassOf, HEURO_NS[cls["subClassOf"]]))

    for prop in ONTOLOGY_SPEC["object_properties"]:
        p_uri = HEURO_NS[prop["name"]]
        g.add((p_uri, RDF.type, OWL.ObjectProperty))
        g.add((p_uri, RDFS.label, Literal(prop["name"])))

    for dprop in ONTOLOGY_SPEC["data_properties"]:
        dp_uri = HEURO_NS[dprop["name"]]
        g.add((dp_uri, RDF.type, OWL.DatatypeProperty))
        g.add((dp_uri, RDFS.label, Literal(dprop["name"])))

    return g


def export_ontology(ontology_dir: Path, package_ontology_dir: Path | None = None) -> dict[str, str]:
    ontology_dir.mkdir(parents=True, exist_ok=True)
    json_path = ontology_dir / "ontology.json"
    ttl_path = ontology_dir / "ontology.ttl"

    json_path.write_text(json.dumps(ONTOLOGY_SPEC, indent=2), encoding="utf-8")

    g = build_ontology_rdf()
    ttl_content = g.serialize(format="turtle")
    ttl_path.write_text(ttl_content, encoding="utf-8")

    if package_ontology_dir:
        package_ontology_dir.mkdir(parents=True, exist_ok=True)
        (package_ontology_dir / "ontology.ttl").write_text(ttl_content, encoding="utf-8")

    return {"ontology_json": str(json_path), "ontology_ttl": str(ttl_path)}

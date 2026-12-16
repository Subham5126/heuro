"""Export NetworkX knowledge graph to GraphML, JSON, and RDF/Turtle."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import networkx as nx
from rdflib import Graph, Literal, Namespace, RDF, RDFS

HEURO_DATA = Namespace("http://heuro.org/data/")
HEURO_NS = Namespace("http://heuro.org/ontology/land#")


def _sanitize_graphml_attrs(g: nx.MultiDiGraph) -> nx.MultiDiGraph:
    """GraphML does not support None values; convert None to empty string."""
    clean = nx.MultiDiGraph()
    for n, attrs in g.nodes(data=True):
        clean.add_node(n, **{k: ("" if v is None else v) for k, v in attrs.items()})
    for u, v, attrs in g.edges(data=True):
        clean.add_edge(u, v, **{k: ("" if val is None else val) for k, val in attrs.items()})
    return clean


def export_knowledge_graph(g: nx.MultiDiGraph, graphs_dir: Path) -> dict[str, str]:
    graphs_dir.mkdir(parents=True, exist_ok=True)
    graphml_path = graphs_dir / "knowledge_graph.graphml"
    json_path = graphs_dir / "knowledge_graph.json"
    ttl_path = graphs_dir / "knowledge_graph.ttl"

    clean_g = _sanitize_graphml_attrs(g)
    nx.write_graphml(clean_g, graphml_path)

    data_json: dict[str, Any] = {
        "nodes": [{"id": n, **attrs} for n, attrs in g.nodes(data=True)],
        "edges": [
            {"source": u, "target": v, **attrs}
            for u, v, attrs in g.edges(data=True)
        ],
    }
    json_path.write_text(json.dumps(data_json, indent=2, ensure_ascii=False), encoding="utf-8")

    rdf_g = Graph()
    rdf_g.bind("heuro", HEURO_NS)
    rdf_g.bind("hdata", HEURO_DATA)

    for n, attrs in g.nodes(data=True):
        safe_id = n.replace(":", "_").replace("/", "_").replace(" ", "_")
        subj = HEURO_DATA[safe_id]
        ntype = attrs.get("node_type", "Entity")
        rdf_g.add((subj, RDF.type, HEURO_NS[ntype]))
        if "label" in attrs and attrs["label"] is not None:
            rdf_g.add((subj, RDFS.label, Literal(str(attrs["label"]))))

    for u, v, attrs in g.edges(data=True):
        u_id = u.replace(":", "_").replace("/", "_").replace(" ", "_")
        v_id = v.replace(":", "_").replace("/", "_").replace(" ", "_")
        rel = attrs.get("relationship_type", "related_to")
        rdf_g.add((HEURO_DATA[u_id], HEURO_NS[rel], HEURO_DATA[v_id]))

    ttl_path.write_text(rdf_g.serialize(format="turtle"), encoding="utf-8")

    return {
        "graphml": str(graphml_path),
        "json": str(json_path),
        "ttl": str(ttl_path),
    }

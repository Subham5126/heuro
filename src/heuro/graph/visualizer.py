"""Static Matplotlib visualizations for the Knowledge Graph and Ontology."""

from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx

NODE_COLORS = {
    "State": "#1f77b4",
    "District": "#2ca02c",
    "Tehsil": "#17becf",
    "Village": "#9467bd",
    "Parcel": "#d62728",
    "Khasra": "#ff7f0e",
    "Owner": "#8c564b",
    "Road": "#7f7f7f",
    "RailwayStation": "#e377c2",
    "RailwayLine": "#bcbd22",
    "WaterBody": "#1f9bcf",
    "Settlement": "#aec7e8",
    "ClimateObservation": "#2ca02c",
    "SatelliteObservation": "#ffbb78",
}


def render_knowledge_graph_png(g: nx.MultiDiGraph, output_path: Path) -> str:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(14, 10), dpi=150)

    if g.number_of_nodes() == 0:
        ax.text(0.5, 0.5, "No graph nodes loaded", ha="center", va="center", fontsize=14)
        ax.axis("off")
        fig.savefig(output_path, bbox_inches="tight")
        plt.close(fig)
        return str(output_path)

    pos = nx.spring_layout(g, k=1.4, iterations=80, seed=42)
    colors = [NODE_COLORS.get(attrs.get("node_type", ""), "#7f7f7f") for _, attrs in g.nodes(data=True)]
    labels = {n: str(attrs.get("label", n))[:26] for n, attrs in g.nodes(data=True)}

    nx.draw_networkx_nodes(g, pos, node_color=colors, node_size=650, alpha=0.92, ax=ax)
    nx.draw_networkx_edges(g, pos, edge_color="#888888", arrows=True, arrowsize=12, alpha=0.65, ax=ax)
    nx.draw_networkx_labels(g, pos, labels=labels, font_size=7.5, font_weight="bold", ax=ax)

    edge_labels = {(u, v): d.get("relationship_type", "") for u, v, d in g.edges(data=True)}
    nx.draw_networkx_edge_labels(g, pos, edge_labels=edge_labels, font_size=6.5, ax=ax)

    ax.set_title("Heuro Knowledge Graph — Mataur Village (118661) Study Area", fontsize=13, fontweight="bold")
    ax.axis("off")
    fig.savefig(output_path, bbox_inches="tight")
    plt.close(fig)
    return str(output_path)


def render_ontology_diagram_png(output_path: Path, mirror_path: Path | None = None) -> str:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    g = nx.DiGraph()
    edges = [
        ("Parcel", "Owner", "owned_by"),
        ("Parcel", "Khasra", "has_khasra"),
        ("Parcel", "Village", "located_in"),
        ("Village", "Tehsil", "located_in"),
        ("Tehsil", "District", "located_in"),
        ("District", "State", "located_in"),
        ("Parcel", "Infrastructure", "near"),
        ("Road", "Infrastructure", "subClassOf"),
        ("RailwayStation", "Infrastructure", "subClassOf"),
        ("WaterBody", "Infrastructure", "subClassOf"),
        ("Parcel", "ClimateObservation", "has_climate_observation"),
        ("Parcel", "SatelliteObservation", "observed_in"),
        ("Parcel", "DataSource", "sourced_from"),
    ]
    for u, v, rel in edges:
        g.add_edge(u, v, label=rel)

    fig, ax = plt.subplots(figsize=(12, 8), dpi=150)
    pos = nx.spring_layout(g, k=1.8, iterations=100, seed=7)
    nx.draw_networkx_nodes(g, pos, node_color="#2b6cb0", node_size=1400, alpha=0.9, ax=ax)
    nx.draw_networkx_edges(g, pos, edge_color="#4a5568", arrows=True, arrowsize=14, ax=ax)
    nx.draw_networkx_labels(g, pos, font_color="white", font_size=8, font_weight="bold", ax=ax)
    edge_labels = {(u, v): d["label"] for u, v, d in g.edges(data=True)}
    nx.draw_networkx_edge_labels(g, pos, edge_labels=edge_labels, font_size=7.5, ax=ax)

    ax.set_title("Heuro Land & Earth-Observation Ontology Schema", fontsize=13, fontweight="bold")
    ax.axis("off")
    fig.savefig(output_path, bbox_inches="tight")
    if mirror_path:
        mirror_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(mirror_path, bbox_inches="tight")
    plt.close(fig)
    return str(output_path)

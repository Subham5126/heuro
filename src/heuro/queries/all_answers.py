"""Master query engine executing all six assignment questions and generating reports."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import networkx as nx

from heuro.config.settings import Settings
from heuro.database.connection import get_database_connection
from heuro.graph.builder import build_knowledge_graph
from heuro.queries.climate import answer_question_5_observations
from heuro.queries.infrastructure import answer_question_4_infrastructure
from heuro.queries.ownership import answer_question_1_ownership
from heuro.queries.parcel import answer_question_2_area, answer_question_3_administration


def answer_question_6_graph(
    g: nx.MultiDiGraph,
    khasra_no: str,
    viz_path: Path,
    graph_json_path: Path,
) -> dict[str, Any]:
    return {
        "question": "Show the relationship graph for the selected parcel.",
        "khasra_no": khasra_no,
        "node_count": g.number_of_nodes(),
        "edge_count": g.number_of_edges(),
        "nodes": [{"id": n, **attrs} for n, attrs in g.nodes(data=True)],
        "relationships": [
            {"source": u, "target": v, **attrs}
            for u, v, attrs in g.edges(data=True)
        ],
        "graph_visualization_path": str(viz_path),
        "machine_readable_graph_path": str(graph_json_path),
    }


def run_all_questions(settings: Settings) -> dict[str, Any]:
    """Execute all six required questions from the database and knowledge graph."""
    db = get_database_connection(settings)
    khasra = settings.target_khasra
    answers_dir = settings.outputs_dir / "answers"
    answers_dir.mkdir(parents=True, exist_ok=True)

    climate_meta = settings.data_processed_dir / "climate" / "climate_units.json"
    q1 = answer_question_1_ownership(db.engine, khasra)
    q2 = answer_question_2_area(db.engine, khasra)
    q3 = answer_question_3_administration(db.engine, khasra)
    q4 = answer_question_4_infrastructure(db.engine)
    q5 = answer_question_5_observations(db.engine, khasra, climate_meta_path=climate_meta)

    g = build_knowledge_graph(db.engine, khasra)
    viz_path = settings.outputs_dir / "visualizations" / "knowledge_graph.png"
    graph_json_path = settings.outputs_dir / "graphs" / "knowledge_graph.json"
    q6 = answer_question_6_graph(g, khasra, viz_path=viz_path, graph_json_path=graph_json_path)

    outputs = {
        "question_1_owner.json": q1,
        "question_2_area.json": q2,
        "question_3_administration.json": q3,
        "question_4_infrastructure.json": q4,
        "question_5_observations.json": q5,
        "question_6_graph.json": q6,
    }
    for fname, payload in outputs.items():
        (answers_dir / fname).write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    master = {
        "study_area": settings.study_area["village"],
        "target_khasra": khasra,
        "database_mode": db.connection_note,
        "answers": {
            "question_1_ownership": q1,
            "question_2_area": q2,
            "question_3_administration": q3,
            "question_4_infrastructure": q4,
            "question_5_observations": q5,
            "question_6_graph": q6,
        },
    }
    (answers_dir / "all_answers.json").write_text(
        json.dumps(master, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    _write_parcel_report(settings, master)
    return master


def _write_parcel_report(settings: Settings, master: dict[str, Any]) -> Path:
    reports_dir = settings.outputs_dir / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    report_path = reports_dir / "parcel_report.md"

    ans = master["answers"]
    q1 = ans["question_1_ownership"]
    q2 = ans["question_2_area"]
    q3 = ans["question_3_administration"]
    q4 = ans["question_4_infrastructure"]
    q5 = ans["question_5_observations"]
    q6 = ans["question_6_graph"]

    infra_lines = []
    for a in q4["assets"][:10]:
        alt = f" (alt: {a['alt_name']})" if a.get("alt_name") else ""
        infra_lines.append(
            f"- **{a['asset_name']}**{alt} [{a['asset_type']}] — {a['distance_meters']} m "
            f"({a['verification_status']})"
        )

    clim = q5.get("climate", {})
    stats = clim.get("summary_stats", {})
    solar_unit = clim.get("units", {}).get("ALLSKY_SFC_SW_DWN", {}).get("units", "MJ/m^2/day")
    eo_list = q5.get("earth_observation", [])
    eo_status = eo_list[0]["verification_status"] if eo_list else "UNKNOWN"

    md = f"""# Parcel Intelligence Report — Mataur (118661), Khasra {master['target_khasra']}

**Database Mode:** `{master['database_mode']}`

## Q1: Ownership
- **Verification Status:** `{q1.get('verification_status')}`
- **Owners:** {len(q1.get('owners', []))}
- **Notes:** {q1.get('notes', 'Verified from official Bhulekh export.')}

## Q2: Recorded Area & Normalized Units
- **Original Area:** `{q2.get('original_area')}` `{q2.get('original_unit')}`
- **Normalized (ha / m²):** `{q2.get('area_hectares')}` ha / `{q2.get('area_sqm')}` m²
- **Verification Status:** `{q2.get('verification_status')}`
- **Village Total Area (Reference Only):** `{q2.get('village_total_area_hectares_reference')}` ha

## Q3: Administrative Hierarchy
- **Village:** {q3['village']['name_canonical']} ({q3['village']['name_devanagari']}) — Code `{q3['village']['official_code']}`
- **Tehsil:** {q3['tehsil']['name']} — Code `{q3['tehsil']['official_code']}`
- **District:** {q3['district']['name']} — Code `{q3['district']['official_code']}`
- **State:** {q3['state']['name']} — Code `{q3['state']['official_code']}`

## Q4: Nearby Mapped Infrastructure (OSM Overpass)
- **Total Assets Returned:** {q4['total_assets_returned']}
{chr(10).join(infra_lines) if infra_lines else '- None loaded'}

## Q5: NASA Climate & Earth Observation
- **NASA POWER Observations:** {clim.get('observation_count', 0)} days ({clim.get('date_range', {}).get('start')} to {clim.get('date_range', {}).get('end')})
- **Mean Temp (°C):** {stats.get('temp_c_mean')} (Min: {stats.get('temp_c_min')}, Max: {stats.get('temp_c_max')})
- **Total Precip (mm):** {stats.get('precip_mm_total')}
- **Mean Solar Irradiance ({solar_unit}):** {stats.get('solar_kwh_m2_mean')}
- **Earth Observation (NDVI / Land Cover):** `{eo_status}` (GIBS tile reference recorded; authenticated AppEEARS task not executed)

## Q6: Knowledge Graph
- **Nodes:** {q6['node_count']} | **Edges:** {q6['edge_count']}
- **Graph JSON:** `{q6['machine_readable_graph_path']}`
- **Graph Visualization:** `{q6['graph_visualization_path']}`
"""
    report_path.write_text(md, encoding="utf-8")
    return report_path

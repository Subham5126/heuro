"""Command-line interface and end-to-end pipeline orchestration for Heuro."""

from __future__ import annotations

import argparse
import csv
import json
import logging
import uuid
from pathlib import Path
from typing import Any

from heuro.config.settings import Settings, get_settings
from heuro.database.connection import get_database_connection
from heuro.database.loader import init_database, load_processed_to_db
from heuro.extraction.bhulekh import acquire_bhulekh
from heuro.extraction.bhunaksha import acquire_bhunaksha
from heuro.extraction.geodashboard import acquire_geodashboard
from heuro.extraction.nasa_appeears import acquire_nasa_appeears
from heuro.extraction.nasa_power import acquire_nasa_power
from heuro.extraction.osm import acquire_osm
from heuro.graph.builder import build_knowledge_graph
from heuro.graph.exporter import export_knowledge_graph
from heuro.graph.visualizer import render_knowledge_graph_png, render_ontology_diagram_png
from heuro.normalization.administrative import normalize_administrative_hierarchy
from heuro.normalization.climate import normalize_nasa_power
from heuro.normalization.earth_observation import normalize_earth_observation
from heuro.normalization.infrastructure import normalize_osm_infrastructure
from heuro.normalization.owner import normalize_owners
from heuro.normalization.parcel import normalize_parcels
from heuro.ontology.schema import export_ontology
from heuro.provenance.manifest import AcquisitionManifest
from heuro.provenance.tracker import utc_now_iso
from heuro.queries.all_answers import run_all_questions

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("heuro.cli")


def run_acquire(settings: Settings, source: str | None = None) -> dict[str, Any]:
    manifest = AcquisitionManifest(settings.data_raw_dir / "acquisition_manifest.json")
    connectors = {
        "nasa_power": acquire_nasa_power,
        "osm": acquire_osm,
        "geodashboard": acquire_geodashboard,
        "bhulekh": acquire_bhulekh,
        "bhunaksha": acquire_bhunaksha,
        "nasa_appeears": acquire_nasa_appeears,
    }
    targets = [source] if source else list(connectors.keys())
    results: dict[str, Any] = {}
    for name in targets:
        if name not in connectors:
            raise ValueError(f"Unknown source '{name}'. Choose from: {list(connectors.keys())}")
        entry = connectors[name](settings, manifest)
        results[name] = entry.to_dict()
    return results


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fieldnames = list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def run_normalize(settings: Settings) -> dict[str, Any]:
    run_id = str(uuid.uuid4())
    proc = settings.data_processed_dir

    admin, admin_prov = normalize_administrative_hierarchy(settings, run_id)
    parcels, parcel_prov, parcel_stats = normalize_parcels(settings, run_id)
    owners, parcel_owners, owner_prov = normalize_owners(settings, run_id)
    infra, infra_prov, infra_stats = normalize_osm_infrastructure(settings, run_id)
    climate, climate_units, climate_prov, climate_stats = normalize_nasa_power(settings, run_id)
    eo_list, eo_prov = normalize_earth_observation(settings, run_id)

    all_prov = [p.to_dict() for p in (admin_prov + parcel_prov + owner_prov + infra_prov + climate_prov + eo_prov)]

    _write_json(proc / "administrative" / "administrative_hierarchy.json", admin)
    _write_json(proc / "parcels" / "parcels.json", parcels)
    _write_csv(proc / "parcels" / "parcels.csv", parcels)
    _write_json(proc / "owners" / "owners.json", owners)
    _write_json(proc / "owners" / "parcel_owners.json", parcel_owners)
    _write_json(proc / "infrastructure" / "infrastructure.json", infra)
    _write_csv(proc / "infrastructure" / "infrastructure.csv", infra)
    _write_json(proc / "climate" / "climate_observations.json", climate)
    _write_csv(proc / "climate" / "climate_observations.csv", climate)
    _write_json(proc / "climate" / "climate_units.json", climate_units)
    _write_json(proc / "earth_observation" / "earth_observations.json", eo_list)
    _write_json(proc / "provenance.json", all_prov)

    summary = {
        "normalization_run_id": run_id,
        "timestamp": utc_now_iso(),
        "stats": {
            "parcel_stats": parcel_stats,
            "owner_count": len(owners),
            "infrastructure_stats": infra_stats,
            "climate_stats": climate_stats,
            "earth_observation_count": len(eo_list),
            "provenance_records": len(all_prov),
        },
    }
    _write_json(proc / "normalization_summary.json", summary)
    return summary


def run_validate(settings: Settings) -> dict[str, Any]:
    """Generate a data-quality report from actual manifest, processed files, and DB status."""
    proc = settings.data_processed_dir
    manifest_path = settings.data_raw_dir / "acquisition_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {"entries": []}
    norm_summary = (
        json.loads((proc / "normalization_summary.json").read_text(encoding="utf-8"))
        if (proc / "normalization_summary.json").exists()
        else {}
    )
    prov_rows = (
        json.loads((proc / "provenance.json").read_text(encoding="utf-8"))
        if (proc / "provenance.json").exists()
        else []
    )

    status_counts: dict[str, int] = {}
    for p in prov_rows:
        st = p.get("verification_status", "UNKNOWN")
        status_counts[st] = status_counts.get(st, 0) + 1

    latest_by_source: dict[str, str] = {}
    api_failures: list[str] = []
    for e in manifest.get("entries", []):
        sname = e.get("source_name", "unknown")
        st = e.get("status", "UNKNOWN")
        latest_by_source[sname] = st
    for sname, st in latest_by_source.items():
        if st in ("FAILED", "BLOCKED"):
            api_failures.append(f"{sname}: {st}")

    try:
        db = get_database_connection(settings)
        db_status = db.connection_note
    except Exception as exc:
        db_status = f"UNAVAILABLE: {exc}"

    stats = norm_summary.get("stats", {})
    infra_st = stats.get("infrastructure_stats", {})
    parcel_st = stats.get("parcel_stats", {})
    clim_st = stats.get("climate_stats", {})

    report = {
        "generated_at": utc_now_iso(),
        "total_raw_records_acquired": (
            infra_st.get("raw_count", 0) + clim_st.get("raw_count", 0) + parcel_st.get("raw_count", 0)
        ),
        "total_normalized_records": (
            infra_st.get("normalized_count", 0)
            + clim_st.get("normalized_count", 0)
            + parcel_st.get("normalized_count", 0)
            + stats.get("owner_count", 0)
            + stats.get("earth_observation_count", 0)
        ),
        "rejected_records": infra_st.get("rejected_count", 0),
        "duplicate_records_detected": (
            infra_st.get("duplicates_detected", 0) + parcel_st.get("duplicates_detected", 0)
        ),
        "missing_sentinels_converted_to_null": clim_st.get("missing_sentinels_converted", 0),
        "provenance_links_created": len(prov_rows),
        "verification_status_breakdown": status_counts,
        "source_acquisition_statuses": latest_by_source,
        "api_or_portal_limitations": api_failures,
        "database_loading_status": db_status,
    }

    reports_dir = settings.outputs_dir / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    _write_json(reports_dir / "data_quality_report.json", report)
    return report


def run_graph_build(settings: Settings) -> dict[str, Any]:
    onto_paths = export_ontology(settings.ontology_dir, Path(__file__).resolve().parent / "ontology")
    render_ontology_diagram_png(
        settings.ontology_dir / "diagrams" / "ontology_graph.png",
        mirror_path=settings.outputs_dir / "visualizations" / "ontology_graph.png",
    )
    db = get_database_connection(settings)
    g = build_knowledge_graph(db.engine, settings.target_khasra)
    graph_paths = export_knowledge_graph(g, settings.outputs_dir / "graphs")
    viz_path = render_knowledge_graph_png(g, settings.outputs_dir / "visualizations" / "knowledge_graph.png")
    return {
        "ontology": onto_paths,
        "graph_exports": graph_paths,
        "knowledge_graph_png": viz_path,
        "nodes": g.number_of_nodes(),
        "edges": g.number_of_edges(),
    }


def run_all(settings: Settings) -> dict[str, Any]:
    logger.info("=== STEP 1: Acquire Data ===")
    acq = run_acquire(settings)
    logger.info("=== STEP 2: Normalize Data ===")
    norm = run_normalize(settings)
    logger.info("=== STEP 3: Load Database ===")
    db_load = load_processed_to_db(settings)
    logger.info("=== STEP 4: Build Ontology & Knowledge Graph ===")
    graph_res = run_graph_build(settings)
    logger.info("=== STEP 5: Answer Six Questions ===")
    answers = run_all_questions(settings)
    logger.info("=== STEP 6: Data Quality Validation Report ===")
    quality = run_validate(settings)
    return {
        "acquisition": acq,
        "normalization": norm,
        "database": db_load,
        "graph": graph_res,
        "quality_report": quality,
        "answers_summary": {
            "target_khasra": answers["target_khasra"],
            "database_mode": answers["database_mode"],
        },
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="heuro",
        description="Heuro Data Normalization & Knowledge Graph CLI",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    acq_p = sub.add_parser("acquire", help="Acquire raw data from official sources")
    acq_p.add_argument("--source", type=str, default=None, help="Optional single source name")

    sub.add_parser("normalize", help="Normalize raw data into canonical records")
    sub.add_parser("validate", help="Generate data quality and validation report")
    sub.add_parser("db-init", help="Initialize database schema")
    sub.add_parser("db-load", help="Load processed datasets into database")
    sub.add_parser("graph-build", help="Export ontology and build NetworkX knowledge graph")
    sub.add_parser("answer", help="Run all six assignment queries and generate reports")
    sub.add_parser("run-all", help="Execute full end-to-end pipeline")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    settings = get_settings()

    if args.command == "acquire":
        res = run_acquire(settings, source=args.source)
    elif args.command == "normalize":
        res = run_normalize(settings)
    elif args.command == "validate":
        res = run_validate(settings)
    elif args.command == "db-init":
        db = init_database(settings)
        res = {"database_mode": db.connection_note, "dialect": db.dialect}
    elif args.command == "db-load":
        res = load_processed_to_db(settings)
    elif args.command == "graph-build":
        res = run_graph_build(settings)
    elif args.command == "answer":
        res = run_all_questions(settings)
    elif args.command == "run-all":
        res = run_all(settings)
    else:
        parser.print_help()
        return 1

    print(json.dumps(res, indent=2, default=str, ensure_ascii=False))
    return 0

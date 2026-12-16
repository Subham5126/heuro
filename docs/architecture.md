# System Architecture — Heuro Data Normalization & Knowledge Graph Challenge

## Overview

The system implements a reproducible, provenance-tracked pipeline that acquires public land, geospatial, infrastructure, and Earth-observation data for **Mataur village (code `118661`), Sardhana tehsil (`00732`), Meerut district (`138`), Uttar Pradesh (`09`)**, normalizes it into a canonical relational/spatial schema, models its semantics via an OWL/RDF ontology, constructs a NetworkX knowledge graph, and answers the six assessment questions directly from the database and graph.

## Layered Architecture

```
SOURCE SYSTEMS
  ├── UP Bhulekh (https://upbhulekh.gov.in/) [Interactive/CAPTCHA]
  ├── UP BhuNaksha (https://upbhunaksha.gov.in/) [Interactive/Session]
  ├── UP GeoDashboard (public_report?distCode=138&tehsilCode=00732)
  ├── NASA POWER Daily Point API (2026-10-01 to 2026-10-31)
  ├── NASA AppEEARS / GIBS (Catalog + WMTS Reference)
  └── OpenStreetMap Overpass API (5 km radius around 29.137756, 77.716220)
        │
        ▼
DATA ACQUISITION LAYER (src/heuro/extraction/)
  - Retries with exponential backoff, HTTP validation, timeouts
  - Duplicate download protection via SHA-256 checksums
  - Machine-readable acquisition_manifest.json
        │
        ▼
RAW DATA STORAGE (data/raw/)
  - Untouched source payloads (JSON, HTML)
  - Official import templates (data/templates/) for interactive portals
        │
        ▼
VALIDATION & NORMALIZATION ENGINE (src/heuro/normalization/)
  - Administrative canonicalization (Mataur / मटौर / MATAUR -> Mataur)
  - Khasra & Area normalization (1 ha = 10,000 m²)
  - Highway alias normalization (NH-334 <-> NH-58)
  - NASA POWER sentinel conversion (-999 -> NULL per header.fill_value)
  - Geometry & CRS validation (WGS84 EPSG:4326)
        │
        ▼
CANONICAL DATABASE (PostgreSQL + PostGIS / SQLite Fallback)
  - 13 normalized tables (states -> districts -> tehsils -> villages -> parcels -> owners, etc.)
  - Provenance & extraction_runs lineage tables
  - Spatial GIST indexes & ST_Distance(geography) queries
        │
        ├──────────────────────────────┐
        ▼                              ▼
ONTOLOGY ENGINE                KNOWLEDGE GRAPH ENGINE
(src/heuro/ontology/)          (src/heuro/graph/)
  - 14 classes, 7 obj props      - NetworkX MultiDiGraph built from DB
  - ontology.json & .ttl         - GraphML, JSON, RDF/Turtle, PNG exports
        │                              │
        └──────────────┬───────────────┘
                       ▼
                 QUERY ENGINE (src/heuro/queries/)
                       │
                       ▼
           SIX REQUIRED ANSWERS + REPORTS
           (outputs/answers/*.json, outputs/reports/parcel_report.md)
```

## Design Decisions

1. **Strict Separation of Raw vs. Processed Data**: Raw files in `data/raw/` are never mutated; every normalization run writes deterministic outputs to `data/processed/`.
2. **Honest Verification Statuses**: Every important field carries `VERIFIED`, `DERIVED`, `ESTIMATED`, `UNKNOWN`, or `BLOCKED`. Interactive portals protected by CAPTCHA/session controls (UP Bhulekh, UP BhuNaksha) and unauthenticated AppEEARS rasters are explicitly marked `BLOCKED` rather than fabricated.
3. **PostgreSQL + PostGIS Primary, SQLite Fallback**: Production-grade DDL (`sql/schema.sql`, `sql/indexes.sql`) targets PostGIS 16-3.4 via Docker Compose, while `ALLOW_SQLITE_FALLBACK=true` allows local execution and testing when Docker is not running.

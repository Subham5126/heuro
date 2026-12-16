# Recruiter & Technical Interview Presentation Guide (3–5 Minutes)

## 30-Second Recruiter Elevator Pitch

> "I built an end-to-end data normalization, spatial database, and knowledge graph pipeline for a real Indian land parcel study area in Mataur village, Meerut, Uttar Pradesh. It ingests heterogeneous public datasets—NASA POWER agroclimatology, OpenStreetMap infrastructure, NASA AppEEARS/GIBS, and Uttar Pradesh land portals—normalizes scripts, units, highway aliases, and missing sentinels into a PostgreSQL/PostGIS canonical schema with full field-level provenance, models the domain in an OWL/RDF ontology, and answers six spatial and analytical questions via a NetworkX knowledge graph and SQL query engine."

---

## 3–5 Minute Live Presentation Sequence

### PART 1 — PROBLEM STATEMENT (~30 seconds)
- **What problem this solves:** Land intelligence requires combining cadastral records, administrative hierarchies, physical infrastructure, climate, and satellite observations.
- **Why separate sources create difficulties:** Different identifiers (`Mataur` vs `मटौर` vs `118661`), highway aliases (`NH-334` vs `NH-58`), inconsistent units (hectares vs m², `-999` climate sentinels), and interactive government portals with CAPTCHA/session gates.
- **Why normalization & knowledge graphs help:** Normalization creates one canonical source of truth; the knowledge graph connects entities semantically across domains so multi-hop questions can be answered explainably.

### PART 2 — ARCHITECTURE (~45 seconds)
```
[UP Portals / NASA POWER / NASA GIBS / OSM Overpass]
                       │
                       ▼ (Retries, Checksums, Manifest)
               [data/raw/ (Untouched)]
                       │
                       ▼ (Scripts, Units, Aliases, Sentinels)
            [data/processed/ + Provenance]
                       │
                       ▼
        [PostgreSQL + PostGIS (13 Tables)]
              ┌────────┴────────┐
              ▼                 ▼
     [OWL/RDF Ontology]  [NetworkX Knowledge Graph]
              └────────┬────────┘
                       ▼
        [Query Engine -> 6 JSON Answers + Report]
```

### PART 3 — LIVE DATA DEMONSTRATION (~90 seconds)
Run these exact commands from `HeuroChallenge/`:
```powershell
# 1. Inspect raw acquired NASA POWER data
Get-Content data\raw\nasa_power\nasa_power_20261001_20261031.json -TotalCount 25

# 2. Inspect normalized infrastructure & climate records
Get-Content data\processed\infrastructure\infrastructure.csv -TotalCount 10
Get-Content data\processed\climate\climate_observations.csv -TotalCount 10

# 3. Inspect provenance & data quality report
Get-Content outputs\reports\data_quality_report.json

# 4. Run the query engine for all 6 questions
.venv\Scripts\python.exe -m heuro answer
```
Show the generated files:
- `outputs/visualizations/knowledge_graph.png`
- `ontology/diagrams/ontology_graph.png`
- `outputs/reports/parcel_report.md`

### PART 4 — SIX ASSIGNMENT QUESTIONS (~45 seconds)
Walk through `outputs/answers/all_answers.json`:
1. **Q1 (Ownership):** Explicitly `BLOCKED` due to UP Bhulekh CAPTCHA/session controls (with official CSV/JSON import template ready—never fabricated).
2. **Q2 (Area):** `BLOCKED` until official Bhulekh export is supplied; village reference area `489.94 ha` kept strictly separate.
3. **Q3 (Administration):** `VERIFIED` — Mataur (`मटौर`, `118661`) -> Sardhana (`00732`) -> Meerut (`138`) -> Uttar Pradesh (`09`).
4. **Q4 (Infrastructure):** `VERIFIED` / `DERIVED` — Real OSM assets within 5 km (e.g., NH-334 with `NH-58` alias, Daurala station, canals/waterways) with Haversine/PostGIS distances.
5. **Q5 (Climate & EO):** `VERIFIED` — 31 days of NASA POWER data (Oct 1–31, 2026); AppEEARS parcel-level NDVI honestly marked `BLOCKED` without Earthdata credentials, with GIBS tile reference recorded.
6. **Q6 (Knowledge Graph):** Live node/edge counts and exported GraphML, JSON, Turtle, and PNG.

### PART 5 — TECHNICAL DECISIONS (~45 seconds)
- **Why PostgreSQL?** ACID compliance, strong foreign-key constraints, JSONB support for raw OSM tags, and industry-standard relational modeling.
- **Why PostGIS?** Native spatial types (`geometry(Geometry, 4326)`), GIST spatial indexes, and accurate metric `ST_Distance(geom::geography, ...)` calculations.
- **Why NetworkX?** Lightweight, Python-native graph construction directly from SQL rows with clean export to GraphML, JSON, and Matplotlib, paired with `rdflib` for W3C RDF/Turtle.
- **Why an Ontology vs. Knowledge Graph?** The ontology (`ontology.ttl`) is the *schema* (classes & allowed relationships); the knowledge graph (`knowledge_graph.ttl`) is the *instantiated data* populated from verified DB rows.
- **Why raw data must remain unchanged:** Reproducibility and auditability—if a normalization rule changes, you can re-run from untouched raw files verified by SHA-256 checksums.
- **Why data provenance matters:** Every normalized value links back to its source URL, access timestamp, transformation rule, and verification status (`VERIFIED`, `DERIVED`, `ESTIMATED`, `UNKNOWN`, `BLOCKED`).

### PART 6 — CLOSING (~30 seconds)
- **Implemented:** Full modular Python CLI, 13-table PostGIS schema, real NASA POWER & OSM acquisition, ontology + NetworkX graph, 6-question query engine, and Pytest suite.
- **Known Limitations:** UP Bhulekh/BhuNaksha interactive CAPTCHA/session gates and unauthenticated AppEEARS rasters are honestly surfaced as `BLOCKED` with ready import templates.
- **Future Extensions:** Automated AppEEARS job polling when Earthdata credentials are provided, and multi-parcel village-wide graph expansion.

---

## 15 Likely Technical Interview Questions & Answers

1. **How did you handle missing or sentinel values in NASA POWER?**
   We inspect `header.fill_value` (`-999.0`) from the API response metadata and convert matching sentinels to `NULL` (`None`) while preserving raw values in `*_raw` columns.
2. **Why didn't you scrape UP Bhulekh by bypassing the CAPTCHA?**
   Bypassing CAPTCHA or access controls violates ethical engineering and assessment rules. Instead, we documented the exact limitation, marked ownership/area `BLOCKED`, and built `data/templates/` for official record import.
3. **How do you distinguish a parcel polygon from a village centroid?**
   `parcels.geometry_source_type` explicitly stores `VERIFIED_PARCEL_POLYGON` or `APPROXIMATE_VILLAGE_CENTROID`, and distance provenance records which geometry was used.
4. **Why not store everything in one flat table?**
   A normalized 13-table schema enforces relational cardinality (1 village -> N parcels, N:M parcels <-> owners), prevents update anomalies, and keeps provenance decoupled.
5. **How do you handle highway aliases like NH-58 and NH-334?**
   Our normalizer maps known ref/name variants (`NH334`, `NH-58`, etc.) to canonical `NH-334` while preserving `NH-58` in `alt_name` so neither identifier is lost.
6. **How are geographic distances calculated?**
   In PostGIS via `ST_Distance(p.geom::geography, i.geom::geography)` (WGS84 spheroid in metres), and in Python via WGS84 Haversine distance.
7. **Why did you preserve both Devanagari (`मटौर`) and Latin (`Mataur`)?**
   Government land records use Devanagari while global datasets use Latin; preserving both prevents lossy transliteration and supports multilingual queries.
8. **How do you prevent duplicate downloads?**
   Each connector computes SHA-256 checksums and compares against existing raw files, logging duplicate skips in `acquisition_manifest.json`.
9. **What happens if one API fails during `run-all`?**
   Each connector catches and logs failures into the manifest (`FAILED` or `BLOCKED`) without halting downstream normalization of successfully acquired sources.
10. **How do you prevent silent merging of parcel owners?**
    Owner IDs hash `(village_code, khata_no, normalized_name)` and never fuzzy-merge similar names.
11. **Why use `1 hectare = 10,000 m²` and refuse unverified `bigha` conversions?**
    `Bigha` varies significantly by district/tehsil in Uttar Pradesh; converting without a verified local factor would introduce silent numerical errors.
12. **How does your test suite separate unit, integration, and live API tests?**
    Unit tests use isolated logic; integration tests use clearly labeled synthetic fixtures in `tmp_path`; live network and PostgreSQL tests use `@pytest.mark.live_api` and `@pytest.mark.postgres`.
13. **What is the difference between `knowledge_graph.graphml` and `knowledge_graph.ttl`?**
    GraphML is an XML property-graph format for tools like Gephi/NetworkX; `.ttl` (Turtle) is a W3C RDF triple format aligned with our OWL ontology.
14. **How would this scale to 10,000 parcels?**
    Batch SQLAlchemy upserts (`ON CONFLICT DO UPDATE`), PostGIS GIST spatial indexes, and filtering graph subgraphs per parcel/village.
15. **How is configuration externalized?**
    All credentials, target Khasra, date ranges, and search radii live in `.env` and `src/heuro/config/study_area.json`.

---

## 5 Challenging Follow-Up Questions

1. *If two UP Bhulekh records list the same person with slightly different Hindi spellings, how would you handle entity resolution safely?* (Answer: Flag as candidate match for human review using edit distance + father/khata context, never auto-merge.)
2. *How would you handle a parcel polygon in EPSG:32643 (UTM Zone 43N) vs EPSG:4326?* (Answer: Detect CRS from GeoJSON/shapefile metadata, validate bounds, and `ST_Transform` / `pyproj` to EPSG:4326 for storage and geography/UTM for metric area.)
3. *If NASA POWER returns partial days with `-999` for `ALLSKY_SFC_SW_DWN`, how should monthly averages behave?* (Answer: Exclude `NULL`s from the denominator and report `valid_days / total_days`.)
4. *How would you version schema migrations in production?* (Answer: Introduce Alembic migrations alongside `sql/schema.sql`.)
5. *How would you query the RDF graph using SPARQL?* (Answer: Load `ontology.ttl` + `knowledge_graph.ttl` into an `rdflib.Graph` or triple store like Fuseki and run `SELECT` queries over `heuro:` predicates.)

---

## Common Mistakes to Avoid While Presenting

- **Never claim** UP Bhulekh ownership or BhuNaksha polygon was retrieved automatically if it was `BLOCKED`.
- **Never confuse** GIBS visual map tiles with validated parcel-level NDVI.
- **Never confuse** the village area (`489.94 ha`) with the parcel's recorded area.
- **Never claim** PostgreSQL/PostGIS integration tests passed if Docker was not running during the demo.

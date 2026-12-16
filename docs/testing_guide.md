# Testing Guide

## Test Categories

1. **Unit Tests (`tests/unit/`)**
   - `test_normalization.py`: Village standardization (`Mataur` / `मटौर` / `MATAUR`), Khasra separator normalization (`798 / 1` -> `798/1`), duplicate parcel detection, area conversions (`1 ha = 10,000 m²`), missing/bigha handling, NASA POWER `-999` sentinel conversion, highway alias normalization (`NH-334` <-> `NH-58`), geometry validation, Haversine distance.
   - `test_provenance_and_graph.py`: Provenance record serialization, NetworkX graph node and edge generation from an in-memory SQLite database.
2. **Integration Tests (`tests/integration/test_pipeline_integration.py`)**
   - End-to-end pipeline test using clearly labeled synthetic fixtures (`conftest.py`): normalization -> SQLite load -> ontology & graph export -> six-question answer generation -> validation report.
   - `postgres` marked test: live PostgreSQL + PostGIS connectivity check (`SELECT PostGIS_Version()`).
   - `live_api` marked test: live NASA POWER API connectivity check.

## Running Tests

```powershell
# Run all offline unit + integration tests
.venv\Scripts\python.exe -m pytest -m "not live_api and not postgres" -v

# Run including live API tests
.venv\Scripts\python.exe -m pytest -m "not postgres" -v

# Run full suite (when Docker PostGIS is running)
.venv\Scripts\python.exe -m pytest -v
```

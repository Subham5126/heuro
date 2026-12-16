# Ontology Explanation — Heuro Land & Geospatial Knowledge Graph

## Overview

The ontology (`ontology/ontology.ttl` and `ontology/ontology.json`) formally defines the domain vocabulary for Indian cadastral land parcels, administrative divisions, nearby physical infrastructure, agroclimatology, Earth observation, and data provenance.

## Classes (14)

| Class | Parent | Description |
|---|---|---|
| `State` | `owl:Class` | Top-level state (`Uttar Pradesh`, code `09`) |
| `District` | `owl:Class` | District (`Meerut`, code `138`) |
| `Tehsil` | `owl:Class` | Sub-district revenue division (`Sardhana`, code `00732`) |
| `Village` | `owl:Class` | Revenue village (`Mataur` / `मटौर`, code `118661`) |
| `Parcel` | `owl:Class` | Cadastral land parcel |
| `Khasra` | `owl:Class` | Survey plot identifier |
| `Owner` | `owl:Class` | Recorded landholder |
| `Infrastructure` | `owl:Class` | Base class for nearby mapped physical assets |
| `Road` | `Infrastructure` | Highway/road segment |
| `RailwayStation` | `Infrastructure` | Railway station or halt |
| `WaterBody` | `Infrastructure` | Canal, distributary, river, or drain |
| `ClimateObservation` | `owl:Class` | Daily NASA POWER meteorological record |
| `SatelliteObservation` | `owl:Class` | NASA AppEEARS / GIBS observation metadata |
| `DataSource` | `owl:Class` | Authoritative upstream data provider |

## Object Properties

- `Parcel -> owned_by -> Owner`
- `Parcel -> has_khasra -> Khasra`
- `Parcel -> located_in -> Village`
- `Village -> located_in -> Tehsil`
- `Tehsil -> located_in -> District`
- `District -> located_in -> State`
- `Parcel -> near -> Infrastructure`
- `Parcel -> has_climate_observation -> ClimateObservation`
- `Parcel -> observed_in -> SatelliteObservation`
- `Entity -> sourced_from -> DataSource`

## Data Properties

`parcel_id`, `khasra_no`, `area_hectares`, `latitude`, `longitude`, `owner_name`, `observation_date`, `temperature`, `precipitation`, `solar_irradiance`, `source_url`.

## Ontology vs. Knowledge Graph

- The **Ontology** is the schema/TBox: it defines *what types of things and relationships can exist*.
- The **Knowledge Graph** is the instance graph/ABox: it populates those classes and relationships from actual verified database records (e.g., `Parcel:118661_798 -> located_in -> Village:118661`).

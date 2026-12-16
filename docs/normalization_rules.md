# Normalization Rules & Actual Examples

Every normalization rule follows the format: **Original Value -> Normalized Value -> Rule -> Reason -> Source**.

| Domain | Original Value (Actual) | Normalized Value | Rule | Reason | Source |
|---|---|---|---|---|---|
| Administrative | `मटौर` / `MATAUR` / `Mataur` | `Mataur` | `normalize_village_name()` (Unicode NFC + variant map) | Unify multilingual/case variants while preserving `village_name_devanagari = मटौर` and code `118661` | Study Area / UP GeoDashboard |
| Parcel / Khasra | `798 / 1` (example rule) / `798` | `798/1` / `798` | `normalize_khasra_number()` (strip whitespace around `/` and `-`) | Prevent false mismatches due to spacing while never merging distinct sub-plots | UP Bhulekh (`data/templates/bhulekh_export_template.csv`) |
| Area | `None` (UP Bhulekh CAPTCHA-blocked) | `NULL` (`BLOCKED`) | `normalize_area()` (`1 ha = 10,000 m²`; refuse unverified `bigha`) | Never fabricate parcel area or confuse parcel area with village area (`489.94 ha`) | UP Bhulekh (`https://upbhulekh.gov.in/`) |
| Infrastructure | `Eastern Dedicated Freight Corridor` (`old_name: Eastern DFC`) | `asset_name: Eastern Dedicated Freight Corridor`, `alt_name: Eastern DFC` | `normalize_osm_infrastructure()` | Preserve official and alternate names across multi-segment OSM ways (`33` duplicates merged) | OSM Overpass (`data/raw/osm/osm_overpass_5000m.json`) |
| Highway Alias | `NH-58` / `NH334` | `NH-334` (`alt_name: NH-58`) | `normalize_highway_aliases()` | Maintain continuity between historical (`NH-58`) and current (`NH-334`) highway designations | OSM Overpass |
| Climate (NASA POWER) | `T2M: 25.38`, `PRECTOTCORR: 0.0`, `ALLSKY_SFC_SW_DWN: 19.67` (`20261001`) | `observation_date: 2026-10-01`, `temp_c: 25.38`, `precip_mm: 0.0`, `solar_kwh_m2: 19.67` (raw unit `MJ/m^2/day`) | `normalize_nasa_power()` + `fill_value = -999.0 -> NULL` | Standardize ISO dates and convert confirmed missing sentinels to `NULL` (`0` sentinels in baseline Oct 2026) | NASA POWER (`data/raw/nasa_power/nasa_power_20261001_20261031.json`) |
| Earth Observation | `193` AppEEARS products (`7` relevant), no Earthdata token | `ndvi_value: NULL`, `land_cover_class: NULL`, `status: BLOCKED` | `normalize_earth_observation()` | Never fabricate NDVI or confuse GIBS visual tile URLs with validated parcel-level NDVI | NASA AppEEARS / GIBS |

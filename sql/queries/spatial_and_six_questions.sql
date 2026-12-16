-- Reference PostGIS Spatial & Analytical Queries for the Six Assignment Questions

-- Q1: Parcel Ownership
SELECT p.parcel_id, p.khasra_no_normalized, o.owner_name_normalized, o.owner_name_script,
       o.source_name, o.verification_status
FROM parcels p
LEFT JOIN parcel_owners po ON p.parcel_id = po.parcel_id
LEFT JOIN owners o ON po.owner_id = o.owner_id
WHERE p.khasra_no_normalized = :khasra_no;

-- Q2: Recorded Area & Normalized Units
SELECT parcel_id, khasra_no_normalized, original_area, original_unit,
       area_hectares, area_sqm, conversion_method, source_name, verification_status
FROM parcels
WHERE khasra_no_normalized = :khasra_no;

-- Q3: Administrative Hierarchy
SELECT v.village_name_canonical, v.village_name_devanagari, v.village_code,
       t.tehsil_name, t.tehsil_code,
       d.district_name, d.district_code,
       s.state_name, s.state_code
FROM parcels p
JOIN villages v ON p.village_code = v.village_code
JOIN tehsils t ON v.tehsil_code = t.tehsil_code
JOIN districts d ON t.district_code = d.district_code
JOIN states s ON d.state_code = s.state_code
WHERE p.khasra_no_normalized = :khasra_no;

-- Q4: Nearby Mapped Infrastructure using PostGIS ST_Distance(geography)
SELECT i.asset_id, i.asset_name, i.alt_name, i.asset_type,
       ROUND(ST_Distance(p.geom::geography, i.geom::geography)::numeric, 2) AS postgis_distance_m,
       p.geometry_source_type, i.source_name, i.verification_status
FROM parcels p
CROSS JOIN infrastructure i
WHERE p.khasra_no_normalized = :khasra_no
ORDER BY postgis_distance_m ASC
LIMIT 25;

-- Q5: NASA Climate & Earth Observation Summary
SELECT c.observation_date, c.temp_c, c.precip_mm, c.solar_kwh_m2,
       c.source_name, c.verification_status
FROM climate_observations c
JOIN parcels p ON c.parcel_id = p.parcel_id
WHERE p.khasra_no_normalized = :khasra_no
ORDER BY c.observation_date;

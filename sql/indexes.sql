-- Spatial (GIST) and Relational Indexes for Heuro Knowledge Graph Database

CREATE INDEX IF NOT EXISTS idx_villages_centroid_geom ON villages USING GIST (centroid_geom);
CREATE INDEX IF NOT EXISTS idx_parcels_geom ON parcels USING GIST (geom);
CREATE INDEX IF NOT EXISTS idx_infrastructure_geom ON infrastructure USING GIST (geom);

CREATE INDEX IF NOT EXISTS idx_parcels_village_khasra ON parcels (village_code, khasra_no_normalized);
CREATE INDEX IF NOT EXISTS idx_infrastructure_type ON infrastructure (asset_type);
CREATE INDEX IF NOT EXISTS idx_infrastructure_dist ON infrastructure (distance_meters);
CREATE INDEX IF NOT EXISTS idx_climate_parcel_date ON climate_observations (parcel_id, observation_date);
CREATE INDEX IF NOT EXISTS idx_provenance_entity ON provenance (entity_type, entity_id);
CREATE INDEX IF NOT EXISTS idx_provenance_status ON provenance (verification_status);

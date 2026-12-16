"""SQLAlchemy ORM models for the canonical relational schema."""

from __future__ import annotations

from sqlalchemy import Column, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


class DataSource(Base):
    __tablename__ = "data_sources"
    source_name = Column(String(100), primary_key=True)
    source_url = Column(Text, nullable=False)
    description = Column(Text)
    last_status = Column(String(32), nullable=False)
    last_accessed_at = Column(String(64))


class ExtractionRun(Base):
    __tablename__ = "extraction_runs"
    extraction_run_id = Column(String(64), primary_key=True)
    source_name = Column(String(100), ForeignKey("data_sources.source_name"), nullable=False)
    started_at = Column(String(64), nullable=False)
    status = Column(String(32), nullable=False)
    raw_file_path = Column(Text)
    sha256 = Column(String(64))
    record_count = Column(Integer)
    notes = Column(Text)


class State(Base):
    __tablename__ = "states"
    state_code = Column(String(10), primary_key=True)
    state_name = Column(String(150), nullable=False)


class District(Base):
    __tablename__ = "districts"
    district_code = Column(String(10), primary_key=True)
    district_name = Column(String(150), nullable=False)
    state_code = Column(String(10), ForeignKey("states.state_code"), nullable=False)


class Tehsil(Base):
    __tablename__ = "tehsils"
    tehsil_code = Column(String(16), primary_key=True)
    tehsil_name = Column(String(150), nullable=False)
    district_code = Column(String(10), ForeignKey("districts.district_code"), nullable=False)


class Village(Base):
    __tablename__ = "villages"
    village_code = Column(String(20), primary_key=True)
    village_name_canonical = Column(String(150), nullable=False)
    village_name_original = Column(String(150))
    village_name_devanagari = Column(String(150))
    tehsil_code = Column(String(16), ForeignKey("tehsils.tehsil_code"), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    recorded_area_hectares = Column(Float)
    recorded_area_sqm = Column(Float)


class Parcel(Base):
    __tablename__ = "parcels"
    parcel_id = Column(String(64), primary_key=True)
    village_code = Column(String(20), ForeignKey("villages.village_code"), nullable=False)
    khasra_no_original = Column(String(64))
    khasra_no_normalized = Column(String(64), nullable=False)
    khata_no = Column(String(64))
    original_area = Column(Float)
    original_unit = Column(String(32))
    area_hectares = Column(Float)
    area_sqm = Column(Float)
    conversion_method = Column(Text)
    latitude = Column(Float)
    longitude = Column(Float)
    geometry_wkt = Column(Text)
    geometry_source_type = Column(String(64), nullable=False)
    verification_status = Column(String(32), nullable=False)
    source_name = Column(String(100), ForeignKey("data_sources.source_name"))
    notes = Column(Text)


class Owner(Base):
    __tablename__ = "owners"
    owner_id = Column(String(64), primary_key=True)
    owner_name_original = Column(Text, nullable=False)
    owner_name_script = Column(Text)
    owner_name_normalized = Column(Text, nullable=False)
    owner_type = Column(String(64), default="UNKNOWN")
    source_name = Column(String(100), ForeignKey("data_sources.source_name"))
    verification_status = Column(String(32), nullable=False)


class ParcelOwner(Base):
    __tablename__ = "parcel_owners"
    parcel_id = Column(String(64), ForeignKey("parcels.parcel_id", ondelete="CASCADE"), primary_key=True)
    owner_id = Column(String(64), ForeignKey("owners.owner_id", ondelete="CASCADE"), primary_key=True)


class Infrastructure(Base):
    __tablename__ = "infrastructure"
    asset_id = Column(String(64), primary_key=True)
    osm_id = Column(String(64), nullable=False)
    asset_name = Column(Text, nullable=False)
    alt_name = Column(Text)
    asset_type = Column(String(64), nullable=False)
    osm_tags = Column(Text)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    distance_meters = Column(Float)
    distance_method = Column(Text)
    source_name = Column(String(100), ForeignKey("data_sources.source_name"))
    verification_status = Column(String(32), nullable=False)


class ClimateObservation(Base):
    __tablename__ = "climate_observations"
    __table_args__ = (UniqueConstraint("parcel_id", "observation_date", name="uq_parcel_obs_date"),)

    observation_id = Column(String(64), primary_key=True)
    parcel_id = Column(String(64), ForeignKey("parcels.parcel_id", ondelete="CASCADE"), nullable=False)
    observation_date = Column(String(16), nullable=False)
    temp_c = Column(Float)
    precip_mm = Column(Float)
    solar_kwh_m2 = Column(Float)
    temp_c_raw = Column(Float)
    precip_mm_raw = Column(Float)
    solar_kwh_m2_raw = Column(Float)
    source_name = Column(String(100), ForeignKey("data_sources.source_name"))
    verification_status = Column(String(32), nullable=False)


class SatelliteObservation(Base):
    __tablename__ = "satellite_observations"
    eo_id = Column(String(64), primary_key=True)
    parcel_id = Column(String(64), ForeignKey("parcels.parcel_id", ondelete="CASCADE"), nullable=False)
    observation_period = Column(String(64), nullable=False)
    ndvi_value = Column(Float)
    land_cover_class = Column(Text)
    elevation_m = Column(Float)
    gibs_tile_reference_url = Column(Text)
    source_name = Column(String(100), ForeignKey("data_sources.source_name"))
    verification_status = Column(String(32), nullable=False)
    notes = Column(Text)


class Provenance(Base):
    __tablename__ = "provenance"
    provenance_id = Column(String(64), primary_key=True)
    entity_type = Column(String(64), nullable=False)
    entity_id = Column(String(128), nullable=False)
    field_name = Column(String(128), nullable=False)
    source_name = Column(String(100), nullable=False)
    source_url = Column(Text, nullable=False)
    access_date = Column(String(64), nullable=False)
    source_record_id = Column(String(128))
    original_value = Column(Text)
    normalized_value = Column(Text)
    transformation_rule = Column(Text, nullable=False)
    extraction_run_id = Column(String(64), nullable=False)
    verification_status = Column(String(32), nullable=False)

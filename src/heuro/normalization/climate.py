"""NASA POWER daily climate observation normalization."""

from __future__ import annotations

import json
from typing import Any

from heuro.config.settings import Settings
from heuro.provenance.tracker import ProvenanceRecord, VerificationStatus, utc_now_iso


def normalize_nasa_power(
    settings: Settings,
    extraction_run_id: str,
) -> tuple[list[dict[str, Any]], dict[str, Any], list[ProvenanceRecord], dict[str, int]]:
    """Normalize NASA POWER JSON into structured daily records with sentinel-to-NULL handling."""
    now = utc_now_iso()
    prov: list[ProvenanceRecord] = []
    stats = {"raw_count": 0, "normalized_count": 0, "missing_sentinels_converted": 0}

    raw_file = (
        settings.data_raw_dir
        / "nasa_power"
        / f"nasa_power_{settings.climate_start_date}_{settings.climate_end_date}.json"
    )
    if not raw_file.exists():
        return [], {}, prov, stats

    payload = json.loads(raw_file.read_text(encoding="utf-8"))
    header = payload.get("header", {})
    fill_value = header.get("fill_value", -999.0)
    param_meta = payload.get("parameters", {})
    param_data = payload.get("properties", {}).get("parameter", {})

    t2m_map = param_data.get("T2M", {})
    precip_map = param_data.get("PRECTOTCORR", {})
    solar_map = param_data.get("ALLSKY_SFC_SW_DWN", {})

    all_dates = sorted(set(t2m_map.keys()) | set(precip_map.keys()) | set(solar_map.keys()))
    stats["raw_count"] = len(all_dates)

    village_code = str(settings.study_area["village"]["code"])
    parcel_id = f"{village_code}_{settings.target_khasra}"

    def _clean_val(raw_val: Any) -> float | None:
        if raw_val is None:
            return None
        fval = float(raw_val)
        if fill_value is not None and fval == float(fill_value):
            stats["missing_sentinels_converted"] += 1
            return None
        return fval

    records: list[dict[str, Any]] = []
    for d_str in all_dates:
        iso_date = f"{d_str[:4]}-{d_str[4:6]}-{d_str[6:8]}"
        t2m_raw = t2m_map.get(d_str)
        precip_raw = precip_map.get(d_str)
        solar_raw = solar_map.get(d_str)

        t2m_clean = _clean_val(t2m_raw)
        precip_clean = _clean_val(precip_raw)
        solar_clean = _clean_val(solar_raw)

        obs_id = f"CLIM_{parcel_id}_{d_str}"
        records.append(
            {
                "observation_id": obs_id,
                "parcel_id": parcel_id,
                "observation_date": iso_date,
                "temp_c": t2m_clean,
                "precip_mm": precip_clean,
                "solar_kwh_m2": solar_clean,
                "temp_c_raw": t2m_raw,
                "precip_mm_raw": precip_raw,
                "solar_kwh_m2_raw": solar_raw,
                "fill_value_sentinel": fill_value,
                "source_name": "nasa_power",
                "source_url": "https://power.larc.nasa.gov/api/temporal/daily/point",
                "verification_status": VerificationStatus.VERIFIED.value,
            }
        )

    stats["normalized_count"] = len(records)

    units_meta = {
        "T2M": {
            "units": param_meta.get("T2M", {}).get("units", "C"),
            "longname": param_meta.get("T2M", {}).get("longname", "Temperature at 2 Meters"),
        },
        "PRECTOTCORR": {
            "units": param_meta.get("PRECTOTCORR", {}).get("units", "mm/day"),
            "longname": param_meta.get("PRECTOTCORR", {}).get("longname", "Precipitation Corrected"),
        },
        "ALLSKY_SFC_SW_DWN": {
            "units": param_meta.get("ALLSKY_SFC_SW_DWN", {}).get("units", "kW-hr/m^2/day"),
            "longname": param_meta.get("ALLSKY_SFC_SW_DWN", {}).get("longname", "All Sky Surface Shortwave Downward Irradiance"),
        },
        "fill_value_sentinel": fill_value,
    }

    if records:
        prov.append(
            ProvenanceRecord(
                entity_type="ClimateObservation",
                entity_id=f"CLIM_{parcel_id}_{settings.climate_start_date}_{settings.climate_end_date}",
                field_name="T2M,PRECTOTCORR,ALLSKY_SFC_SW_DWN",
                source_name="nasa_power",
                source_url=records[0]["source_url"],
                access_date=now,
                source_record_id=f"{settings.climate_start_date}-{settings.climate_end_date}",
                original_value=f"fill_value={fill_value}, count={len(records)}",
                normalized_value=f"sentinels_converted={stats['missing_sentinels_converted']}",
                transformation_rule="convert_fill_value_sentinel_to_null_per_api_header",
                extraction_run_id=extraction_run_id,
                verification_status=VerificationStatus.VERIFIED,
            )
        )

    return records, units_meta, prov, stats

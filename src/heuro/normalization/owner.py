"""Owner normalization without silent merging or identity inference."""

from __future__ import annotations

import csv
import hashlib
import json
import unicodedata
from typing import Any

from heuro.config.settings import Settings
from heuro.normalization.parcel import normalize_khasra_number
from heuro.normalization.validators import clean_whitespace
from heuro.provenance.tracker import ProvenanceRecord, VerificationStatus, utc_now_iso


def make_owner_id(village_code: str, khata_no: str | None, owner_name: str) -> str:
    raw = f"{village_code}|{khata_no or ''}|{owner_name}"
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]
    return f"OWN_{digest}"


def normalize_owner_name(name: str | None) -> str | None:
    if name is None:
        return None
    cleaned = clean_whitespace(unicodedata.normalize("NFC", name))
    if not cleaned or cleaned.upper() == "REPLACE_WITH_OFFICIAL_OWNER":
        return None
    return cleaned


def normalize_owners(
    settings: Settings,
    extraction_run_id: str,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[ProvenanceRecord]]:
    """Return (owners, parcel_owners_links, provenance_records)."""
    now = utc_now_iso()
    prov: list[ProvenanceRecord] = []
    owners: list[dict[str, Any]] = []
    links: list[dict[str, Any]] = []

    village_code = str(settings.study_area["village"]["code"])
    target_khasra = normalize_khasra_number(settings.target_khasra) or "798"

    csv_export = settings.data_raw_dir / "bhulekh" / "bhulekh_official_export.csv"
    json_export = settings.data_raw_dir / "bhulekh" / "bhulekh_official_export.json"

    raw_rows: list[dict[str, Any]] = []
    if csv_export.exists():
        with csv_export.open("r", encoding="utf-8") as fh:
            raw_rows = list(csv.DictReader(fh))
    elif json_export.exists():
        data = json.loads(json_export.read_text(encoding="utf-8"))
        raw_rows = data.get("records", [])

    for row in raw_rows:
        k_norm = normalize_khasra_number(row.get("khasra_number") or row.get("khasra_no"))
        if not k_norm:
            continue
        khata = clean_whitespace(row.get("khata_number") or row.get("khata_no"))
        parcel_id = f"{village_code}_{k_norm}"

        names = row.get("owners") if isinstance(row.get("owners"), list) else [row.get("owner_name_original")]
        for raw_name in names:
            norm_name = normalize_owner_name(raw_name)
            if not norm_name:
                continue
            oid = make_owner_id(village_code, khata, norm_name)
            script_name = clean_whitespace(row.get("owner_name_script")) or norm_name
            owners.append(
                {
                    "owner_id": oid,
                    "owner_name_original": raw_name,
                    "owner_name_script": script_name,
                    "owner_name_normalized": norm_name,
                    "owner_type": clean_whitespace(row.get("owner_type")) or "UNKNOWN",
                    "source_name": "up_bhulekh",
                    "source_url": "https://upbhulekh.gov.in/",
                    "verification_status": VerificationStatus.VERIFIED.value,
                }
            )
            links.append({"parcel_id": parcel_id, "owner_id": oid})

    if not owners:
        parcel_id = f"{village_code}_{target_khasra}"
        prov.append(
            ProvenanceRecord(
                entity_type="Owner",
                entity_id=f"BLOCKED_{parcel_id}",
                field_name="owner_name",
                source_name="up_bhulekh",
                source_url="https://upbhulekh.gov.in/",
                access_date=now,
                source_record_id=target_khasra,
                original_value=None,
                normalized_value=None,
                transformation_rule="require_official_bhulekh_export_no_fabrication",
                extraction_run_id=extraction_run_id,
                verification_status=VerificationStatus.BLOCKED,
            )
        )

    return owners, links, prov

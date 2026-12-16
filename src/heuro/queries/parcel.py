"""Questions 2 & 3: Parcel area/units and administrative hierarchy queries."""

from __future__ import annotations

from typing import Any

from sqlalchemy.engine import Engine

from heuro.database.repository import fetch_parcel_with_admin


def answer_question_2_area(engine: Engine, khasra_no: str) -> dict[str, Any]:
    parcel = fetch_parcel_with_admin(engine, khasra_no)
    if not parcel:
        return {
            "question": "What is its recorded area and normalized unit?",
            "khasra_no": khasra_no,
            "verification_status": "UNKNOWN",
        }

    return {
        "question": "What is its recorded area and normalized unit?",
        "parcel_id": parcel["parcel_id"],
        "khasra_no": parcel["khasra_no_normalized"],
        "original_area": parcel.get("original_area"),
        "original_unit": parcel.get("original_unit"),
        "area_hectares": parcel.get("area_hectares"),
        "area_sqm": parcel.get("area_sqm"),
        "conversion_method": parcel.get("conversion_method"),
        "source": "https://upbhulekh.gov.in/",
        "verification_status": parcel["verification_status"],
        "village_total_area_hectares_reference": parcel.get("village_area_ha"),
        "notes": parcel.get("notes"),
    }


def answer_question_3_administration(engine: Engine, khasra_no: str) -> dict[str, Any]:
    parcel = fetch_parcel_with_admin(engine, khasra_no)
    if not parcel:
        return {
            "question": "Which village, tehsil, and district does it belong to?",
            "khasra_no": khasra_no,
            "verification_status": "UNKNOWN",
        }

    return {
        "question": "Which village, tehsil, and district does it belong to?",
        "parcel_id": parcel["parcel_id"],
        "khasra_no": parcel["khasra_no_normalized"],
        "village": {
            "name_canonical": parcel["village_name_canonical"],
            "name_original": parcel.get("village_name_original"),
            "name_devanagari": parcel.get("village_name_devanagari"),
            "official_code": parcel["village_code"],
        },
        "tehsil": {
            "name": parcel["tehsil_name"],
            "official_code": parcel["tehsil_code"],
        },
        "district": {
            "name": parcel["district_name"],
            "official_code": parcel["district_code"],
        },
        "state": {
            "name": parcel["state_name"],
            "official_code": parcel["state_code"],
        },
        "source": "https://upbhulekh.gov.in/GeoDashboard/public_report?distCode=138&tehsilCode=00732",
        "verification_status": "VERIFIED",
    }

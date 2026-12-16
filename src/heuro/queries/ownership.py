"""Question 1: Parcel ownership query from canonical database."""

from __future__ import annotations

from typing import Any

from sqlalchemy.engine import Engine

from heuro.database.repository import fetch_parcel_owners, fetch_parcel_with_admin


def answer_question_1_ownership(engine: Engine, khasra_no: str) -> dict[str, Any]:
    parcel = fetch_parcel_with_admin(engine, khasra_no)
    if not parcel:
        return {
            "question": "Who owns the selected parcel/Khasra according to source data?",
            "khasra_no": khasra_no,
            "owners": [],
            "verification_status": "UNKNOWN",
            "source": "database",
            "notes": f"No parcel record found for Khasra {khasra_no}.",
        }

    owners = fetch_parcel_owners(engine, parcel["parcel_id"])
    if not owners:
        return {
            "question": "Who owns the selected parcel/Khasra according to source data?",
            "parcel_id": parcel["parcel_id"],
            "khasra_no": parcel["khasra_no_normalized"],
            "owners": [],
            "source": "https://upbhulekh.gov.in/",
            "verification_status": "BLOCKED",
            "notes": (
                "UP Bhulekh Khatauni/Khasra lookup requires interactive CAPTCHA/session "
                "navigation. No verified official owner export has been supplied; ownership "
                "is therefore reported as BLOCKED rather than fabricated."
            ),
        }

    return {
        "question": "Who owns the selected parcel/Khasra according to source data?",
        "parcel_id": parcel["parcel_id"],
        "khasra_no": parcel["khasra_no_normalized"],
        "owners": [
            {
                "owner_id": o["owner_id"],
                "owner_name": o["owner_name_normalized"],
                "owner_name_script": o.get("owner_name_script"),
                "owner_type": o.get("owner_type", "UNKNOWN"),
                "source": o.get("source_name"),
                "verification_status": o["verification_status"],
            }
            for o in owners
        ],
        "source": "https://upbhulekh.gov.in/",
        "verification_status": "VERIFIED",
    }

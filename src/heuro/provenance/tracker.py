"""Provenance tracking models and verification status enums."""

from __future__ import annotations

import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class VerificationStatus(str, Enum):
    VERIFIED = "VERIFIED"
    DERIVED = "DERIVED"
    ESTIMATED = "ESTIMATED"
    UNKNOWN = "UNKNOWN"
    BLOCKED = "BLOCKED"


@dataclass
class ProvenanceRecord:
    entity_type: str
    entity_id: str
    field_name: str
    source_name: str
    source_url: str
    access_date: str
    source_record_id: str
    original_value: str | None
    normalized_value: str | None
    transformation_rule: str
    extraction_run_id: str
    verification_status: VerificationStatus = VerificationStatus.VERIFIED
    provenance_id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["verification_status"] = self.verification_status.value
        return data


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()

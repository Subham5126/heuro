"""Acquisition manifest management for raw data traceability."""

from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from heuro.provenance.tracker import utc_now_iso


@dataclass
class AcquisitionEntry:
    source_name: str
    source_url: str
    status: str  # SUCCESS, FAILED, BLOCKED, PARTIAL
    timestamp: str = field(default_factory=utc_now_iso)
    filename: str | None = None
    sha256: str | None = None
    bytes_written: int = 0
    http_status: int | None = None
    record_count: int | None = None
    notes: str = ""
    extraction_run_id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def compute_sha256(file_path: Path) -> str:
    h = hashlib.sha256()
    with file_path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


class AcquisitionManifest:
    """Reads and updates data/raw/acquisition_manifest.json without mutating raw files."""

    def __init__(self, manifest_path: Path) -> None:
        self.manifest_path = manifest_path
        self.entries: list[dict[str, Any]] = []
        if self.manifest_path.exists():
            try:
                data = json.loads(self.manifest_path.read_text(encoding="utf-8"))
                self.entries = data.get("entries", [])
            except (json.JSONDecodeError, OSError):
                self.entries = []

    def add_entry(self, entry: AcquisitionEntry) -> None:
        self.entries.append(entry.to_dict())
        self.save()

    def latest_for_source(self, source_name: str) -> dict[str, Any] | None:
        for item in reversed(self.entries):
            if item.get("source_name") == source_name:
                return item
        return None

    def save(self) -> None:
        self.manifest_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "manifest_version": "1.0",
            "updated_at": utc_now_iso(),
            "entries": self.entries,
        }
        self.manifest_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

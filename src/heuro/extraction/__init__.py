"""Shared HTTP utilities, retry logic, and raw-file persistence for extraction connectors."""

from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Any

import requests

from heuro.provenance.manifest import AcquisitionEntry, AcquisitionManifest, compute_sha256

logger = logging.getLogger(__name__)

DEFAULT_HEADERS = {
    "User-Agent": "HeuroDataChallenge/0.1 (Geospatial & Knowledge Graph Assessment; contact=local-cli)",
    "Accept": "application/json, text/html, */*",
}


def fetch_with_retries(
    url: str,
    *,
    method: str = "GET",
    params: dict[str, Any] | None = None,
    data: Any = None,
    headers: dict[str, str] | None = None,
    timeout: int = 30,
    max_retries: int = 3,
    backoff_base: float = 1.5,
) -> requests.Response:
    """Execute an HTTP request with exponential backoff and status validation."""
    merged_headers = {**DEFAULT_HEADERS, **(headers or {})}
    last_exc: Exception | None = None

    for attempt in range(1, max_retries + 1):
        try:
            resp = requests.request(
                method=method,
                url=url,
                params=params,
                data=data,
                headers=merged_headers,
                timeout=timeout,
            )
            if resp.status_code in (429, 500, 502, 503, 504):
                raise requests.HTTPError(
                    f"Transient HTTP {resp.status_code} from {url}", response=resp
                )
            resp.raise_for_status()
            return resp
        except (requests.RequestException, requests.HTTPError) as exc:
            last_exc = exc
            if attempt < max_retries:
                sleep_sec = backoff_base ** (attempt - 1)
                logger.warning(
                    "Attempt %d/%d failed for %s (%s). Retrying in %.1fs...",
                    attempt,
                    max_retries,
                    url,
                    exc,
                    sleep_sec,
                )
                time.sleep(sleep_sec)
            else:
                logger.error("All %d attempts failed for %s: %s", max_retries, url, exc)

    assert last_exc is not None
    raise last_exc


def save_raw_bytes(
    target_path: Path,
    content: bytes,
    *,
    overwrite: bool = False,
) -> tuple[Path, str, bool]:
    """Save raw bytes untouched. Returns (path, sha256, skipped_duplicate)."""
    target_path.parent.mkdir(parents=True, exist_ok=True)
    if target_path.exists() and not overwrite:
        existing_hash = compute_sha256(target_path)
        import hashlib

        new_hash = hashlib.sha256(content).hexdigest()
        if existing_hash == new_hash:
            logger.info("Duplicate download skipped (identical SHA-256): %s", target_path.name)
            return target_path, existing_hash, True
    target_path.write_bytes(content)
    return target_path, compute_sha256(target_path), False


def record_manifest(
    manifest: AcquisitionManifest,
    *,
    source_name: str,
    source_url: str,
    status: str,
    file_path: Path | None = None,
    sha256: str | None = None,
    http_status: int | None = None,
    record_count: int | None = None,
    notes: str = "",
) -> AcquisitionEntry:
    entry = AcquisitionEntry(
        source_name=source_name,
        source_url=source_url,
        status=status,
        filename=str(file_path) if file_path else None,
        sha256=sha256,
        bytes_written=file_path.stat().st_size if file_path and file_path.exists() else 0,
        http_status=http_status,
        record_count=record_count,
        notes=notes,
    )
    manifest.add_entry(entry)
    return entry

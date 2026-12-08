"""Download the public Mendeley Neonatal Jaundice dataset (DOI 10.17632/yfsz6c36vc.1).

Uses only the anonymous public Mendeley Data API: no account, token or access
agreement. Files go to data/raw/Mendeley_NeonatalJaundice/ (git-ignored):

    _source/dataset.json   API record (licence, description, file list, hashes)
    _source/folders.json   folder names
    _source/download_log.json
    Forehead/<n>.jpg, Sternum/<n>.jpg

Every file is checked against the SHA-256 and size published by the API. An
existing file with different content is never overwritten: the script stops.
The script stops as well if the licence is not CC BY 4.0 or if the API asks for
authentication. It never modifies downloaded files.

Usage:  python scripts/mendeley_neonatal_download.py [--root data/raw/Mendeley_NeonatalJaundice]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

DATASET_ID = "yfsz6c36vc"
VERSION = 1
API = "https://data.mendeley.com/public-api/datasets"
EXPECTED_LICENCE = "CC BY 4.0"
USER_AGENT = "smartbio-dataset-audit/1.0"
ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TARGET = ROOT / "data" / "raw" / "Mendeley_NeonatalJaundice"


def _get(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            return response.read()
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403):
            raise SystemExit(
                f"STOP: {url} requires authentication or an access agreement (HTTP {exc.code})."
            ) from exc
        raise


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _check_ignored(path: Path) -> None:
    """Refuse to write raw data to a path that git would track."""
    result = subprocess.run(
        ["git", "check-ignore", "-q", str(path / "probe.jpg")], cwd=ROOT, check=False
    )
    if result.returncode != 0:
        raise SystemExit(f"STOP: {path} is not git-ignored; raw data must stay out of Git.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=str(DEFAULT_TARGET))
    args = parser.parse_args(argv)
    target = Path(args.root).resolve()
    _check_ignored(target)

    record_bytes = _get(f"{API}/{DATASET_ID}")
    record = json.loads(record_bytes)
    licence = (record.get("data_licence") or {}).get("short_name")
    if licence != EXPECTED_LICENCE:
        raise SystemExit(f"STOP: licence is {licence!r}, expected {EXPECTED_LICENCE!r}.")
    if record.get("confidential") or not record.get("available", False):
        raise SystemExit("STOP: the dataset is marked confidential or unavailable.")
    if int(record.get("version", -1)) != VERSION:
        raise SystemExit(f"STOP: live version is {record.get('version')}, expected {VERSION}.")
    folders_bytes = _get(f"{API}/{DATASET_ID}/folders/{VERSION}")
    folders = {f["id"]: f["name"] for f in json.loads(folders_bytes)}

    source = target / "_source"
    source.mkdir(parents=True, exist_ok=True)
    for name, data in (("dataset.json", record_bytes), ("folders.json", folders_bytes)):
        path = source / name
        if path.exists() and path.read_bytes() != data:
            path = source / f"{path.stem}.{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}.json"
        path.write_bytes(data)

    downloaded = skipped = 0
    for entry in record["files"]:
        folder = folders.get(entry.get("folder_id"))
        if folder is None:
            raise SystemExit(f"STOP: file {entry['filename']} has an unknown folder.")
        details = entry["content_details"]
        expected_hash, expected_size = details["sha256_hash"], int(details["size"])
        destination = target / folder / entry["filename"]
        if destination.exists():
            current = destination.read_bytes()
            if _sha256(current) != expected_hash:
                raise SystemExit(f"STOP: {destination} exists with different content.")
            skipped += 1
            continue
        data = _get(details["download_url"])
        if len(data) != expected_size or _sha256(data) != expected_hash:
            raise SystemExit(f"STOP: {folder}/{entry['filename']} failed size/SHA-256 check.")
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
        downloaded += 1

    log = {
        "doi": record["doi"]["id"],
        "licence": licence,
        "api": f"{API}/{DATASET_ID}",
        "files_in_record": len(record["files"]),
        "downloaded": downloaded,
        "already_present_and_verified": skipped,
        "retrieved_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    (source / "download_log.json").write_text(json.dumps(log, indent=2), encoding="utf-8")
    print(json.dumps(log, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

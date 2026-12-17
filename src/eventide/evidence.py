"""Immutable source bytes and acquisition records for offline replay."""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import tempfile
from pathlib import Path
from urllib.request import build_opener

from covreason.acquisition import NoRedirect, fetch_once

MSRC = "https://api.msrc.microsoft.com/cvrf/v3.0/cvrf/"
KEV = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"
CHROME = "https://chromereleases.googleblog.com/feeds/posts/default/-/Stable%20updates"
EPSS = "https://epss.empiricalsecurity.com/epss_scores-{}.csv.gz"
TERMS = {
    "msrc": "https://www.microsoft.com/en-us/legal/terms-of-use",
    "kev": "https://www.cisa.gov/known-exploited-vulnerabilities-catalog",
    "epss": "https://www.first.org/epss/data",
    "chrome": "https://policies.google.com/terms",
    "archive_index": "https://archive.org/about/terms.php",
    "pilot_reference": "https://www.cisa.gov/known-exploited-vulnerabilities-catalog",
    # Many publishers; each publisher's own terms apply (see quorum/registry.json).
    "quorum": "per-publisher terms; see quorum/registry.json",
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def encoded(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=True, indent=2, sort_keys=True) + "\n").encode()


def write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    stream = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    temporary = Path(stream.name)
    try:
        with stream:
            stream.write(data)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


class EvidenceStore:
    def __init__(self, root: Path):
        self.root = root

    def record(self, source: str, url: str, kind: str, data: bytes | None, **metadata) -> dict:
        digest = sha256(data) if data is not None else None
        if digest:
            blob = self.root / "blobs" / (digest + ".gz")
            if not blob.exists():
                write(blob, gzip.compress(data, compresslevel=3, mtime=0))
        receipt = {"source": source, "url": url, "kind": kind, "sha256": digest,
                   "bytes": len(data) if data is not None else 0,
                   "parser_version": f"eventide-{source}-v1", "terms_url": TERMS[source],
                   "redistribution": "review_required", **metadata}
        body = encoded(receipt)
        identity = sha256(body)
        write(self.root / "receipts" / (identity + ".json"), body)
        return {"id": identity, **receipt}

    def receipts(self) -> list[dict]:
        entries = []
        for path in sorted((self.root / "receipts").glob("*.json")):
            data = path.read_bytes()
            if sha256(data) != path.stem:
                raise ValueError(f"receipt digest mismatch: {path.name}")
            entries.append({"id": path.stem, **json.loads(data)})
        return entries

    def read(self, receipt: dict) -> bytes:
        digest = receipt["sha256"]
        if not isinstance(digest, str) or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
            raise ValueError("receipt does not identify a content blob")
        raw = gzip.decompress((self.root / "blobs" / (digest + ".gz")).read_bytes())
        if len(raw) != receipt["bytes"] or sha256(raw) != digest:
            raise ValueError(f"content digest mismatch: {digest}")
        return raw

    def manifest(self) -> None:
        write(self.root / "manifest.json", encoded({"schema": 1, "sources": self.receipts()}))


def fetch(url: str, accept: str = "*/*", max_bytes: int = 64_000_000) -> tuple[bytes | None, dict]:
    opener = build_opener(NoRedirect())
    opener.addheaders = [("Accept", accept)]
    return fetch_once(url, timeout_seconds=12, max_bytes=max_bytes, opener=opener)


def capture(store: EvidenceStore, source: str, url: str, accept: str, **metadata) -> dict:
    data, receipt = fetch(url, accept)
    return store.record(source, url, "live_fetch", data, acquired_at=receipt["completed_at"],
                        observed_at=receipt["completed_at"] if data is not None else None,
                        transport=receipt, **metadata)

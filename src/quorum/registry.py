"""Frozen eligible-publisher registry and per-CVE family binding.

A document's family comes only from the URL it was fetched from. Hosts outside
the registry share one pooled ``unvetted`` family. For a given CVE, a family is
an *issuer* when its organisation is the CVE's vendor or CISA, or when its host
is one of the CVE's issuer hosts (the vendor advisory links CISA cites).
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

PATH = Path(__file__).with_name("registry.json")
UNVETTED = "unvetted"
ISSUER, CORROBORATOR, POOLED = "issuer", "corroborator", "unvetted"


@dataclass(frozen=True)
class Family:
    id: str
    org: str
    tier: str
    hosts: tuple[str, ...]
    search: dict | None = None


@lru_cache(maxsize=1)
def load() -> tuple[str, tuple[Family, ...], dict[str, str]]:
    raw = PATH.read_bytes()
    data = json.loads(raw)
    families = tuple(Family(f["id"], f["org"], f["tier"], tuple(f["hosts"]), f.get("search"))
                     for f in data["families"])
    if len({f.id for f in families}) != len(families):
        raise ValueError("duplicate family id in registry")
    return hashlib.sha256(raw).hexdigest(), families, dict(data["vendor_orgs"])


def digest() -> str:
    return load()[0]


def families() -> tuple[Family, ...]:
    return load()[1]


def _matches(host: str, path: str, pattern: str) -> bool:
    """``pattern`` is a host suffix, optionally followed by a path prefix."""
    pattern_host, _, pattern_path = pattern.partition("/")
    if not (host == pattern_host or host.endswith("." + pattern_host)):
        return False
    return not pattern_path or path.lstrip("/").startswith(pattern_path)


def family_of(url: str) -> Family | None:
    parts = urlsplit(url or "")
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return None
    host, path = parts.hostname.lower(), parts.path
    best, length = None, -1
    for family in families():
        for pattern in family.hosts:
            if _matches(host, path, pattern) and len(pattern) > length:
                best, length = family, len(pattern)
    return best


def issuer_orgs(vendor: str | None) -> set[str]:
    orgs = {"cisa"}
    mapped = load()[2].get((vendor or "").strip())
    if mapped:
        orgs.add(mapped)
    return orgs


def role(url: str, vendor: str | None, issuer_hosts: frozenset[str] = frozenset()) -> tuple[str, str]:
    """Return (family id, role) for a fetched URL in the context of one CVE."""
    host = (urlsplit(url or "").hostname or "").lower()
    if host and any(host == h or host.endswith("." + h) for h in issuer_hosts):
        family = family_of(url)
        return (family.id if family else "vendor:" + host), ISSUER
    family = family_of(url)
    if family is None:
        return UNVETTED, POOLED
    if family.org in issuer_orgs(vendor):
        return family.id, ISSUER
    return family.id, CORROBORATOR

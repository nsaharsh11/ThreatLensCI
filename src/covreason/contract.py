"""Typed source coverage contracts and claims for coverage-constrained reasoning.

A contract states what a fetched source snapshot covers. A claim is a typed
question. `strongest_negative` returns the widest negative statement the
contract can support; it never certifies absence in the world.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from enum import Enum


class CoverageMode(str, Enum):
    COMPLETE_SNAPSHOT = "COMPLETE_SNAPSHOT"
    WINDOWED = "WINDOWED"
    STATIC_VERSIONED = "STATIC_VERSIONED"
    SAMPLED = "SAMPLED"


@dataclass(frozen=True)
class CoverageContract:
    source: str
    mode: CoverageMode
    scope: str                    # entity/field/time scope the snapshot covers
    snapshot_id: str
    fetch_time: str               # ISO 8601 UTC
    record_count: int
    parser_version: str
    digest: str                   # sha256 of the raw snapshot bytes
    trust_assumptions: tuple[str, ...] = field(default_factory=tuple)
    window_start: str | None = None
    window_end: str | None = None
    exhaustive: bool = False
    filters: str = ""

    def to_json(self) -> str:
        d = asdict(self)
        d["mode"] = self.mode.value
        d["trust_assumptions"] = list(self.trust_assumptions)
        return json.dumps(d, indent=2, sort_keys=True)

    @classmethod
    def from_json(cls, text: str) -> "CoverageContract":
        d = json.loads(text)
        d["mode"] = CoverageMode(d["mode"])
        d["trust_assumptions"] = tuple(d.get("trust_assumptions", ()))
        return cls(**d)


@dataclass(frozen=True)
class Claim:
    entity: str
    predicate: str                # e.g. "listed_in"
    polarity: bool                # True = positive claim, False = negative claim
    source_scope: str             # requested source, e.g. "cisa_kev"
    valid_time: str | None = None
    as_of: str | None = None
    window_start: str | None = None
    window_end: str | None = None
    filters: str = ""


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def strongest_negative(claim: Claim, contract: CoverageContract) -> str:
    """Render scope only; the caller must separately establish nonmembership.

    This helper is not a proof and never checks source records.
    """
    if claim.source_scope != contract.source:
        return "UNKNOWN: requested source scope is not covered by this contract"
    from .evidence import time_matches
    if not time_matches(claim, contract):
        return "UNKNOWN: requested time is not covered by this contract"
    if contract.mode in (CoverageMode.COMPLETE_SNAPSHOT, CoverageMode.STATIC_VERSIONED):
        return f"{claim.entity} not listed in {contract.source} snapshot {contract.snapshot_id}"
    if contract.mode is CoverageMode.WINDOWED:
        if not contract.exhaustive:
            return "UNKNOWN: pagination or window coverage is incomplete"
        return (f"no matching record for {claim.entity} within retrieved window "
                f"{contract.scope} of {contract.source}")
    return f"{claim.entity} not observed among the retrieved sample of {contract.source}; absence not certified"

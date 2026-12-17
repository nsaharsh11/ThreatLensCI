"""Severity-aware governance policy.

Severity is the maximum of three signals, so no signal can lower another:
  * what the analyst declared for the incident,
  * explicit incident keywords in the query (listed below, logged as reasons),
  * the retrieved evidence itself (a CISA KEV entry for a CVE named in the
    query that records known ransomware campaign use).

"Listed in KEV" alone deliberately does NOT raise severity: most of this
corpus is KEV, so a flag that fires for nearly every query would separate
nothing and simply make every answer harder to get.

Every threshold override is parsed so that a malformed or lower value can
never weaken the gate below the base retrieval threshold.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from enum import IntEnum

from . import entities


class Severity(IntEnum):
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4

    @classmethod
    def parse(cls, value) -> "Severity | None":
        if value is None or value == "":
            return None
        if isinstance(value, Severity):
            return value
        try:
            return cls[str(value).strip().upper()]
        except KeyError as exc:
            raise ValueError(f"unknown severity {value!r}") from exc


@dataclass(frozen=True)
class Policy:
    severity: Severity
    sim_threshold: float
    min_families: int
    on_unsupported: str  # "strip" or "escalate"
    escalate_on_gate_failure: bool

    def as_dict(self) -> dict:
        return {"severity": self.severity.name, "sim_threshold": round(self.sim_threshold, 4),
                "min_families": self.min_families, "on_unsupported": self.on_unsupported,
                "escalate_on_gate_failure": self.escalate_on_gate_failure}


# Raised thresholds for high-severity incidents. Overrides can only raise them.
_DEFAULT_RAISED = {Severity.HIGH: 0.75, Severity.CRITICAL: 0.80}
_DEFAULT_FAMILIES = {Severity.LOW: 1, Severity.MEDIUM: 1, Severity.HIGH: 2, Severity.CRITICAL: 2}

INCIDENT_KEYWORDS = {
    "ransomware": Severity.HIGH,
    "lateral movement": Severity.HIGH,
    "exfiltration": Severity.HIGH,
    "data exfil": Severity.HIGH,
    "domain admin": Severity.HIGH,
    "domain controller compromise": Severity.HIGH,
    "active breach": Severity.HIGH,
    "actively exploited in our": Severity.HIGH,
}

_RANSOMWARE_KNOWN_RE = re.compile(r"known\s*ransomware\s*campaign\s*use\W{0,4}\s*known\b", re.IGNORECASE)


def _env_float(name: str) -> float | None:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return None
    try:
        value = float(raw)
    except ValueError:
        return None
    return value if 0.0 <= value <= 1.0 else None


def _env_families(name: str, default: int) -> int:
    raw = os.getenv(name)
    try:
        value = int(raw) if raw is not None and raw.strip() else default
    except ValueError:
        return default
    return max(1, min(5, value))


def policy_for(severity: Severity, base_threshold: float) -> Policy:
    threshold = base_threshold
    if severity in _DEFAULT_RAISED:
        override = _env_float(f"RAGSEC_GATE_THRESHOLD_{severity.name}")
        raised = override if override is not None else _DEFAULT_RAISED[severity]
        threshold = max(base_threshold, raised)
    families = _env_families(f"RAGSEC_MIN_FAMILIES_{severity.name}", _DEFAULT_FAMILIES[severity])
    # The low-severity minimum is the floor for every level above it.
    if severity > Severity.LOW:
        families = max(families, _env_families("RAGSEC_MIN_FAMILIES_LOW", 1))
    high = severity >= Severity.HIGH
    return Policy(severity=severity, sim_threshold=threshold, min_families=families,
                  on_unsupported="escalate" if high else "strip", escalate_on_gate_failure=high)


def infer_from_query(query: str) -> tuple[Severity, list[str]]:
    text = (query or "").casefold()
    level, reasons = Severity.LOW, []
    for keyword, keyword_level in INCIDENT_KEYWORDS.items():
        if keyword in text:
            reasons.append(f"query mentions '{keyword}'")
            level = max(level, keyword_level)
    return level, reasons


def infer_from_evidence(query: str, evidence: list[dict]) -> tuple[Severity, list[str]]:
    """Raise severity only on evidence about a CVE the analyst actually asked about.

    ``evidence`` items carry ``content`` and ``family`` (see diversity.describe).
    """
    query_cves = entities.extract(query)["cve"]
    level, reasons = Severity.LOW, []
    if not query_cves:
        return level, reasons
    for item in evidence:
        if item.get("family") != "cisa":
            continue
        text = item.get("content", "")
        mentioned = {cve for cve in query_cves if entities.mentioned_in(cve, entities.normalize(text))}
        if mentioned and _RANSOMWARE_KNOWN_RE.search(text):
            for cve in sorted(mentioned):
                reason = f"CISA KEV records known ransomware campaign use for {cve} ({item['source_id']})"
                if reason not in reasons:
                    reasons.append(reason)
            level = Severity.CRITICAL
    return level, reasons


def resolve(*levels: Severity | None) -> Severity:
    present = [level for level in levels if level is not None]
    return max(present) if present else Severity.LOW

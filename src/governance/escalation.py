"""Escalation responses and the machine-computed missing-evidence list.

Every item in ``missing_evidence`` is produced by a deterministic check (the
retrieval gate, corroboration, the verifier, freshness). The model never
writes this list, so it cannot talk an escalation away.
"""
from __future__ import annotations

import re

from . import entities

CURRENT_STATUS_RE = re.compile(r"\b(latest|currently|current|right now|now|active(?:ly)?|ongoing|today|this week)\b",
                               re.IGNORECASE)


def unmatched_query_identifiers(query: str, evidence: list[dict], exempt: set[str] | None = None) -> list[str]:
    """Identifiers named in the query that no retrieved evidence mentions."""
    exempt_norm = {entities.normalize(v) for v in (exempt or set())}
    corpus = " ".join(entities.normalize(item.get("content", "")) for item in evidence)
    missing = []
    for value in sorted(entities.flatten(entities.extract(query))):
        if entities.normalize(value) in exempt_norm:
            continue
        if not entities.mentioned_in(value, corpus):
            missing.append(value)
    return missing


def focus_identifiers(query: str, exempt: set[str] | None = None) -> set[str]:
    exempt_norm = {entities.normalize(v) for v in (exempt or set())}
    return {v for v in entities.flatten(entities.extract(query)) if entities.normalize(v) not in exempt_norm}


def freshness(evidence: list[dict], stale_days: int) -> dict:
    ages = [item["age_days"] for item in evidence if item.get("age_days") is not None]
    return {"dated_items": len(ages), "newest_age_days": min(ages) if ages else None,
            "stale_only": bool(ages) and min(ages) > stale_days,
            "undated_only": not ages, "stale_days": stale_days}


def asks_current_status(query: str) -> bool:
    return bool(CURRENT_STATUS_RE.search(query or ""))


def message(severity_name: str, missing: list[str]) -> str:
    lines = [f"Escalate to analyst (severity {severity_name}). RAGSec did not produce an unreviewed answer "
             "because the following evidence requirements were not met:"]
    lines += [f"- {item}" for item in missing] or ["- (no specific requirement recorded)"]
    return "\n".join(lines)

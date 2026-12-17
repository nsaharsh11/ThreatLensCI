"""Vendor-neutral case note for attaching an answer to any SOC ticketing system.

The paper's Splunk/Sentinel/QRadar/ServiceNow connectors are not built here.
Instead every query response carries this one JSON shape, which a ticketing
integration can map to its own fields. Every observation keeps its citations
and the evidence trail keeps each item's publisher family and date, so the
note can be audited without re-running the query.
"""
from __future__ import annotations

from . import verify

SCHEMA = "ragsec-case-note-v1"
_SECTION_KEYS = {"summary": "summary", "key evidence": "observations", "recommended actions": "recommended_actions"}


def _sections(answer: str) -> dict[str, list[dict]]:
    lines, claims = verify.split_claims(answer)
    heading_at: dict[int, str] = {}
    current = "summary"
    for index, line in enumerate(lines):
        label = line.strip().lstrip("#").strip().strip("* ").rstrip(":").casefold()
        if label in _SECTION_KEYS:
            current = _SECTION_KEYS[label]
        heading_at[index] = current
    out: dict[str, list[dict]] = {"summary": [], "observations": [], "recommended_actions": []}
    for claim in claims:
        out[heading_at.get(claim.line_index, "summary")].append(
            {"text": claim.body, "citations": list(dict.fromkeys(claim.cited_ids))})
    return out


def build(result: dict, evidence_chunks: list[dict], okf_concepts: list[dict]) -> dict:
    status = result.get("governance_status")
    governance = result.get("governance") or {}
    answered = status in {"SUCCESS", "SUCCESS_PARTIAL"}
    body = _sections(result.get("response_text", "")) if answered else \
        _sections(result.get("verified_partial_answer", "")) if result.get("verified_partial_answer") else \
        {"summary": [], "observations": [], "recommended_actions": []}
    families = {item.get("source_id"): item for item in governance.get("evidence", [])}
    trail = []
    for chunk in evidence_chunks:
        meta = families.get(chunk.get("id"), {})
        trail.append({"source_id": chunk.get("id"), "title": chunk.get("title"), "url": chunk.get("source"),
                      "family": meta.get("family"), "published": meta.get("published")})
    for concept in okf_concepts:
        source_id = f"okf:{concept.get('id')}"
        meta = families.get(source_id, {})
        trail.append({"source_id": source_id, "title": concept.get("title"), "url": meta.get("url"),
                      "family": meta.get("family"), "published": None})
    return {
        "schema": SCHEMA,
        "request_id": result.get("request_id"),
        "status": status,
        "severity": governance.get("severity"),
        "severity_reasons": governance.get("severity_reasons", []),
        "confidence": governance.get("confidence"),
        "requires_analyst": status == "ESCALATE",
        "missing_evidence": [item["detail"] for item in governance.get("missing_evidence", [])],
        "answer_is_partial": status == "SUCCESS_PARTIAL" or bool(result.get("verified_partial_answer")),
        **body,
        "evidence_trail": trail,
        "audit_record_sha256": result.get("audit_record_sha256"),
    }

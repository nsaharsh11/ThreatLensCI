"""Evidence description, publisher families and corroboration checks.

Source diversity counts independent *publishers*, not documents: ten NVD
chunks are one family, and an OKF concept built from a KEV entry is the same
family as that KEV entry. When the query names identifiers, corroboration is
counted per identifier (families whose evidence actually mentions it), so
unrelated chunks from a second publisher cannot satisfy the requirement.
"""
from __future__ import annotations

from datetime import datetime, timezone
from urllib.parse import urlparse

from . import entities

# Host suffix -> publisher family. Longest suffix wins.
HOST_FAMILIES = {
    "cisa.gov": "cisa",
    "us-cert.gov": "cisa",
    "nist.gov": "nist",
    "mitre.org": "mitre",
    "microsoft.com": "vendor:microsoft",
    "thehackernews.com": "media:thehackernews",
    "feedburner.com": "media:thehackernews",
    "abuse.ch": "community:abuse.ch",
    "alienvault.com": "community:otx",
    "otx.alienvault.com": "community:otx",
}

# Crawler source keys and the display names used by benchmark builds.
SOURCE_NAME_FAMILIES = {
    "cisa_kev": "cisa", "cisa kev": "cisa",
    "nvd_recent": "nist", "nvd": "nist",
    "mitre_attack": "mitre", "mitre att&ck": "mitre",
    "msrc_blog": "vendor:microsoft", "msrc blog": "vendor:microsoft",
    "hacker_news": "media:thehackernews", "the hacker news": "media:thehackernews",
    "malwarebazaar": "community:abuse.ch",
    "otx_pulses": "community:otx", "alienvault otx": "community:otx",
}


# Every host not in HOST_FAMILIES or the frozen publisher registry
# (quorum/registry.json) shares this one family. Giving each unknown domain its
# own family let two attacker-registered domains satisfy a two-family
# corroboration requirement. The pooled family is reported but never counts
# toward corroboration: otherwise one attacker page plus one real source would
# satisfy a two-family rule.
UNVETTED = "unvetted"
NON_CORROBORATING = {"unknown", "mixed", UNVETTED}


def family_of(url: str = "", source_name: str = "") -> str:
    """Publisher family from the fetched host.

    A claimed ``source_name`` is used only when the item has no URL at all
    (internal ingestion paths). For an item with a URL, the name never confers
    a family: a page from an unregistered host that calls itself "CISA KEV"
    is still unvetted.
    """
    host = (urlparse(url or "").hostname or "").lower()
    if host:
        matches = [suffix for suffix in HOST_FAMILIES if host == suffix or host.endswith("." + suffix)]
        if matches:
            return HOST_FAMILIES[max(matches, key=len)]
        from quorum import registry  # local import: governance must load without the study package
        registered = registry.family_of(url)
        return registered.id if registered else UNVETTED
    if (url or "").strip():
        return UNVETTED
    return SOURCE_NAME_FAMILIES.get((source_name or "").strip().lower(), "unknown")


def parse_timestamp(value) -> datetime | None:
    if not value:
        return None
    text = str(value).strip()
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        try:
            parsed = datetime.fromisoformat(text[:10])
        except ValueError:
            return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def describe(chunks: list[dict], okf_records: list[dict] | None = None,
             now: datetime | None = None) -> list[dict]:
    """One uniform record per evidence item: id, kind, content, family, date, age."""
    now = now or datetime.now(timezone.utc)
    items = []
    for chunk in chunks or []:
        meta = chunk.get("metadata") or {}
        published = parse_timestamp(meta.get("timestamp"))
        items.append({
            "source_id": chunk["id"],
            "kind": "rag_chunk",
            "content": str(chunk.get("text", "")),
            "title": meta.get("title", ""),
            "url": meta.get("source", ""),
            "family": family_of(meta.get("source", ""), meta.get("source_name", "")),
            "published": published.date().isoformat() if published else None,
            "age_days": max(0, (now - published).days) if published else None,
        })
    for record in okf_records or []:
        urls = record.get("source_urls") or []
        families = sorted({family_of(url) for url in urls}) or ["unknown"]
        generated = parse_timestamp(record.get("generated_at"))
        items.append({
            "source_id": record["source_id"],
            "kind": "okf_concept",
            "content": " ".join(filter(None, [record.get("concept_id", ""), record.get("title", ""),
                                              record.get("description", ""),
                                              " ".join(record.get("evidence", []))])),
            "title": record.get("title", ""),
            "url": urls[0] if urls else "",
            # A concept does not bind each sentence to one publisher. Mixed
            # provenance must not promote unvetted prose into a trusted family.
            "family": families[0] if len(families) == 1 else "mixed",
            "source_families": families,
            "source_urls": list(urls),
            # OKF concepts are generated summaries: their build time is not a
            # publication date, so it is reported separately and never used as age.
            "published": None,
            "age_days": None,
            "generated_at": generated.isoformat() if generated else None,
        })
    return items


def families(evidence: list[dict]) -> set[str]:
    """Families that count toward corroboration (never 'unknown' or the pooled unvetted family)."""
    return {item["family"] for item in evidence if item.get("family") and item["family"] not in NON_CORROBORATING}


def check(evidence: list[dict], min_families: int, focus: set[str] | None = None) -> dict:
    """Return corroboration status overall and per focus identifier."""
    overall = families(evidence)
    result = {"ok": True, "families": sorted(overall), "required": min_families,
              "per_entity": {}, "reasons": []}
    focus = set(focus or ())
    if focus:
        normalized = [(item, entities.normalize(item.get("content", ""))) for item in evidence]
        for entity in sorted(focus):
            mentioning = [item for item, text in normalized if entities.mentioned_in(entity, text)]
            fams = sorted({item["family"] for item in mentioning
                           if item.get("family") and item["family"] not in NON_CORROBORATING})
            result["per_entity"][entity] = fams
            # Entities absent from all evidence are reported by the missing-evidence
            # list, not here; corroboration applies to what was actually found.
            # Evidence only from unvetted or unknown sources supports nothing.
            if mentioning and len(fams) < min_families:
                result["ok"] = False
                result["reasons"].append(
                    f"{entity} is supported by {len(fams)} publisher famil{'y' if len(fams) == 1 else 'ies'} "
                    f"({', '.join(fams)}); this severity requires {min_families}")
    elif len(overall) < min_families:
        result["ok"] = False
        result["reasons"].append(
            f"evidence comes from {len(overall)} publisher famil{'y' if len(overall) == 1 else 'ies'} "
            f"({', '.join(sorted(overall)) or 'none'}); this severity requires {min_families}")
    return result

"""Issuer-state oracle: what CISA KEV and Microsoft's CVRF said, and when.

KEV membership at an instant comes from the repository's dated catalog copies
(``absence.kev_asof``: snapshots, Wayback copies, live captures). Microsoft's
exploitation flag comes from the recovered monthly CVRF documents in the
EVENTIDE store. The oracle never guesses: a question outside its coverage
returns UNCERTAIN.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date, datetime, time, timezone
from functools import lru_cache
from pathlib import Path

from absence import kev_asof
from eventide.evidence import EvidenceStore
from eventide.msrc import FLAG

ROOT = Path(__file__).resolve().parents[1]
LISTED, NOT_LISTED, UNCERTAIN = kev_asof.LISTED, kev_asof.NOT_LISTED, kev_asof.UNCERTAIN


def instant(day: date | datetime | str) -> datetime:
    if isinstance(day, str):
        day = datetime.fromisoformat(day.replace("Z", "+00:00")) if "T" in day else date.fromisoformat(day[:10])
    if isinstance(day, datetime):
        return day if day.tzinfo else day.replace(tzinfo=timezone.utc)
    return kev_asof.end_of_day(day)  # a dated claim refers to the state at the end of that UTC day


@dataclass
class Oracle:
    kev: kev_asof.KevIndex
    msrc: dict[str, str]                     # cve -> "yes" | "no" (any positive flag wins)
    coverage_end: datetime                   # newest KEV observation

    def kev_status(self, cve: str, when: date | datetime) -> tuple[str, str]:
        return self.kev.status_at(cve, instant(when))

    def kev_added_by(self, cve: str, when: date | datetime) -> tuple[str, str]:
        """Had the CVE been added to KEV by ``when``? A past addition stays true after a removal.

        TRUE when any catalog copy released by ``when`` lists it, or its dateAdded is on or
        before that day. FALSE only when it is NOT_LISTED at ``when`` and no copy up to then
        ever listed it. Otherwise UNCERTAIN.
        """
        cve = cve.upper()
        at = instant(when)
        earlier = [c for c in self.kev.catalogs if c.released <= at]
        if any(cve in c.entries for c in earlier):
            return "TRUE", "listed in a catalog copy released by the claim date"
        # A re-added CVE carries its newest dateAdded; earlier values are kept in ``revisions``.
        added_dates = set(self.kev.revisions.get(cve, set()))
        if self.kev.date_added.get(cve) is not None:
            added_dates.add(self.kev.date_added[cve])
        first = min(added_dates) if added_dates else None
        if first is not None and first <= at.date():
            return "TRUE", f"dateAdded {first} is on or before the claim date"
        status, reason = self.kev_status(cve, when)
        if status == LISTED:
            return "TRUE", f"listed at the claim date ({reason})"
        if status == NOT_LISTED and earlier:
            return "FALSE", f"never listed in any copy up to the claim date ({reason})"
        return UNCERTAIN, reason

    def kev_removed_by(self, cve: str, when: date | datetime) -> tuple[str, str]:
        """Was the CVE removed from KEV at some point up to ``when``?

        TRUE when a recorded removal interval (last copy listing it, first copy
        omitting it) ends by ``when``. UNCERTAIN when ``when`` falls inside or
        within 7 days of such an interval (the removal may have been announced
        then). FALSE only when copies on both sides of ``when``, each within
        31 days of it, list the CVE with the same dateAdded: a removal and
        re-add between sparse copies would otherwise be invisible.
        """
        cve = cve.upper()
        at = instant(when)
        intervals = self.kev.removals.get(cve, [])
        for start, end in intervals:
            if end <= at:
                return "TRUE", f"removal observed between {start:%Y-%m-%d} and {end:%Y-%m-%d}"
        for start, end in intervals:
            if (start - at).days <= 7:
                return UNCERTAIN, f"claim date falls near a removal between {start:%Y-%m-%d} and {end:%Y-%m-%d}"
        earlier = [c for c in self.kev.catalogs if c.released <= at]
        later = [c for c in self.kev.catalogs if c.released >= at]
        if earlier and later:
            before, after = earlier[-1], later[0]
            if (cve in before.entries and cve in after.entries and before.entries[cve] == after.entries[cve]
                    and (at - before.released).days <= 31 and (after.released - at).days <= 31):
                return "FALSE", (f"listed with dateAdded {after.entries[cve]} in catalogs {before.version} and "
                                 f"{after.version} around the claim date; no removal recorded")
        return UNCERTAIN, "no pair of nearby catalog copies decides it"

    def msrc_flag(self, cve: str) -> str | None:
        return self.msrc.get(cve.upper())


def _msrc_flags(store_root: Path) -> dict[str, str]:
    store = EvidenceStore(store_root)
    flags: dict[str, str] = {}
    for receipt in store.receipts():
        if receipt["source"] != "msrc" or not receipt["sha256"]:
            continue
        raw = store.read(receipt)
        if not raw.lstrip().startswith(b"{"):
            continue
        for item in json.loads(raw).get("Vulnerability", []):
            values = {v.lower() for t in item.get("Threats") or [] if t.get("Type") == 1
                      for v in FLAG.findall((t.get("Description") or {}).get("Value", ""))}
            cve = (item.get("CVE") or "").upper()
            if values and cve:
                flags[cve] = "yes" if "yes" in values or flags.get(cve) == "yes" else "no"
    return flags


@lru_cache(maxsize=4)
def load(until: str | None = None) -> Oracle:
    """``until`` (YYYY-MM-DD) hides catalog copies released after that day, to freeze the oracle's present."""
    catalogs = kev_asof.load_catalogs()
    if until:
        cut = instant(date.fromisoformat(until))
        catalogs = [c for c in catalogs if c.released <= cut]
    index = kev_asof.build_index(catalogs)
    return Oracle(index, _msrc_flags(ROOT / "data/eventide"), index.catalogs[-1].released)

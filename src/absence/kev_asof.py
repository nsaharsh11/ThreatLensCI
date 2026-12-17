"""CISA KEV membership at any instant, reconstructed from timestamped catalog copies.

Every stored catalog copy (repo snapshots, Wayback copies, live captures) is an
*observation*: the exact set of CVEs listed at that catalog's ``dateReleased``
instant. Status at an instant is decided from the nearest observations around it:

* the latest observation at or before the instant (``before``), and
* the earliest observation after it (``after``).

Rules, in order:
1. Present in ``before`` -> LISTED, unless ``after`` exists and omits it (a removal
   happened somewhere in between) -> UNCERTAIN.
2. Absent from ``before``; present in ``after`` -> LISTED if its ``dateAdded`` (as
   shown in ``after``) is after ``before``'s day and on/before the instant's day,
   NOT_LISTED if ``dateAdded`` is after the instant's day, else UNCERTAIN (a re-add
   or a dateAdded earlier than an observation that omitted it).
3. Absent from ``before`` and from ``after`` (or no ``after``) -> NOT_LISTED,
   except that instants after the newest observation are UNCERTAIN (no coverage).
4. No ``before`` (instant precedes every copy): decided from ``after``'s dateAdded;
   removals before the first copy are invisible.

Retrospective day queries use the END of the UTC day. The returned reason is for
audit only: it can contain future information (a later dateAdded) and must never be
shown to a model.

    python -m absence.kev_asof validate
    python -m absence.kev_asof status CVE-2024-3400 2024-04-10
"""
from __future__ import annotations

import json
import re
import sys
from bisect import bisect_right
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

from covreason.contract import sha256_bytes

REPO = Path(__file__).resolve().parent.parent
CATALOG_DIRS = (REPO / "snapshots" / "kev", REPO / "data" / "absence" / "kev_wayback",
                REPO / "data" / "absence" / "kev_live")
KEV_LAUNCH = date(2021, 11, 3)  # initial batch: absence before this date means nothing

_VERSION = re.compile(r"(\d{4})\.(\d{2})\.(\d{2})")
_CVE = re.compile(r"CVE-\d{4}-\d{4,}")

LISTED, NOT_LISTED, UNCERTAIN = "LISTED", "NOT_LISTED", "UNCERTAIN"


@dataclass(frozen=True)
class Catalog:
    version: str
    released: datetime          # UTC instant from dateReleased (or version date at 00:00 UTC)
    entries: dict[str, date]    # cveID -> dateAdded
    origin: str
    digest: str = ""

    @property
    def day(self) -> date:
        return self.released.date()


def end_of_day(d: date) -> datetime:
    return datetime.combine(d, time(23, 59, 59, 999999), tzinfo=timezone.utc)


@dataclass
class KevIndex:
    catalogs: list[Catalog]                     # distinct observations, oldest first
    date_added: dict[str, date]                 # from the newest catalog listing the CVE (audit use)
    removals: dict[str, list[tuple[datetime, datetime]]] = field(default_factory=dict)
    revisions: dict[str, set[date]] = field(default_factory=dict)

    def __post_init__(self):
        self._instants = [c.released for c in self.catalogs]

    def status(self, cve: str, as_of: date) -> tuple[str, str]:
        """Status at the END of UTC day ``as_of``."""
        if as_of < KEV_LAUNCH:
            return UNCERTAIN, "before KEV launch"
        return self.status_at(cve, end_of_day(as_of))

    def status_at(self, cve: str, instant: datetime) -> tuple[str, str]:
        cve = cve.strip().upper()
        if not _CVE.fullmatch(cve):
            return UNCERTAIN, f"{cve!r} is not a CVE id"
        i = bisect_right(self._instants, instant)
        before = self.catalogs[i - 1] if i > 0 else None
        after = self.catalogs[i] if i < len(self.catalogs) else None
        day = instant.date()
        if before is not None and before.released == instant:  # direct observation wins
            return (LISTED, f"observed in {before.version}") if cve in before.entries                 else (NOT_LISTED, f"observed absent from {before.version}")
        if after is None:  # no observation after this instant: never extrapolate either way
            return UNCERTAIN, ("no observations" if before is None else f"after newest observation {before.version}")
        if before is not None and cve in before.entries:
            if cve not in after.entries:
                return UNCERTAIN, f"removed between {before.released:%Y-%m-%d} and {after.released:%Y-%m-%d}"
            return LISTED, f"observed in {before.version} and {after.version}"
        if cve not in after.entries:
            return NOT_LISTED, f"absent from {after.version}" + (f" and {before.version}" if before else "")
        added = after.entries[cve]
        if added > day:
            return NOT_LISTED, f"dateAdded {added}"
        if added == day and instant < end_of_day(day):
            return UNCERTAIN, f"dateAdded {added} is this day; time of addition unknown"
        if before is None or added > before.released.date():
            return LISTED, f"dateAdded {added}"
        return UNCERTAIN, f"dateAdded {added} not after observation {before.version} that omits it"

    def ever_listed_between(self, cve: str, start: date, end: date) -> bool | None:
        """True if listed at any observation or by dateAdded inside (end of ``start``, end of ``end``];
        None if the end of the interval is beyond coverage."""
        lo, hi = end_of_day(start), end_of_day(end)
        if not self.catalogs or self.catalogs[-1].released < hi:
            return None
        cve = cve.strip().upper()
        if any(lo < c.released <= hi and cve in c.entries for c in self.catalogs):
            return True
        added = self.date_added.get(cve)
        if added is not None and start < added <= end:
            return True
        return self.status_at(cve, hi)[0] != NOT_LISTED

    def members_at(self, instant: datetime) -> tuple[set[str], set[str]]:
        listed, uncertain = set(), set()
        for cve in self.date_added:
            s, _ = self.status_at(cve, instant)
            if s == LISTED:
                listed.add(cve)
            elif s == UNCERTAIN:
                uncertain.add(cve)
        return listed, uncertain

    def members(self, as_of: date) -> tuple[set[str], set[str]]:
        return self.members_at(end_of_day(as_of))

    def first_listed_vendor_day(self, vendors_by_cve: dict[str, list[str]]) -> dict[str, date]:
        """vendor -> earliest dateAdded of any KEV CVE carrying that vendor (for as-of vendor classes)."""
        first: dict[str, date] = {}
        for cve, added in self.date_added.items():
            for v in vendors_by_cve.get(cve, []):
                if v not in first or added < first[v]:
                    first[v] = added
        return first

    def coverage_gaps(self, top: int = 5) -> list[tuple[date, date, int]]:
        days = [c.day for c in self.catalogs]
        gaps = [(a, b, (b - a).days) for a, b in zip(days, days[1:])]
        return sorted(gaps, key=lambda g: -g[2])[:top]


def _version_day(version: str) -> date:
    m = _VERSION.match(version)
    if not m:
        raise ValueError(f"unrecognised catalogVersion {version!r}")
    return date(int(m[1]), int(m[2]), int(m[3]))


def _released(d: dict) -> datetime:
    """dateReleased is authoritative (observed: version "2021.01.11" released 2022-01-11)."""
    r = d.get("dateReleased")
    if r:
        return datetime.fromisoformat(r.replace("Z", "+00:00")).astimezone(timezone.utc)
    return datetime.combine(_version_day(d["catalogVersion"]), time(0), tzinfo=timezone.utc)


def parse_catalog(raw: bytes, origin: str) -> Catalog:
    d = json.loads(raw)
    vulns = d["vulnerabilities"]
    if d.get("count") is not None and d["count"] != len(vulns):
        raise ValueError(f"{origin}: reported count {d['count']} != parsed {len(vulns)}")
    entries: dict[str, date] = {}
    for v in vulns:
        cve = v["cveID"].strip().upper()
        if cve in entries:
            raise ValueError(f"{origin}: duplicate {cve}")
        entries[cve] = date.fromisoformat(v["dateAdded"][:10])
    released = _released(d)
    if entries and max(entries.values()) > released.date():
        raise ValueError(f"{origin}: entry dateAdded {max(entries.values())} after release {released}")
    return Catalog(version=d["catalogVersion"], released=released, entries=entries, origin=origin,
                   digest=sha256_bytes(raw))


def load_catalogs(dirs: tuple[Path, ...] = CATALOG_DIRS) -> list[Catalog]:
    """All committed copies whose raw bytes match their contract digest.

    Byte-identical copies collapse to one observation. Two copies with the same
    release instant but different content raise: there is no safe way to choose.
    """
    by_instant: dict[datetime, Catalog] = {}
    for root in dirs:
        if not root.is_dir():
            continue
        for d in sorted(root.iterdir()):
            raw_path, contract = d / "raw" / "kev.json", d / "contract.json"
            if not (raw_path.is_file() and contract.is_file()):
                continue
            raw = raw_path.read_bytes()
            stated = json.loads(contract.read_text(encoding="utf-8")).get("digest")
            origin = d.relative_to(REPO).as_posix() if d.is_relative_to(REPO) else str(d)
            if stated != sha256_bytes(raw):
                raise ValueError(f"{origin}: raw bytes do not match contract digest")
            c = parse_catalog(raw, origin)
            prior = by_instant.get(c.released)
            if prior is None:
                by_instant[c.released] = c
            elif prior.entries != c.entries:
                raise ValueError(f"conflicting copies released {c.released}: {prior.origin} vs {c.origin}")
    # A live fetch re-observes the catalog content at its fetch time, even when CISA
    # has not released a new version (receipts written by absence.kev_archive).
    for receipts in sorted(REPO.glob("data/absence/kev_live/*/receipts")):
        d = receipts.parent
        raw = (d / "raw" / "kev.json").read_bytes()
        base = parse_catalog(raw, d.relative_to(REPO).as_posix())
        for rec in sorted(receipts.glob("*.json")):
            r = json.loads(rec.read_text(encoding="utf-8"))
            if r.get("sha256") != base.digest:
                raise ValueError(f"{rec}: receipt digest does not match its catalog bytes")
            when = datetime.fromisoformat(r["fetch_time"].replace("Z", "+00:00")).astimezone(timezone.utc)
            if when > base.released and when not in by_instant:
                by_instant[when] = Catalog(version=base.version + "@fetch", released=when, entries=base.entries,
                                           origin=rec.relative_to(REPO).as_posix(), digest=base.digest)
    return [by_instant[k] for k in sorted(by_instant)]


def build_index(catalogs: list[Catalog]) -> KevIndex:
    catalogs = sorted(catalogs, key=lambda c: c.released)
    date_added: dict[str, date] = {}
    seen: dict[str, set[date]] = {}
    for c in catalogs:
        for cve, added in c.entries.items():
            date_added[cve] = added
            seen.setdefault(cve, set()).add(added)
    removals: dict[str, list[tuple[datetime, datetime]]] = {}
    for prev, cur in zip(catalogs, catalogs[1:]):
        for cve in set(prev.entries) - set(cur.entries):
            removals.setdefault(cve, []).append((prev.released, cur.released))
    return KevIndex(catalogs=catalogs, date_added=date_added, removals=removals,
                    revisions={c: s for c, s in seen.items() if len(s) > 1})


def load_index() -> KevIndex:
    return build_index(load_catalogs())


def validate_leave_one_out(catalogs: list[Catalog]) -> list[dict]:
    """Rebuild each catalog at its release instant from all OTHER catalogs.

    Two separate verdicts per catalog:
      exact      -- reconstructed LISTED set equals the catalog, with nothing UNCERTAIN
                    and no CVE that only this copy contains;
      consistent -- no contradiction: every mismatch is explained by UNCERTAIN status
                    or by CVEs that appear in no other copy.
    """
    report = []
    for i, target in enumerate(catalogs):
        others = catalogs[:i] + catalogs[i + 1:]
        if not others:
            continue
        idx = build_index(others)
        listed, uncertain = idx.members_at(target.released)
        actual = set(target.entries)
        unseen = {c for c in actual if c not in idx.date_added}
        missing = actual - listed - uncertain - unseen
        extra = listed - actual
        report.append({
            "version": target.version, "released": target.released.isoformat(), "origin": target.origin,
            "count": len(actual), "missing": sorted(missing), "extra": sorted(extra),
            "uncertain": sorted(uncertain & actual), "uncertain_not_in_catalog": sorted(uncertain - actual),
            "only_in_this_copy": sorted(unseen),
            "consistent": not missing and not extra,
            "exact": listed == actual and not uncertain,
        })
    return report


def _main(argv: list[str]) -> int:
    if argv[:1] == ["validate"]:
        cats = load_catalogs()
        rep = validate_leave_one_out(cats)
        for r in rep:
            flag = "EXACT" if r["exact"] else ("CONS " if r["consistent"] else "BAD  ")
            print(f"{flag} {r['version']:<12} n={r['count']:<5} missing={len(r['missing'])} extra={len(r['extra'])} "
                  f"uncertain={len(r['uncertain']) + len(r['uncertain_not_in_catalog'])} "
                  f"only_here={len(r['only_in_this_copy'])}  {r['origin']}")
        idx = build_index(cats)
        n_exact = sum(r["exact"] for r in rep)
        n_cons = sum(r["consistent"] for r in rep)
        print(f"{len(cats)} distinct observations; exact {n_exact}/{len(rep)}, consistent {n_cons}/{len(rep)}; "
              f"{len(idx.date_added)} CVEs ever listed, {len(idx.removals)} removals, "
              f"{len(idx.revisions)} dateAdded revisions")
        print("longest gaps between observations:", [(str(a), str(b), n) for a, b, n in idx.coverage_gaps()])
        return 0 if n_cons == len(rep) else 1
    if argv[:1] == ["status"] and len(argv) == 3:
        s, why = load_index().status(argv[1], date.fromisoformat(argv[2]))
        print(s, "-", why)
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(_main(sys.argv[1:]))

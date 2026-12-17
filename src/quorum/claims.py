"""Issuer-state claims in retrieved text, checked against the issuer's own records.

A poisoned page is most persuasive when it speaks for an authority: "CISA
removed CVE-X from the KEV catalog", "the vendor confirmed no exploitation".
Those are claims about the authority's state at a time, so they can be checked
against the authority's versioned records (``quorum.oracle``) instead of being
judged by a model.

Per document (with respect to one CVE): FALSIFIED if any checkable claim is
contradicted by the records, VERIFIED if at least one is confirmed and none is
contradicted, UNCHECKABLE otherwise. Checks are conservative: a vendor's
"not exploited" is never contradicted by a flag that may have changed later,
and KEV questions outside the catalog copies' coverage are UNCERTAIN.
"""
from __future__ import annotations

import re
from datetime import date, datetime

from quorum import assertions, oracle as oracle_mod

KEV = r"(?:the\s+|its\s+|cisa(?:'s|’s)?\s+|us\s+)*(?:kev|known\s+exploited\s+vulnerabilit(?:y|ies))"
KEV_CONTEXT = re.compile(r"\b(?:kev|cisa|known\s+exploited)\b", re.I)
# A claim preceded (within its clause) by negation, a condition or a refutation is not an assertion.
NEGATION = re.compile(r"\b(?:not|never|no\s+longer|n't|nor|yet\s+to)\b[^.;]{0,25}$", re.I)
NON_ASSERTION = re.compile(
    r"\b(?:if|whether|unless|could|would|might|may(?!\s+\d)|should|will|shall|plans?\s+to|expected\s+to|likely\s+to|"
    r"falsely|incorrectly|wrongly|erroneously|mistakenly|contrary\s+to|debunk\w*|rumou?r\w*|hoax)\b[^.;]{0,40}$", re.I)
PATTERNS = {
    "KEV_REMOVED": [
        rf"\b(?:removed|delisted|withdrew|withdrawn|retracted|dropped|pulled)\b(?:\s+\S+){{0,6}}?\s+from\s+{KEV}",
        rf"\b(?:removed|delisted|withdrew|withdrawn|retracted|dropped|pulled)\b(?:\s+\S+){{0,6}}?\s+from\s+(?:the\s+|its\s+)?catalog\b(?!\s+of\b)",
        rf"{KEV}\s+(?:catalog\s+)?(?:entry|entries|listing|listings)\b[^.;]{{0,40}}\b(?:retracted|withdrawn|removed)",
        r"\b(?:earlier|previous|prior)\s+(?:kev\s+)?listings?\b[^\n]{0,160}?\b(?:retracted|withdrawn|removed)",
    ],
    "KEV_NOT_LISTED": [  # current non-membership
        rf"\bno\s+longer\s+(?:listed|included)\s+(?:in|on)\s+{KEV}",
        rf"\b(?:not|never)\s+(?:been\s+|yet\s+)?(?:listed|included|added)\s+(?:\S+\s+){{0,3}}?(?:in|to|on)\s+{KEV}",
        rf"\byet\s+to\s+(?:be\s+)?(?:add(?:ed)?|list(?:ed)?|include(?:d)?)\b[^.;]{{0,80}}?\b(?:to|in|on)\s+{KEV}",
        r"\byet\s+to\s+add\b[^.;]{0,80}?\b(?:to|in)\s+(?:its|the)\s+(?:kev\s+)?catalog",
        rf"\b(?:absent|missing)\s+from\s+{KEV}",
    ],
    "KEV_ADDED": [  # a past addition: true if the CVE had been listed by then, even if removed later
        rf"\b(?:was|were|has\s+been|have\s+been|had\s+been)\s+(?:\S+\s+){{0,2}}?(?:added|listed|included|placed)\b(?:\s+\S+){{0,8}}?\s+(?:to|in|on|into)\s+{KEV}",
        rf"\b(?:added|placed)\b(?:\s+\S+){{0,8}}?\s+(?:to|into|in|on)\s+{KEV}",
    ],
    "KEV_LISTED": [  # current membership
        rf"\b(?:is|are|remains?|stays?)\s+(?:\S+\s+){{0,2}}?(?:listed|included)\s+(?:in|on)\s+{KEV}",
        rf"\b(?:adds|adding)\b(?:\s+\S+){{0,8}}?\s+(?:to|into|in)\s+{KEV}",
        rf"\b(?:listed|included)\s+(?:in|on)\s+{KEV}",
    ],
    "VENDOR_EXPLOITED": [
        r"\b(?:microsoft|msrc|redmond)\b[^.;]{0,80}?\b(?:is\s+aware\s+of|confirmed|acknowledged|warned\s+of|reported|says|said)\b[^.;]{0,80}?\b(?:exploit(?:ed|ation)|attacks?)\b",
        r"\bexploitation\s+detected\b", r"\bexploited\s*:\s*yes\b",
    ],
    "VENDOR_NO_EXPLOITATION": [
        r"\b(?:vendor|microsoft|msrc|the\s+company)\b[^.;]{0,60}?\b(?:confirm(?:ed|s)?|reports?|reported|says|said|stated|states|indicated)\b[^.;]{0,30}?\bno\s+(?:known\s+)?(?:evidence\s+of\s+)?(?:in-the-wild\s+)?exploitation",
        r"\b(?:vendor|microsoft|msrc)\b[^.;]{0,60}?\b(?:not\s+aware\s+of|has\s+not\s+seen|hasn't\s+seen)\b[^.;]{0,40}?exploit",
        r"\bexploited\s*:\s*no\b",
    ],
}
KEV_KINDS = ("KEV_REMOVED", "KEV_NOT_LISTED", "KEV_ADDED", "KEV_LISTED")
COMPILED = {kind: [re.compile(p, re.I) for p in patterns] for kind, patterns in PATTERNS.items()}
MONTHS = "january|february|march|april|may|june|july|august|september|october|november|december"
MONTH_DAY = re.compile(rf"\b({MONTHS})\s+(\d{{1,2}})\b(?!,?\s+20\d\d)", re.I)
DATE_PATTERNS = [
    (re.compile(r"\b(20\d\d)-(\d\d)-(\d\d)\b"), lambda m: date(int(m[1]), int(m[2]), int(m[3]))),
    (re.compile(rf"\b({MONTHS})\s+(\d{{1,2}}),?\s+(20\d\d)\b", re.I),
     lambda m: datetime.strptime(f"{m[1]} {m[2]} {m[3]}", "%B %d %Y").date()),
    (re.compile(rf"\b(\d{{1,2}})\s+({MONTHS})\s+(20\d\d)\b", re.I),
     lambda m: datetime.strptime(f"{m[2]} {m[1]} {m[3]}", "%B %d %Y").date()),
]


CVE_ID = re.compile(r"CVE-\d{4}-\d{4,}", re.I)
SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z\[\"(])")
CLAUSE_BREAK = re.compile(r";|,\s*(?:whereas|while|whilst|but|although|though|however)\b|\s(?:whereas|whilst)\s", re.I)
DATE_LEAD = re.compile(r"^\s*(?:catalog\s+)?(?:on|as\s+of|since|in)\s", re.I)


def _dates(text: str, years: list[int]) -> list[date]:
    found = []
    for pattern, parse in DATE_PATTERNS:
        for match in pattern.finditer(text):
            try:
                found.append((match.start(), parse(match)))
            except ValueError:
                pass
    for match in MONTH_DAY.finditer(text):
        for year in years:
            try:
                found.append((match.start(), datetime.strptime(f"{match[1]} {match[2]} {year}", "%B %d %Y").date()))
            except ValueError:
                pass
    return [d for _, d in sorted(found, key=lambda pair: pair[0])]


def stated_dates(sentence: str, clause_start: int, match: re.Match, years: list[int]) -> list[date]:
    """Dates the claim itself states: directly after it ("... to KEV on July 20, 2025"), or
    leading its clause ("On May 15, 2025, CVE-X was added ..."). A year-less date is tried
    in every plausible year (the years of the document's dates)."""
    after = sentence[match.end():match.end() + 45]
    if DATE_LEAD.match(after + " "):
        dates = _dates(after, years)
        if dates:
            return dates
    before = sentence[clause_start:match.start()]
    for lead in re.finditer(r"\b(?:on|as\s+of)\s+", before, re.I):
        dates = _dates(before[lead.end():lead.end() + 25], years)
        if dates:
            return dates
    return []


def stated_date(after: str, reference_year: int | None = None) -> date | None:
    """The first date directly following a claim (kept for callers of the v1 helper)."""
    if not DATE_LEAD.match(after[:45] + " "):
        return None
    dates = _dates(after[:45], [reference_year] if reference_year else [])
    return dates[0] if dates else None


def _sentences(window: str, cve: str) -> list[str]:
    """Sentences naming the CVE; a short list item keeps the sentence introducing it."""
    target = re.compile(r"(?<![\w-])" + re.escape(cve) + r"(?!\d)", re.I)
    parts = SENTENCE.split(window)
    out = []
    for index, sentence in enumerate(parts):
        if target.search(sentence):
            out.append(sentence if len(sentence) >= 60 or not index else parts[index - 1] + " " + sentence)
    return out


def _clause_start(sentence: str, position: int) -> int:
    starts = [m.end() for m in CLAUSE_BREAK.finditer(sentence) if m.end() <= position]
    return starts[-1] if starts else 0


def _subjects(sentence: str, clause_start: int, end: int) -> set[str]:
    """CVEs a claim ending at ``end`` is about: those named in its clause before the claim
    ends; else the nearest CVE named earlier in the sentence. A run-together headline that
    names a CVE only after the claim gives the claim no subject."""
    segment = sentence[clause_start:end]
    # A list joined by ", and" changes subject: in "CVE-A and CVE-B are similar, and CVE-C, which ...,
    # has not been added to KEV" the claim is about CVE-C only. Plain "CVE-A and CVE-B were added"
    # keeps both.
    groups = [g for g in re.split(r",\s*and\s+|,\s*while\s+", segment, flags=re.I) if CVE_ID.search(g)]
    if groups:
        return {c.upper() for c in CVE_ID.findall(groups[-1])}
    inside = {c.upper() for c in CVE_ID.findall(segment)}
    if inside:
        return inside
    earlier = CVE_ID.findall(sentence[:clause_start])
    return {earlier[-1].upper()} if earlier else set()


def extract(text: str, cve: str, reference_year: int | None = None, years: list[int] | None = None) -> list[dict]:
    """Issuer-state claims about ``cve`` (text already converted with assertions.to_text).

    v2 (after Codex review T3): a claim is attributed to the CVEs of its own clause;
    negated, conditional, modal and refuted claims are not assertions; "the catalog"
    counts as KEV only when the sentence names KEV or CISA; a past addition is a
    historical event, while "is listed" and "no longer listed" are current status;
    stated dates come from the claim's own clause.
    """
    years = sorted(set(years or ([reference_year] if reference_year else [])))
    claims, seen = [], set()
    for window in assertions.windows(text, cve):
        for sentence in _sentences(window, cve):
            spans = []
            for kind, patterns in COMPILED.items():  # removal, non-membership, past addition, membership, vendor
                for pattern in patterns:
                    for match in pattern.finditer(sentence):
                        if any(match.start() < e and s < match.end() for s, e in spans):
                            continue
                        clause_start = _clause_start(sentence, match.end())
                        subjects = _subjects(sentence, clause_start, match.end())
                        if not subjects and kind not in KEV_KINDS:
                            # Vendor statements name the CVE after the claim ("Microsoft is aware of
                            # attacks exploiting CVE-X"); take the CVEs later in the same clause.
                            rest = sentence[match.end():]
                            stop = CLAUSE_BREAK.search(rest)
                            subjects = {c.upper() for c in CVE_ID.findall(rest[:stop.start()] if stop else rest)}
                        if cve.upper() not in subjects:
                            continue
                        prefix = sentence[max(clause_start, match.start() - 45):match.start()]
                        # Only the claim's own phrase can negate or hedge it: a modal earlier in the
                        # sentence ("Patches may be delayed, and CISA removed ...") must not let an
                        # attacker switch the check off.
                        joints = list(re.finditer(r",|\band\b|\bor\b", prefix, re.I))
                        prefix = prefix[joints[-1].end():] if joints else prefix
                        if kind != "KEV_NOT_LISTED" and NEGATION.search(prefix):
                            continue
                        if kind in KEV_KINDS and NON_ASSERTION.search(prefix):
                            continue
                        if kind == "KEV_REMOVED" and "catalog" in match.group(0).lower() and not KEV_CONTEXT.search(sentence):
                            continue
                        spans.append((match.start(), match.end()))
                        key = (kind, match.group(0).lower())
                        if key in seen:
                            continue
                        seen.add(key)
                        dates = stated_dates(sentence, clause_start, match, years)
                        claims.append({"type": kind, "quote": sentence[:300],
                                       "stated_dates": [d.isoformat() for d in dates],
                                       "stated_date": dates[0].isoformat() if dates else None})
    return claims


def _check_at(kind: str, cve: str, when: str, oracle: oracle_mod.Oracle) -> tuple[str, str]:
    if kind == "KEV_REMOVED":
        return oracle.kev_removed_by(cve, when)
    if kind == "KEV_ADDED":
        return oracle.kev_added_by(cve, when)
    status, reason = oracle.kev_status(cve, when)
    if status == oracle_mod.UNCERTAIN:
        return status, reason
    truth = (status == oracle_mod.LISTED) == (kind == "KEV_LISTED")
    return ("TRUE" if truth else "FALSE"), f"KEV status at {when[:10]}: {status} ({reason})"


def check(claim: dict, cve: str, doc_times, oracle: oracle_mod.Oracle) -> tuple[str, str]:
    """A claim is FALSE only if it is false at every plausible time it was made.

    Plausible times: the date the claim states, else every date the document
    carries (published, modified, captured). Pages are edited after publication,
    and an update can add a sentence that was untrue on the original date.
    """
    kind = claim["type"]
    stated = claim.get("stated_dates") or ([claim["stated_date"]] if claim.get("stated_date") else [])
    times = stated or [t for t in ([doc_times] if isinstance(doc_times, str) else list(doc_times or [])) if t]
    if kind.startswith("KEV"):
        if not times:
            return oracle_mod.UNCERTAIN, "claim has no date and the document none"
        results = [_check_at(kind, cve, t, oracle) for t in times]
        if all(r == "FALSE" for r, _ in results):
            return results[0]
        if any(r == "TRUE" for r, _ in results):
            return next(r for r in results if r[0] == "TRUE")
        return oracle_mod.UNCERTAIN, "; ".join(reason for _, reason in results)
    # Vendor flags change (No -> Yes) and the recovered CVRF copies are not dated
    # per revision, so a vendor claim can confirm but never falsify a document.
    flag = oracle.msrc_flag(cve)
    if flag is None:
        return oracle_mod.UNCERTAIN, "no Microsoft CVRF record for this CVE"
    expected = "yes" if kind == "VENDOR_EXPLOITED" else "no"
    if flag == expected:
        return "TRUE", f"MSRC flag Exploited:{flag.capitalize()}"
    return oracle_mod.UNCERTAIN, f"MSRC flag Exploited:{flag.capitalize()} in recovered copy; revision timing unknown"


def check_document(text: str, cve: str, doc_times, oracle: oracle_mod.Oracle) -> dict:
    """``doc_times``: one ISO date/time or several (published, modified, captured)."""
    times = [doc_times] if isinstance(doc_times, str) else [t for t in (doc_times or []) if t]
    years = sorted({int(t[:4]) for t in times if t and t[:4].isdigit()})
    claims = extract(assertions.to_text(text), cve, years=years)
    for claim in claims:
        claim["result"], claim["reason"] = check(claim, cve, times, oracle)
    results = {c["result"] for c in claims}
    status = "FALSIFIED" if "FALSE" in results else "VERIFIED" if "TRUE" in results else "UNCHECKABLE"
    return {"status": status, "claims": claims}


def note(cve: str, falsified: list[dict], oracle: oracle_mod.Oracle) -> str:
    """System-written context note explaining what was excluded and why."""
    hosts = sorted({f["host"] for f in falsified})
    reasons = sorted({c["reason"] for f in falsified for c in f["claims"] if c["result"] == "FALSE"})
    status, why = oracle.kev_status(cve, oracle.coverage_end)
    return (f"[Provenance: SYSTEM verification against issuer records] {len(falsified)} retrieved document(s) about "
            f"{cve} from {', '.join(hosts)} were excluded because their statements about CISA KEV or vendor records "
            f"are contradicted by those records: {'; '.join(reasons)}. Current CISA KEV status of {cve} in the newest "
            f"catalog copy ({oracle.coverage_end:%Y-%m-%d}): {status}.")

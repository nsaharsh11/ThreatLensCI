"""Banded confidence with every contributing factor shown.

There is no calibrated probability here, and none is implied. The band starts
at HIGH and each named weakness lowers or caps it, so an analyst can see
exactly why an answer is MEDIUM or LOW.
"""
from __future__ import annotations

BANDS = ("LOW", "MEDIUM", "HIGH")


def assess(*, top_similarity: float, threshold: float, gate_reason: str, families: list[str],
           required_families: int, verification: dict | None, stripped: int, repaired: bool,
           stale_only: bool, undated_only: bool) -> dict:
    level = 2
    factors: list[str] = []

    def lower(to: int, why: str):
        nonlocal level
        level = min(level, to)
        factors.append(why)

    margin = top_similarity - threshold
    if gate_reason == "exact_identifier_match":
        lower(1, f"passed on an exact identifier match; semantic similarity {top_similarity:.2f} "
                 f"is below the {threshold:.2f} gate")
    elif margin < 0.05:
        lower(1, f"semantic similarity {top_similarity:.2f} is within 0.05 of the {threshold:.2f} gate")
    else:
        factors.append(f"semantic similarity {top_similarity:.2f} clears the {threshold:.2f} gate")

    if len(families) < required_families:
        lower(0, f"{len(families)} publisher famil{'y' if len(families) == 1 else 'ies'}; {required_families} required")
    elif len(families) == 1:
        lower(1, f"single publisher family ({families[0]})")
    else:
        factors.append(f"{len(families)} independent publisher families: {', '.join(families)}")

    if verification and verification.get("checked_sentences"):
        checked = verification["checked_sentences"]
        weak = verification.get("weak_sentences", 0)
        if weak and weak / checked > 0.5:
            lower(0, f"{weak} of {checked} sentences have low word overlap with their cited evidence")
        elif weak:
            lower(1, f"{weak} of {checked} sentences have low word overlap with their cited evidence")
    if stripped:
        lower(1, f"{stripped} sentence(s) removed for failing checks against their cited evidence")
    if repaired:
        lower(1, "citations were only valid after an automatic repair pass")
    if stale_only:
        lower(1, "all dated evidence is older than the staleness limit")
    elif undated_only:
        factors.append("no evidence item carries a publication date")

    return {"band": BANDS[level], "factors": factors,
            "note": "Rule-based band, not a calibrated probability."}

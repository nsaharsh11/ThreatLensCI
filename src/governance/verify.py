"""Post-generation verification of each cited sentence against the evidence it cites.

Two kinds of check, with deliberately different consequences:

Hard checks (deterministic, enforced: failing sentences are removed or the
answer is escalated):
  * entity check - every CVE, ATT&CK ID, hash, IPv4, URL and domain in the
    sentence must occur in an evidence item that THIS sentence cites. An
    identifier that exists elsewhere in the corpus, or in an evidence item the
    sentence does not cite, still fails.
  * literal check - every version/decimal (``2.15.0``, ``9.8``), ISO date and
    percentage in the sentence must occur in the cited evidence.
  * explicit polarity reversal - an otherwise identical sentence in cited
    evidence has the opposite simple negation. This narrow check is not NLI.

Soft check (informational, lowers confidence but never removes text):
  * lexical support - the share of the sentence's content words found in the
    cited evidence. This is word overlap, NOT entailment: a sentence can share
    every word with its source and still misstate it. A "lexical_match" label
    is not proof that the source says what the sentence says.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field

from . import entities

CITATION_RE = re.compile(r"\[Source:\s*([^\]]+?)\s*\]")
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")
SECTION_HEADERS = ("summary", "key evidence", "recommended actions")
_LIST_MARKER_RE = re.compile(r"^\s*(?:[-*+•]|\d+[.)])\s+")
_LITERAL_RE = re.compile(r"(?<![\w.])(?:\d{4}-\d{2}-\d{2}|\d+(?:\.\d+)+|\d+(?:\.\d+)?%)(?![\w])")
_WORD_RE = re.compile(r"[a-z0-9][a-z0-9_-]{2,}")
_STOPWORDS = {
    "the", "and", "for", "are", "was", "were", "this", "that", "with", "from", "has", "have", "had",
    "not", "but", "its", "it's", "into", "than", "then", "there", "their", "they", "which", "who",
    "will", "would", "should", "could", "can", "may", "might", "must", "also", "any", "all", "each",
    "per", "via", "such", "these", "those", "been", "being", "other", "more", "most", "some", "only",
    "about", "over", "under", "after", "before", "when", "where", "while", "what", "how", "why",
    "you", "your", "our", "out", "use", "used", "using", "does", "did", "doing", "one", "two",
    "source", "evidence", "context", "according", "states", "stated", "listed", "indicates",
}


def _support_min() -> float:
    try:
        value = float(os.getenv("RAGSEC_SUPPORT_MIN", "0.5"))
    except ValueError:
        return 0.5
    return min(1.0, max(0.0, value))


@dataclass
class Claim:
    line_index: int
    text: str                      # original text including its citations
    body: str                      # text with citations and list markers removed
    cited_ids: list[str]
    entity_failures: list[str] = field(default_factory=list)
    literal_failures: list[str] = field(default_factory=list)
    contradiction_failures: list[str] = field(default_factory=list)
    support: float | None = None
    label: str = "lexical_match"   # lexical_match | weak | unsupported

    @property
    def hard_failure(self) -> bool:
        return bool(self.entity_failures or self.literal_failures or self.contradiction_failures)

    def reasons(self) -> list[str]:
        out = [f"'{e}' is not in the evidence this sentence cites" for e in self.entity_failures]
        out += [f"value '{v}' is not in the evidence this sentence cites" for v in self.literal_failures]
        out += self.contradiction_failures
        return out


@dataclass
class Result:
    lines: list[str]
    claims: list[Claim]

    @property
    def checked(self) -> int:
        return len(self.claims)

    @property
    def unsupported(self) -> list[Claim]:
        return [c for c in self.claims if c.hard_failure]

    @property
    def weak(self) -> list[Claim]:
        return [c for c in self.claims if c.label == "weak"]

    def summary(self) -> dict:
        return {"checked_sentences": self.checked, "unsupported_sentences": len(self.unsupported),
                "weak_sentences": len(self.weak),
                "unsupported_statement_rate": round(len(self.unsupported) / self.checked, 4) if self.checked else None,
                "semantic_entailment_checked": False,
                "method": "entity+literal+explicit polarity reversal checks (hard); word overlap (soft, not entailment)"}


def _is_heading(line: str) -> bool:
    return line.strip().lstrip("#").strip().strip("* ").rstrip(":").casefold() in SECTION_HEADERS


def split_claims(text: str) -> tuple[list[str], list[Claim]]:
    """Split an answer into cited claims, using the same rules as rag_chain._uncited_claims."""
    lines = (text or "").splitlines()
    claims: list[Claim] = []
    for index, line in enumerate(lines):
        if _is_heading(line) or not line.strip():
            continue
        line_claims: list[Claim] = []
        for segment in _SENTENCE_SPLIT_RE.split(line):
            ids = [m.strip() for m in CITATION_RE.findall(segment)]
            body = _LIST_MARKER_RE.sub("", CITATION_RE.sub(" ", segment))
            body = re.sub(r"\s+([.,;:!?])", r"\1", re.sub(r"\s{2,}", " ", body)).strip()
            if not any(ch.isalnum() for ch in body):
                if ids and line_claims:          # a trailing citation belongs to the sentence before it
                    line_claims[-1].text += " " + segment.strip()
                    line_claims[-1].cited_ids += ids
                continue
            line_claims.append(Claim(index, segment.strip(), body, ids))
        claims.extend(line_claims)
    return lines, claims


def _literal_in(literal: str, normalized_text: str) -> bool:
    """Whole-value match, so '9.8' is not found inside '19.85' and '2.1' not inside '2.15.0'."""
    pattern = r"(?<![\d.])" + re.escape(literal.casefold()) + r"(?!\d|\.\d)"
    return re.search(pattern, normalized_text) is not None


def _content_words(text: str) -> set[str]:
    return {w for w in _WORD_RE.findall(text.casefold()) if w not in _STOPWORDS}


def _simple_proposition(text: str) -> tuple[tuple[str, ...], bool] | None:
    """Comparable wording with at most one explicit negation removed.

    Preserve word order, entities, qualifiers and temporal scope. Deliberately
    decline ambiguous/multiple negation and 'not only'; this is a conservative
    detector of a narrow contradiction, not general semantic verification.
    """
    text = entities.normalize(text).replace("\u2019", "'")
    text = re.sub(r"\b(can't|cannot)\b", "can not", text)
    text = re.sub(r"\bwon't\b", "will not", text)
    text = re.sub(r"\b([a-z]+)n't\b", r"\1 not", text)
    if re.search(r"\bnot\s+(?:only|just|necessarily|always|entirely)\b", text):
        return None
    words = re.findall(r"[a-z0-9]+(?:[-.][a-z0-9]+)*", text)
    negatives = [w for w in words if w in {"not", "never", "no"}]
    if len(negatives) > 1:
        return None
    skeleton = tuple(w for w in words if w not in {"not", "never", "no"})
    return (skeleton, bool(negatives)) if len(skeleton) >= 3 else None


def _explicit_reversal(body: str, cited_texts: list[str]) -> bool:
    proposition = _simple_proposition(body)
    if proposition is None:
        return False
    for text in cited_texts:
        for sentence in re.split(r"(?<=[.!?])\s+|[\r\n]+", text):
            other = _simple_proposition(sentence)
            if other is not None and proposition[0] == other[0] and proposition[1] != other[1]:
                return True
    return False


def verify(answer: str, evidence_by_id: dict[str, str], *, exempt_values: set[str] | None = None) -> Result:
    """Check every cited sentence. ``evidence_by_id`` maps source_id -> evidence text.

    ``exempt_values`` are internal values the analyst supplied (masked before
    generation); repeating them is not an invented indicator.
    """
    exempt = {entities.normalize(v) for v in (exempt_values or set())}
    normalized_evidence = {sid: entities.normalize(text) for sid, text in evidence_by_id.items()}
    threshold = _support_min()
    lines, claims = split_claims(answer)
    for claim in claims:
        cited_texts = [normalized_evidence.get(sid, "") for sid in dict.fromkeys(claim.cited_ids)]
        cited_text = " ".join(cited_texts)
        if _explicit_reversal(claim.body, cited_texts):
            claim.contradiction_failures.append("explicit negation reverses the same statement in cited evidence")
        found = entities.extract(claim.body)
        for value in sorted(entities.flatten(found)):
            if entities.normalize(value) in exempt:
                continue
            if not entities.mentioned_in(value, cited_text):
                claim.entity_failures.append(value)
        body_without_entities = claim.body
        for value in entities.flatten(found):
            body_without_entities = re.sub(re.escape(value), " ", body_without_entities, flags=re.IGNORECASE)
        for literal in dict.fromkeys(_LITERAL_RE.findall(entities.defang(body_without_entities))):
            if not _literal_in(literal, cited_text):
                claim.literal_failures.append(literal)
        words = _content_words(entities.defang(claim.body))
        if words:
            claim.support = round(len({w for w in words if w in cited_text}) / len(words), 3)
        if claim.hard_failure:
            claim.label = "unsupported"
        elif claim.support is not None and claim.support < threshold:
            claim.label = "weak"
    return Result(lines, claims)


def strip_unsupported(result: Result) -> tuple[str, int]:
    """Remove sentences that failed a hard check; drop lines left with no content."""
    drop: dict[int, list[str]] = {}
    for claim in result.unsupported:
        drop.setdefault(claim.line_index, []).append(claim.text)
    kept_lines = []
    for index, line in enumerate(result.lines):
        if index not in drop:
            kept_lines.append(line)
            continue
        new_line = line
        for text in drop[index]:
            new_line = new_line.replace(text, "", 1)
        remainder = _LIST_MARKER_RE.sub("", CITATION_RE.sub(" ", new_line)).strip()
        if any(ch.isalnum() for ch in remainder):
            prefix = _LIST_MARKER_RE.match(line)
            body = _LIST_MARKER_RE.sub("", new_line).strip()
            kept_lines.append(((prefix.group(0) if prefix else "") + re.sub(r"\s{2,}", " ", body)).rstrip())
    # Remove headings whose section became empty.
    cleaned = []
    for index, line in enumerate(kept_lines):
        if _is_heading(line):
            following = next((l for l in kept_lines[index + 1:] if l.strip()), None)
            if following is None or _is_heading(following):
                continue
        cleaned.append(line)
    return "\n".join(cleaned).strip(), len(result.unsupported)


def remaining_claims(text: str) -> int:
    return len(split_claims(text)[1])

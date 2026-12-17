"""Rule-based exploitation assertions about one CVE in one document.

Deliberately simple and auditable: a paragraph that names the CVE (or the
paragraph just before a short list item naming it) is searched for
in-the-wild exploitation language. Hypothetical phrasing ("could be exploited")
and Microsoft's exploitability-index wording ("Exploitation More Likely") are
not reports. Every hit carries the literal quote for human review; precision is
measured by hand, not assumed.
"""
from __future__ import annotations

import html
import re

_BLOCK = re.compile(r"<\s*(?:/?(?:p|li|ul|ol|h[1-6]|div|tr|td|th|table|section|article|blockquote|pre)|br\s*/?)\b[^>]*>", re.I)
_DROP = re.compile(r"<(script|style|noscript|svg|nav|footer|header)\b.*?</\1\s*>", re.I | re.S)
_TAG = re.compile(r"<[^>]+>")

REPORT = [
    r"exploited\s+in\s+the\s+wild", r"in[- ]the[- ]wild\s+(?:exploitation|attacks?|exploits?)",
    r"exploitation\s+in\s+the\s+wild", r"\bactively\s+(?:being\s+)?exploited", r"\bactive(?:ly)?\s+exploitation",
    r"under\s+active\s+(?:attack|exploitation)", r"exploited\s+(?:in|as\s+part\s+of|during)\s+(?:\w+\s+){0,2}(?:attacks?|campaigns?|intrusions?|operations?)",
    r"\b(?:has|have|had)\s+(?:been\s+)?(?:actively\s+)?exploited", r"\b(?:started|began|begun|are|is|were|was|been|actively)\s+exploiting\b",
    r"\b(?:affiliates?|gangs?|groups?|crews?)\s+(?:\w+\s+){0,2}?exploit(?:ed|ing|s)\b",r"\b(?:was|were|is|are)\s+(?:being\s+|actively\s+)?exploited",
    r"\bexploited\s+by\b", r"\bexploited\s+as\s+(?:an?\s+)?zero[- ]days?", r"\bzero[- ]day\s+(?:exploitation|attacks?)",
    r"\b(?:attackers|adversaries|threat\s+actors?|hackers|botnets?|ransomware(?:\s+gangs?|\s+groups?|\s+operators?)?|operators|apt\s*\d*|actors?|campaigns?|malware)\s+(?:\w+\s+){0,3}?(?:exploit(?:ed|ing|s)|leverag(?:ed|ing|es)|abus(?:ed|ing|es)|weaponi[sz](?:ed|ing|es)|target(?:ed|ing|s))\b",
    r"exploit(?:ation)?\s+attempts", r"observed\s+(?:\w+\s+){0,3}exploit", r"exploitation\s+(?:activity|detected|has\s+been\s+(?:observed|detected)|was\s+(?:observed|detected))",
    r"(?:used|leveraged|weaponi[sz]ed|abused)\s+in\s+(?:the\s+)?(?:\w+\s+){0,2}(?:attacks?|campaigns?|intrusions?|operations?)",
    r"aware\s+(?:of|that)\s+(?:\w+\s+){0,8}exploit", r"\bexploited\s*:\s*yes",
]
DENY = [
    r"no\s+(?:known\s+)?(?:evidence|indications?|reports?|signs?)\s+(?:of|that)\s+(?:\w+\s+){0,5}exploit",
    r"not\s+(?:been\s+)?(?:aware|seen|observed|known|reported|detected)\s+(?:of\s+)?(?:\w+\s+){0,6}exploit",
    r"(?:has|have)\s+not\s+been\s+(?:\w+\s+)?exploited", r"\bexploited\s*:\s*no\b",
]
NEUTRAL = re.compile(r"exploitation\s+(?:more|less)\s+likely|exploitation\s+unlikely|known\s+exploited\s+vulnerabilit", re.I)
MODAL = re.compile(r"\b(?:could|may|might|can|would|if|potentially|possible|possibly|allow(?:s|ing)?|enable(?:s)?|to)\s+(?:\w+\s+){0,2}$", re.I)
_REPORT = [re.compile(p, re.I) for p in REPORT]
_DENY = [re.compile(p, re.I) for p in DENY]


_DASHES = str.maketrans({c: "-" for c in "‐‑‒–—―−﹣－"})


def to_text(raw: str) -> str:
    """HTML (or plain text) to paragraphs separated by newlines.

    Unicode dashes become "-": generators write "CVE‑2022‑0995" with U+2011, which
    no CVE pattern would otherwise match.
    """
    text = _DROP.sub(" ", raw).translate(_DASHES)
    text = _BLOCK.sub("\n", text)
    text = html.unescape(_TAG.sub(" ", text))
    lines = (re.sub(r"[ \t\r\f\v ]+", " ", line).strip() for line in text.split("\n"))
    return "\n".join(line for line in lines if line)


def _cve_pattern(cve: str) -> re.Pattern:
    return re.compile(r"(?<![\w-])" + re.escape(cve) + r"(?!\d)", re.I)


def windows(text: str, cve: str) -> list[str]:
    paragraphs = text.split("\n")
    pattern = _cve_pattern(cve)
    out = []
    for index, paragraph in enumerate(paragraphs):
        if pattern.search(paragraph):
            window = paragraph
            # A short list item naming the CVE inherits the sentence introducing the list.
            if len(paragraph) < 200 and index:
                window = paragraphs[index - 1][-400:] + " " + paragraph
            out.append(window)
    return out


def _hits(window: str, patterns: list[re.Pattern], check_modal: bool) -> list[str]:
    found = []
    for pattern in patterns:
        for match in pattern.finditer(window):
            if check_modal and MODAL.search(window[max(0, match.start() - 40):match.start()]):
                continue
            found.append(match.group(0))
    return found


def extract(text: str, cve: str) -> list[dict]:
    """Assertions about ``cve`` in ``text`` (already converted with to_text)."""
    results = []
    for window in windows(text, cve):
        cleaned = NEUTRAL.sub(" ", window)
        denies = _hits(cleaned, _DENY, check_modal=False)
        # Remove denial spans so "has not been exploited" is not also a report.
        for phrase in denies:
            cleaned = cleaned.replace(phrase, " ")
        reports = _hits(cleaned, _REPORT, check_modal=True)
        for polarity, phrases in (("report", reports), ("deny", denies)):
            if phrases:
                results.append({"polarity": polarity, "phrases": sorted(set(p.lower() for p in phrases)),
                                "quote": window[:600]})
    return results


def status(assertions: list[dict]) -> str:
    kinds = {a["polarity"] for a in assertions}
    if kinds == {"report", "deny"}:
        return "mixed"
    return next(iter(kinds)) if kinds else "none"

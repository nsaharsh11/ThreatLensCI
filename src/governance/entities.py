"""Security-identifier extraction shared by retrieval, verification and escalation.

One definition of "what counts as a CVE / technique / hash / IP / domain" is
used everywhere, so the retriever's exact-match gate, the post-generation
entity check and the missing-evidence list can never disagree about an
identifier.
"""
from __future__ import annotations

import ipaddress
import re

CVE_RE = re.compile(r"\bCVE-\d{4}-\d{4,7}\b", re.IGNORECASE)
TTP_RE = re.compile(r"\bT\d{4}(?:\.\d{3})?\b", re.IGNORECASE)
MD5_RE = re.compile(r"\b[a-fA-F0-9]{32}\b")
SHA1_RE = re.compile(r"\b[a-fA-F0-9]{40}\b")
SHA256_RE = re.compile(r"\b[a-fA-F0-9]{64}\b")
IPV4_RE = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])")
URL_RE = re.compile(r"\bhttps?://[^\s<>\"'\])]+", re.IGNORECASE)
DOMAIN_RE = re.compile(
    r"(?<![\w@.-])(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,24}(?![\w-])",
    re.IGNORECASE,
)

# Tokens shaped like domains that are almost always file names or product
# names in CTI prose. Treating them as network indicators would make the
# verifier reject ordinary sentences such as "smss.exe is abused".
_NON_DOMAIN_SUFFIXES = {
    "exe", "dll", "sys", "jar", "js", "py", "ps1", "psm1", "bat", "cmd", "vbs",
    "txt", "json", "xml", "html", "htm", "php", "asp", "aspx", "jsp", "sh", "so",
    "bin", "zip", "rar", "7z", "gz", "tar", "doc", "docx", "xls", "xlsx", "ppt",
    "pptx", "pdf", "log", "ini", "cfg", "conf", "yaml", "yml", "md", "csv", "msi",
    "lnk", "iso", "img", "dat", "tmp", "class", "war", "ear", "go", "rs", "rb",
    "pl", "cs", "cpp", "java", "kt", "swift", "sql", "db", "key", "pem", "crt",
}

# Identifier families that the retriever treats as strong lexical evidence.
EXACT_LOOKUP_KINDS = ("cve", "ttp", "md5", "sha1", "sha256")


_UNICODE_DASHES = dict.fromkeys(map(ord, "‐‑‒–—―−﹘﹣－"), "-")
_UNICODE_DOTS = dict.fromkeys(map(ord, "․．。"), ".")


def defang(text: str) -> str:
    """Undo common IOC defanging so ``evil[.]com`` and ``evil.com`` compare equal.

    Also folds Unicode dashes and dots to ASCII: models often write
    ``CVE‑2021‑44228`` with non-breaking hyphens (U+2011), which would
    otherwise slip past every identifier pattern unchecked.
    """
    value = (text or "").translate(_UNICODE_DASHES).translate(_UNICODE_DOTS)
    for old, new in (("[.]", "."), ("(.)", "."), ("{.}", "."), ("[dot]", "."), ("(dot)", "."),
                     ("[:]", ":"), ("[://]", "://")):
        value = value.replace(old, new).replace(old.upper(), new)
    value = re.sub(r"\bhxxp(s?)", r"http\1", value, flags=re.IGNORECASE)
    value = re.sub(r"\bfxp\b", "ftp", value, flags=re.IGNORECASE)
    return value


def normalize(text: str) -> str:
    """Comparison form used for 'does this evidence mention that entity'."""
    return defang(text).casefold()


def _valid_ipv4(value: str) -> bool:
    try:
        ipaddress.IPv4Address(value)
        return True
    except ValueError:
        return False


def extract(text: str) -> dict[str, set[str]]:
    """Return identifiers by kind. Values are normalised (CVE/TTP upper, others lower)."""
    value = defang(text or "")
    found: dict[str, set[str]] = {
        "cve": {m.upper() for m in CVE_RE.findall(value)},
        "ttp": {m.upper() for m in TTP_RE.findall(value)},
        "sha256": {m.lower() for m in SHA256_RE.findall(value)},
        "sha1": {m.lower() for m in SHA1_RE.findall(value)},
        "md5": {m.lower() for m in MD5_RE.findall(value)},
        "ipv4": {m for m in IPV4_RE.findall(value) if _valid_ipv4(m)},
        "url": {m.rstrip(".,;:").lower() for m in URL_RE.findall(value)},
    }
    # Domains are taken from text with URLs removed so a URL is not counted twice.
    without_urls = URL_RE.sub(" ", value)
    domains = set()
    for match in DOMAIN_RE.findall(without_urls):
        candidate = match.lower().rstrip(".")
        if candidate.rsplit(".", 1)[-1] in _NON_DOMAIN_SUFFIXES:
            continue
        if _valid_ipv4(candidate):
            continue
        domains.add(candidate)
    found["domain"] = domains
    return found


def flatten(found: dict[str, set[str]]) -> set[str]:
    return set().union(*found.values()) if found else set()


def exact_lookup_identifiers(text: str) -> set[str]:
    """CVE / technique / hash identifiers whose exact match is reliable retrieval evidence."""
    found = extract(text)
    return {value.upper() for kind in EXACT_LOOKUP_KINDS for value in found[kind]}


def mentioned_in(entity: str, normalized_text: str) -> bool:
    """True when ``entity`` occurs in already-normalised text as a whole token."""
    needle = normalize(entity)
    if not needle:
        return False
    pattern = r"(?<![\w.-])" + re.escape(needle) + r"(?![\w-])"
    return re.search(pattern, normalized_text) is not None

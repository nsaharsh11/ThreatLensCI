"""Reversible pseudonymisation of internal identifiers before a remote model sees them.

What is masked: private/loopback/link-local/CGNAT IPv4 addresses, e-mail
addresses, hostnames under internal suffixes (``.local``, ``.lan``,
``.internal``, ``.corp``, ``.intranet``, ``.home.arpa`` plus any listed in
``RAGSEC_INTERNAL_DOMAINS``), ``DOMAIN\\user`` account names, and exact terms
listed in ``RAGSEC_MASK_TERMS``.

What is NOT masked: public IPs, public domains, hashes, CVE and ATT&CK IDs.
Those are the indicators the analyst is asking about; hiding them would make
the answer useless while protecting nothing internal.

Retrieval always runs locally on the original query; only the prompt sent to
the generator is masked, and the answer is unmasked afterwards. The audit log
records how many values of each category were masked, never the values.
"""
from __future__ import annotations

import ipaddress
import os
import re
from urllib.parse import urlparse

_DEFAULT_INTERNAL_SUFFIXES = ("local", "lan", "internal", "corp", "intranet", "home.arpa", "localdomain")

_IPV4_RE = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?:/\d{1,2})?(?![\d.])")
_EMAIL_RE = re.compile(r"(?<![\w.+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,24}(?![\w-])")
_ACCOUNT_RE = re.compile(r"(?<![\w\\])[A-Za-z][A-Za-z0-9-]{1,14}\\[A-Za-z0-9._$-]{1,64}(?![\w])")
_PLACEHOLDER_RE = re.compile(r"⟦(IP|EMAIL|HOST|ACCOUNT|TERM)_(\d+)⟧")
_CGNAT = ipaddress.ip_network("100.64.0.0/10")


def _internal_suffixes() -> tuple[str, ...]:
    extra = [s.strip().lower().lstrip(".") for s in os.getenv("RAGSEC_INTERNAL_DOMAINS", "").split(",")]
    return tuple(dict.fromkeys(list(_DEFAULT_INTERNAL_SUFFIXES) + [s for s in extra if s]))


def _mask_terms() -> list[str]:
    terms = [t.strip() for t in os.getenv("RAGSEC_MASK_TERMS", "").split(",")]
    return sorted({t for t in terms if len(t) >= 3}, key=len, reverse=True)


def _host_re(suffixes: tuple[str, ...]) -> re.Pattern:
    alternatives = "|".join(re.escape(s) for s in sorted(suffixes, key=len, reverse=True))
    return re.compile(
        r"(?<![\w@.-])(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+(?:" + alternatives + r")(?![\w-])",
        re.IGNORECASE,
    )


def _is_internal_ip(value: str) -> bool:
    address = value.split("/", 1)[0]
    try:
        ip = ipaddress.IPv4Address(address)
    except ValueError:
        return False
    return ip.is_private or ip.is_loopback or ip.is_link_local or ip in _CGNAT


def generation_is_remote(llm_mode: str, base_url: str) -> bool:
    """A hosted OpenAI-compatible endpoint is remote unless it resolves to loopback by name."""
    if llm_mode != "openai_compatible_api":
        return False
    host = (urlparse(base_url or "").hostname or "").lower()
    if host in {"localhost", "127.0.0.1", "::1"} or host.endswith(".localhost"):
        return False
    try:
        return not ipaddress.ip_address(host).is_loopback
    except ValueError:
        return True


class Masker:
    """Consistent placeholder map for one request: same value -> same placeholder."""

    def __init__(self):
        self._forward: dict[str, str] = {}
        self._reverse: dict[str, str] = {}
        self._counters: dict[str, int] = {}
        self._suffixes = _internal_suffixes()
        self._host_pattern = _host_re(self._suffixes)
        self._terms = _mask_terms()

    def _placeholder(self, kind: str, value: str) -> str:
        key = value.lower() if kind in {"EMAIL", "HOST"} else value
        if key in self._forward:
            return self._forward[key]
        self._counters[kind] = self._counters.get(kind, 0) + 1
        token = f"⟦{kind}_{self._counters[kind]}⟧"
        self._forward[key] = token
        self._reverse[token] = value
        return token

    def mask(self, text: str) -> str:
        value = text or ""
        for term in self._terms:
            value = re.sub(re.escape(term), lambda m: self._placeholder("TERM", m.group(0)), value,
                           flags=re.IGNORECASE)
        value = _EMAIL_RE.sub(lambda m: self._placeholder("EMAIL", m.group(0)), value)
        value = _ACCOUNT_RE.sub(lambda m: self._placeholder("ACCOUNT", m.group(0)), value)
        value = self._host_pattern.sub(lambda m: self._placeholder("HOST", m.group(0)), value)
        value = _IPV4_RE.sub(
            lambda m: self._placeholder("IP", m.group(0)) if _is_internal_ip(m.group(0)) else m.group(0), value)
        return value

    def unmask(self, text: str) -> str:
        value = text or ""
        # Models occasionally replace the ⟦ ⟧ brackets with ASCII ones.
        value = re.sub(r"\[\[?((?:IP|EMAIL|HOST|ACCOUNT|TERM)_\d+)\]?\]",
                       lambda m: f"⟦{m.group(1)}⟧" if f"⟦{m.group(1)}⟧" in self._reverse else m.group(0), value)
        return _PLACEHOLDER_RE.sub(lambda m: self._reverse.get(m.group(0), m.group(0)), value)

    def masked_values(self) -> set[str]:
        return set(self._reverse.values())

    def counts(self) -> dict[str, int]:
        return dict(sorted(self._counters.items()))

    def leftover_placeholders(self, text: str) -> list[str]:
        return _PLACEHOLDER_RE.findall(text or "")

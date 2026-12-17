"""One measured public-source HTTP attempt, with no hidden retry/redirect.

This transport is deliberately separate from the existing retrying adapters.
Only HTTP request attempts are counted, not DNS/TCP/TLS exchanges. Failures are
charged and recorded; no absent records are inferred from a failed response.
"""
from __future__ import annotations

import time
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .contract import sha256_bytes


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch_once(url: str, *, timeout_seconds: float = 20, max_bytes: int = 25_000_000, opener=None) -> tuple[bytes | None, dict]:
    if not url.startswith("https://") or not 0 < timeout_seconds <= 60 or type(max_bytes) is not int or max_bytes <= 0:
        raise ValueError("bounded HTTPS acquisition required")
    start = time.perf_counter()
    receipt = {"url": url, "started_at": datetime.now(timezone.utc).isoformat(),
               "request_units": 1, "network_requests": 1, "usd": 0.0,
               "usd_basis": "public endpoint has no configured per-request fee; infrastructure cost excluded",
               "bytes": 0, "redirects_followed": 0, "automatic_retries": 0}
    raw = None
    try:
        request = Request(url, headers={"User-Agent": "ThreatLens-coverage-research/1.0"})
        with (opener or build_opener(NoRedirect())).open(request, timeout=timeout_seconds) as response:
            receipt["http_status"] = response.status
            receipt["content_type"] = response.headers.get("Content-Type")
            receipt["etag"] = response.headers.get("ETag")
            receipt["last_modified"] = response.headers.get("Last-Modified")
            payload = response.read(max_bytes + 1)
            receipt["bytes"] = len(payload)
            if len(payload) > max_bytes:
                receipt["status"] = "BODY_TOO_LARGE"
            elif response.status != 200:
                receipt["status"] = "UNEXPECTED_HTTP_STATUS"
            else:
                raw = payload
                receipt.update(status="HTTP_OK", response_sha256=sha256_bytes(raw))
    except HTTPError as exc:
        receipt.update(status="HTTP_ERROR", http_status=exc.code)
    except (URLError, TimeoutError, OSError) as exc:
        receipt.update(status="TRANSPORT_ERROR", error_type=type(exc).__name__)
    receipt.update(completed_at=datetime.now(timezone.utc).isoformat(), latency_ms=(time.perf_counter() - start) * 1000)
    return raw, receipt

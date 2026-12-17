# Measured live refresh receipts

HTTP attempts completed: 4; reserved slots: 4/4; validated captures: 3; model calls: 0.

| Probe | HTTP result | Adapter | Body bytes read | HTTP latency ms |
|---|---|---|---:|---:|
| 01-kev-cisa | 200 | VALIDATED | 1803428 | 805.5 |
| 02-kev-official-github | 200 | VALIDATED | 1803428 | 929.9 |
| 03-rss-hackernews | 200 | VALIDATED | 59678 | 1721.9 |
| 04-rss-securityweek | 302 | not run | 0 | 456.8 |

Every slot is journaled before dispatch. Interrupted attempts remain charged; rerunning cannot silently retry a failed or unfinished source. Captured wire-body hashes and contracts are replay-checked offline.

## Limits

- single live pass, no matched-policy superiority or risk calibration
- CISA and its GitHub mirror share source lineage
- timestamps and pins are local unsigned observations; not upstream completeness proofs
- public endpoint request-fee accounting excludes network and machine costs
- byte counts measure HTTP bodies read; headers, framing and unread error bodies are excluded
- HTTP attempts exclude DNS/TCP/TLS exchanges; no redirects or retries followed

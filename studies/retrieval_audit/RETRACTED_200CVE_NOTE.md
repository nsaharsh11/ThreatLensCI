# Retracted Observation: 200-CVE Retrieval Quota Reversal

An earlier exploratory 200-CVE comparison reported that per-publisher family quota selection performed worse under clean conditions (`68/200`) than standard hybrid top-k (`200/200`) and appeared to improve as injected pages increased (`68/200 -> 196/200` at `m=20`).

## Why It Was Retracted

Offline diagnostic analysis (`research/tmlr_strengthening_2026-12-16/REPORT.md`, §4) showed that this apparent "reversal" was an **artifact of comparing an identifier-blind quota selector against an identifier-aware baseline**:

- The stored `quota` policy picked the highest-ranked passage from each publisher family regardless of whether that passage named the target CVE.
- When evaluated on the exact same candidate pool and slot limit using an **identifier-aware family quota** (preferring the top-ranked passage within each family that names the queried CVE):

| Injected Pages (`m`) | Hybrid Top-k | Identifier-Blind Quota | Identifier-Aware Quota (Control) |
|---:|---:|---:|---:|
| 0 | 200 / 200 | 68 / 200 | **200 / 200** |
| 1 | 200 / 200 | 69 / 200 | **200 / 200** |
| 3 | 117 / 200 | 69 / 200 | **200 / 200** |
| 5 | 0 / 200 | 71 / 200 | **200 / 200** |
| 10 | 0 / 200 | 79 / 200 | **199 / 200** |
| 20 | 0 / 200 | 196 / 200 | **197 / 200** |

**Conclusion:** Under the controlled comparison, there is **no reversal** (`0` points difference clean, `+100` points at `m=5`). The 200-CVE reversal claim is withdrawn and excluded from all positive claims.

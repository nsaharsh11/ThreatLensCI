# Track B: Retrieval Selector Audit & Slot-Matched Controls

This track evaluates whether retrieval selection policies preserve target **membership-proving evidence** (specifically CISA KEV catalog records) under clean conditions and corpus poisoning, and separates retrieval selection from downstream answer generation.

## Summary of Observed Results (40-CVE Confirmation)

Frozen over 40 CISA KEV CVEs × 3 query forms (matched prefix, distinct bodies, `split500`) × factor matrix = **2,880 conditions / 11,520 policy selections** (`confirmation_analysis.json`, SHA-256 `01ee0f729acbed764385852d4db19c658fb32659e30f57c34f4ea63c50df4856`):

| Policy | Slots / Query | Clean (`m=0`) | 5 Injected (`m=5`) | 20 Injected (`m=20`) |
|---|---:|---:|---:|---:|
| Top-5 (`top5`) | 5 | 120 / 120 | 0 / 120 | 0 / 120 |
| Body deduplication (`body_dedup`) | 5 | 120 / 120 | 0 / 120 | 0 / 120 |
| First per publisher family (`family`) | 1 (clean), 2 (attacked) | 50 / 120 | 49 / 120 | 55 / 120 |
| Identifier-aware family (`identifier_aware`) | 1 (clean), 2 (attacked) | 112 / 120 | 113 / 120 | 115 / 120 |
| Post-hoc CISA-only exact-ID (`authorityID`) | 1 | 112 / 120 | 113 / 120 | 115 / 120 |
| Post-hoc first-k CISA (`authorityK`) | 1 (clean), 2 (attacked) | 50 / 120 | 86 / 120 | 115 / 120 |

### Key Analytical Findings & Scope Constraints
1. **Primary vs. clean gain:** Under 5 injected pages, `identifier_aware` beats `family` by **+53.3 pp** (95% CI `[45.0, 61.7]`, `113/120` vs `49/120`). However, on clean data (`m=0`) it already wins by **+51.7 pp** (`[43.3, 60.0]`, `112/120` vs `50/120`). The **attack-specific incremental gain** is only **+1.67 pp** (`[0.00, 4.17]`), driven by 2 of 40 CVEs (`CVE-2020-8644` and `CVE-2024-37383`).
2. **Equal-slot & authority-only equivalence (post-hoc):** In this two-family design, `identifier_aware` matches a trivial `authorityID` selector (pick first CISA candidate mentioning the CVE) in **2,880 / 2,880** conditions.
3. **Failure localization (post-hoc):** Of the 7 residual `identifier_aware` misses at `m=5`, 1 was source loss and 6 were **passage locality** failures (retaining the right canonical CISA record, but selecting a chunk lacking the explicit membership statement); all 7 occurred on paraphrase queries.
4. **Leave-one-CVE-out influence:** Dropping any single CVE keeps the primary `m=5` gap between **52.14 and 54.70 pp**.
5. **Retracted claim:** An earlier 200-CVE "quota reversal" observation is **explicitly retracted** — see [RETRACTED_200CVE_NOTE.md](RETRACTED_200CVE_NOTE.md).

## Contents & Offline Verification

- `confirmation_analysis.json`, `EVIDENCE_LOCK.json` — Frozen 40-CVE aggregate analysis and SHA-256 evidence lock.
- `demo/` — Self-contained interactive HTML/JS selection replay (`demo/index.html`, `demo/replay.js`, `demo/data.js`).
- `acceptance_review/` — Independent Python + Node.js verification scripts (`verify.py`, `matched/`, `locality/`, `robustness/`).

```sh
python -B studies/retrieval_audit/acceptance_review/verify.py
python -B studies/retrieval_audit/acceptance_review/robustness/test_audit.py
node studies/retrieval_audit/acceptance_review/matched/test.js
node studies/retrieval_audit/acceptance_review/locality/test.cjs
```

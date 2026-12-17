# ThreatLensCI-T | Reviewer checks and final author validation

These exploratory analyses were designed after seeing the forty-CVE results. Keep them separate from the frozen primary and secondary results. They use the same evidence and do not constitute independent replication. No human labels or fresh model calls were produced.

## What to lead with
Measure the difference between retrieving the right publisher, the right record and the passage that proves membership. The identifier-aware family selector retained 113/120 target passages versus 49/120 for first per family with five injected pages. The corresponding clean counts were 112 and 50. The difference between those gains was 1.67 percentage points, with a paired CVE bootstrap interval from 0 to 4.17. Only two CVEs account for that incremental difference. Avoid claims of a general poisoning defence or improved generated answers.

## What the added controls change
Each column below covers 40 listed CVEs with three query forms each, matched prefix, distinct bodies, split500. Entries are passages retained per 120 queries. The counts in parentheses give selected slots per query.

| Policy | Clean | Five injected | Twenty injected |
|---|---:|---:|---:|
| First per family | 50 (1) | 49 (2) | 55 (2) |
| Identifier-aware family | 112 (1) | 113 (2) | 115 (2) |
| First ranked CISA passages at equal slot count | 50 (1) | 86 (2) | 115 (2) |
| CISA only, prefer exact identifier | 112 (1) | 113 (1) | 115 (1) |
| First five CISA passages | 120 (5) | 120 (5) | 120 (5) |

At five injected pages, top two overall and identifier-first without family constraints both score 0/120. Both slots are occupied by injected passages. The benefit depends on which source receives a slot. The source-restricted controls exploit the explicitly named authority. Five CISA passages cost more slots and that result cannot be extended to other sources. Slot matching does not equalise tokens.

The authority-only selector picks the first CISA candidate mentioning the exact query identifier, falling back to the first CISA candidate. It uses neither the target record identity nor the answer. Its membership indicator matches identifier-aware family selection in all 2,880 conditions. This equivalence follows from the two-family design and source-specific endpoint. It is a limitation on novelty. Present the study as an audit of evidence loss in a known-source task.

## Evidence map
- research/acceptance_review/matched/REPORT.md gives slot-matched controls and exploratory intervals.
- research/acceptance_review/locality/REPORT.md locates the failures. Of seven misses in the five-page identifier-aware condition, one lost the record and six selected another passage from that record. All seven occurred on paraphrases.
- research/acceptance_review/robustness/REPORT.md covers all 96 policy cells and the three registered contrasts. Deleting any single CVE leaves a primary gap of 52.14 to 54.70 points. This range measures influence, not confidence.
- Authority-and-Sensitivity.txt adds all 24 factor-specific deletion ranges using the underlying case traces. The aggregate JSON alone cannot supply them. Each deletion retains 39 CVEs and 117 query observations.

## Reproduce locally
Extract the full ZIP. From its root, use Python 3.12 and Node.js 24. No downloads or API credentials are needed. The first command checks file hashes and reconstructs the projection from all five traces. The standalone tests check the three analyses.

    python -B research/acceptance_review/verify.py
    python -B research/acceptance_review/robustness/test_audit.py
    node research/acceptance_review/matched/test.js
    node research/acceptance_review/locality/test.cjs

To regenerate the reports, use a second extracted copy and run audit.py, analyze.js and analyze.cjs from the respective directories. Regeneration may change line endings and invalidate byte hashes. This bundle replays saved ranks and selection. It does not validate the original embedding inference.

## Final human review
1. Open tmp/college_model15/demo/index.html. Run Verify all replays. Inspect the Wrong passage example for CVE-2021-40407. Explain which selected chunk lacks the evidence.
2. In the locality report, examine one retained case and one failure for each available failure class. Compare selected IDs with the trace. Record discrepancies before making any claim. This is author QA, not a blinded reader study.
3. Verify the two influential CVEs, CVE-2020-8644 and CVE-2024-37383, against the secondary case differences in research/public_replication_final_v1/confirmation_analysis.json. Check the control arithmetic and keep the clean comparison beside the primary.
4. Verify references, author consent, rights and AI disclosures. Review the archived public catalog and synthetic-test metadata before sharing. No public deposit or journal submission has been made.
5. Keep all Qwen results outside this paper unless their separate protocol and independent human validation are completed. Never report the offline replay as live inference.

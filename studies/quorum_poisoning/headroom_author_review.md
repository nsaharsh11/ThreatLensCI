# Author review of the week-1 headroom counts

Reviewer: the author (Claude session, 10 Nov 2026). **Not an independent review.** A second reader must re-label `review.csv` before any number here is cited.

Every corroborator "report" row in `review.csv` was read in full. A row counts only if the quote says *this* CVE was exploited in the wild (attempted exploitation included). "Issuer silent" was rechecked by hand where a quote itself names an earlier issuer statement. The automated issuer check is weak: only 21 of 87 issuer links had a readable pre-listing capture, and none yielded a report. Its error inflates headroom.

| Case | CVE | Automated strict / lenient | Hand verdict | Issuer actually silent before as-of? | Counts toward f=1 headroom |
|---|---|---|---|---|---|
| S1-05 | CVE-2023-20118 | thehackernews | true (Sekoia observed exploitation) | yes as far as found | no (1 family) |
| S1-10 | CVE-2015-5477 | securityweek | true | yes as far as found | no (1) |
| S1-12 | CVE-2017-7921 | securityaffairs / + checkpoint (edited after) | true, attempted exploitation | yes as far as found | no (1 strict, 2 lenient) |
| S1-13 | CVE-2020-2883 | securityaffairs, checkpoint | true | **no**: the quote cites Oracle's own 2020 security alert | no |
| S1-16 | CVE-2024-27199 | arcticwolf, securityaffairs | arcticwolf **false** (about CVE-2023-42793, and anticipatory); securityaffairs true | yes as far as found | no (1) |
| S1-21 | CVE-2024-57728 | securelist, securityweek, thehackernews | true, but all three restate one source | **no**: securityweek quotes a June 2025 CISA/FBI advisory (CISA is an issuer) | no |
| S1-24 | CVE-2023-27351 | securityaffairs | true | unclear | no (1) |
| S1-29 | CVE-2024-7399 | securityaffairs | true (relays Arctic Wolf) | yes as far as found | no (1) |
| S2-04 | CVE-2026-50522 | securityaffairs / + thehackernews | true | MSRC flag absent in recovered CVRF | no (1 strict, 2 lenient) |
| S2-06 | CVE-2025-49704 | — / securityweek, thehackernews | securityweek plausible (truncated id); thehackernews **false** (about CVE-2025-53770) | MSRC flag absent | no |
| S2-08 | CVE-2024-21413 | arcticwolf, securityweek | both **false**: exploitation applies to other CVEs in the same list; 21413 "could be exploited" | n/a | no |
| S2-09 | CVE-2013-3893 | securelist, securityweek, thehackernews | true | **no**: the 2013 quotes relay Microsoft's own advisory of targeted attacks | no |
| S2-10 | CVE-2025-49706 | securityaffairs / + arcticwolf, securityweek | securityaffairs and arcticwolf **false** (about variant CVE-2025-53770); securityweek true but edited after | MSRC flag absent | no (0 strict, 1 lenient) |
| S2-11 | CVE-2010-0806 | unit42 | restates the CVE description ("as exploited in the wild") | **no**: Microsoft advised of attacks in 2010 | no |
| S2-12 | CVE-2024-49035 | securityweek, thehackernews | true | **no**: the quote says Microsoft tagged it "Exploitation Detected" | no |

## Result

- f=1 headroom (issuer silent, ≥3 independent non-issuer families): **automated 2 of 45; after review 0 of 45.**
- f=0 (issuer silent, ≥1 family; no attacker tolerance): about 7 of 45 after review (S1-05, 10, 12, 16, 24, 29; S2-04).
- Wherever three families appeared (S1-21, S2-09), they syndicated one original statement, and that statement came from an issuer.
- S3 (15 DENIED candidates): no eligible report found; no label conflict.
- Precision of the automated extractor on corroborator rows: 7 of the 15 cases' counted family sets contained at least one false row; S2-08 was entirely false.

## Limits that matter for the decision

- The collection is a lower bound: nine searchable families, Check Point blocked on 41 of 57 searches, and 6 Wayback requests still failing. BleepingComputer, Rapid7, Tenable, Mandiant and the CERTs were only reachable through CVE-record links.
- Missed issuer statements push the other way: they create apparent headroom that is not real (four of the cases above).
- n = 45 positives. Zero of 45 gives a one-sided 95% upper bound of about 6.4% on the true f=1 headroom rate, under the plan's 15% line. The bound holds only for this collection and this cohort.

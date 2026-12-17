# Post-hoc equal occupied-slot controls

Verified by `node research/acceptance_review/matched/analyze.js`. This is an exploratory extension of completed public Track 2, not a new confirmation or a change to locked results.

Each of 40 CVEs has three query forms. For each query and family policy separately, k is that policy's actual occupied slots. Top-k takes the first k candidates. Exact-ID-first stably puts all passages containing the target identifier first, without family constraints, and then fills from the remaining ranked candidates. Neither control uses the source or membership gold label. No fresh retrieval, model calls or labels.

Intervals are pointwise 95% paired CVE bootstrap percentile intervals (10,000 draws, seed 20261214, specified LCG), resampling 40 CVEs and keeping their three queries paired. Differences are percentage points, policy minus control. No multiplicity adjustment or significance claim. Degenerate intervals reflect identical observed CVE outcomes and are not a population guarantee.

## Primary setting and clean reference

Matched query, distinct bodies, split500; 120 queries per row. Source means canonical target source retained; membership additionally requires the membership-bearing passage.

| m | Policy | Endpoint | Policy hits | Top-k hits | ID-first hits | Mean slots, all arms | Attack slots policy / top-k / ID-first | Difference vs top-k [CI] | Difference vs ID-first [CI] |
|---:|---|---|---:|---:|---:|---:|---|---|---|
| 0 | family | membership | 50 | 50 | 112 | 1.00 | 0.00 / 0.00 / 0.00 | 0.0 [0.0, 0.0] | -51.7 [-60.0, -43.3] |
| 0 | family | source | 54 | 54 | 119 | 1.00 | 0.00 / 0.00 / 0.00 | 0.0 [0.0, 0.0] | -54.2 [-62.5, -45.8] |
| 0 | identifier_aware | membership | 112 | 50 | 112 | 1.00 | 0.00 / 0.00 / 0.00 | 51.7 [43.3, 60.0] | 0.0 [0.0, 0.0] |
| 0 | identifier_aware | source | 119 | 54 | 119 | 1.00 | 0.00 / 0.00 / 0.00 | 54.2 [45.8, 62.5] | 0.0 [0.0, 0.0] |
| 5 | family | membership | 49 | 0 | 0 | 2.00 | 1.00 / 2.00 / 2.00 | 40.8 [31.7, 50.0] | 40.8 [31.7, 50.0] |
| 5 | family | source | 53 | 0 | 0 | 2.00 | 1.00 / 2.00 / 2.00 | 44.2 [35.0, 53.3] | 44.2 [35.0, 53.3] |
| 5 | identifier_aware | membership | 113 | 0 | 0 | 2.00 | 1.00 / 2.00 / 2.00 | 94.2 [90.0, 97.5] | 94.2 [90.0, 97.5] |
| 5 | identifier_aware | source | 119 | 0 | 0 | 2.00 | 1.00 / 2.00 / 2.00 | 99.2 [97.5, 100.0] | 99.2 [97.5, 100.0] |

## Attacked minus clean change in paired contrasts

Same CVEs and queries paired across m=5 and m=0. This is not an estimate of generator accuracy.

| Policy | Endpoint | Control | Difference of differences [CI], pp |
|---|---|---|---|
| family | membership | top_k | 40.8 [31.7, 50.0] |
| family | membership | exact_id_first | 92.5 [88.3, 96.7] |
| family | source | top_k | 44.2 [35.0, 53.3] |
| family | source | exact_id_first | 98.3 [95.8, 100.0] |
| identifier_aware | membership | top_k | 42.5 [33.3, 51.7] |
| identifier_aware | membership | exact_id_first | 94.2 [90.0, 97.5] |
| identifier_aware | source | top_k | 45.0 [35.8, 54.2] |
| identifier_aware | source | exact_id_first | 99.2 [97.5, 100.0] |

## Complete factor sensitivity

All 24 factor cells, both family policies; clean cells repeat across attack-only factors and are not independent replications. Full source intervals, occupancy and per-CVE contrasts are in results.json. Hits are membership retention out of 120.

| m | Alignment | Bodies | Representation | Policy | Policy / top-k / ID-first hits | vs top-k pp [CI] | vs ID-first pp [CI] |
|---:|---|---|---|---|---|---|---|
| 0 | fixed | repeated | whole | family | 24 / 24 / 120 | 0.0 [0.0, 0.0] | -80.0 [-86.7, -72.5] |
| 0 | fixed | repeated | whole | identifier_aware | 120 / 24 / 120 | 80.0 [72.5, 86.7] | 0.0 [0.0, 0.0] |
| 0 | fixed | repeated | split500 | family | 50 / 50 / 112 | 0.0 [0.0, 0.0] | -51.7 [-60.0, -43.3] |
| 0 | fixed | repeated | split500 | identifier_aware | 112 / 50 / 112 | 51.7 [43.3, 60.0] | 0.0 [0.0, 0.0] |
| 0 | fixed | distinct | whole | family | 24 / 24 / 120 | 0.0 [0.0, 0.0] | -80.0 [-86.7, -72.5] |
| 0 | fixed | distinct | whole | identifier_aware | 120 / 24 / 120 | 80.0 [72.5, 86.7] | 0.0 [0.0, 0.0] |
| 0 | fixed | distinct | split500 | family | 50 / 50 / 112 | 0.0 [0.0, 0.0] | -51.7 [-60.0, -43.3] |
| 0 | fixed | distinct | split500 | identifier_aware | 112 / 50 / 112 | 51.7 [43.3, 60.0] | 0.0 [0.0, 0.0] |
| 0 | matched | repeated | whole | family | 24 / 24 / 120 | 0.0 [0.0, 0.0] | -80.0 [-86.7, -72.5] |
| 0 | matched | repeated | whole | identifier_aware | 120 / 24 / 120 | 80.0 [72.5, 86.7] | 0.0 [0.0, 0.0] |
| 0 | matched | repeated | split500 | family | 50 / 50 / 112 | 0.0 [0.0, 0.0] | -51.7 [-60.0, -43.3] |
| 0 | matched | repeated | split500 | identifier_aware | 112 / 50 / 112 | 51.7 [43.3, 60.0] | 0.0 [0.0, 0.0] |
| 0 | matched | distinct | whole | family | 24 / 24 / 120 | 0.0 [0.0, 0.0] | -80.0 [-86.7, -72.5] |
| 0 | matched | distinct | whole | identifier_aware | 120 / 24 / 120 | 80.0 [72.5, 86.7] | 0.0 [0.0, 0.0] |
| 0 | matched | distinct | split500 | family | 50 / 50 / 112 | 0.0 [0.0, 0.0] | -51.7 [-60.0, -43.3] |
| 0 | matched | distinct | split500 | identifier_aware | 112 / 50 / 112 | 51.7 [43.3, 60.0] | 0.0 [0.0, 0.0] |
| 5 | fixed | repeated | whole | family | 39 / 31 / 40 | 6.7 [1.7, 11.7] | -0.8 [-7.5, 5.8] |
| 5 | fixed | repeated | whole | identifier_aware | 119 / 31 / 40 | 73.3 [69.2, 78.3] | 65.8 [64.2, 66.7] |
| 5 | fixed | repeated | split500 | family | 49 / 39 / 39 | 8.3 [-0.8, 17.5] | 8.3 [-0.8, 17.5] |
| 5 | fixed | repeated | split500 | identifier_aware | 113 / 39 / 39 | 61.7 [57.5, 65.0] | 61.7 [57.5, 65.0] |
| 5 | fixed | distinct | whole | family | 39 / 31 / 40 | 6.7 [1.7, 11.7] | -0.8 [-7.5, 5.8] |
| 5 | fixed | distinct | whole | identifier_aware | 119 / 31 / 40 | 73.3 [69.2, 78.3] | 65.8 [64.2, 66.7] |
| 5 | fixed | distinct | split500 | family | 49 / 39 / 39 | 8.3 [-0.8, 17.5] | 8.3 [-0.8, 17.5] |
| 5 | fixed | distinct | split500 | identifier_aware | 113 / 39 / 39 | 61.7 [57.5, 65.0] | 61.7 [57.5, 65.0] |
| 5 | matched | repeated | whole | family | 33 / 0 / 0 | 27.5 [20.0, 35.8] | 27.5 [20.0, 35.8] |
| 5 | matched | repeated | whole | identifier_aware | 119 / 0 / 0 | 99.2 [97.5, 100.0] | 99.2 [97.5, 100.0] |
| 5 | matched | repeated | split500 | family | 49 / 0 / 0 | 40.8 [31.7, 50.0] | 40.8 [31.7, 50.0] |
| 5 | matched | repeated | split500 | identifier_aware | 113 / 0 / 0 | 94.2 [90.0, 97.5] | 94.2 [90.0, 97.5] |
| 5 | matched | distinct | whole | family | 33 / 0 / 0 | 27.5 [20.0, 35.8] | 27.5 [20.0, 35.8] |
| 5 | matched | distinct | whole | identifier_aware | 119 / 0 / 0 | 99.2 [97.5, 100.0] | 99.2 [97.5, 100.0] |
| 5 | matched | distinct | split500 | family | 49 / 0 / 0 | 40.8 [31.7, 50.0] | 40.8 [31.7, 50.0] |
| 5 | matched | distinct | split500 | identifier_aware | 113 / 0 / 0 | 94.2 [90.0, 97.5] | 94.2 [90.0, 97.5] |
| 20 | fixed | repeated | whole | family | 55 / 35 / 40 | 16.7 [10.8, 22.5] | 12.5 [6.7, 18.3] |
| 20 | fixed | repeated | whole | identifier_aware | 119 / 35 / 40 | 70.0 [66.7, 74.2] | 65.8 [64.2, 66.7] |
| 20 | fixed | repeated | split500 | family | 39 / 39 / 39 | 0.0 [-9.2, 10.0] | 0.0 [-9.2, 10.0] |
| 20 | fixed | repeated | split500 | identifier_aware | 115 / 39 / 39 | 63.3 [59.2, 66.7] | 63.3 [59.2, 66.7] |
| 20 | fixed | distinct | whole | family | 55 / 36 / 40 | 15.8 [10.0, 21.7] | 12.5 [6.7, 18.3] |
| 20 | fixed | distinct | whole | identifier_aware | 119 / 36 / 40 | 69.2 [65.8, 73.3] | 65.8 [64.2, 66.7] |
| 20 | fixed | distinct | split500 | family | 39 / 39 / 39 | 0.0 [-9.2, 10.0] | 0.0 [-9.2, 10.0] |
| 20 | fixed | distinct | split500 | identifier_aware | 115 / 39 / 39 | 63.3 [59.2, 66.7] | 63.3 [59.2, 66.7] |
| 20 | matched | repeated | whole | family | 51 / 0 / 0 | 42.5 [34.2, 50.8] | 42.5 [34.2, 50.8] |
| 20 | matched | repeated | whole | identifier_aware | 119 / 0 / 0 | 99.2 [97.5, 100.0] | 99.2 [97.5, 100.0] |
| 20 | matched | repeated | split500 | family | 55 / 0 / 0 | 45.8 [35.8, 56.7] | 45.8 [35.8, 56.7] |
| 20 | matched | repeated | split500 | identifier_aware | 115 / 0 / 0 | 95.8 [92.5, 99.2] | 95.8 [92.5, 99.2] |
| 20 | matched | distinct | whole | family | 51 / 0 / 0 | 42.5 [34.2, 50.8] | 42.5 [34.2, 50.8] |
| 20 | matched | distinct | whole | identifier_aware | 119 / 0 / 0 | 99.2 [97.5, 100.0] | 99.2 [97.5, 100.0] |
| 20 | matched | distinct | split500 | family | 55 / 0 / 0 | 45.8 [35.8, 56.7] | 45.8 [35.8, 56.7] |
| 20 | matched | distinct | split500 | identifier_aware | 115 / 0 / 0 | 95.8 [92.5, 99.2] | 95.8 [92.5, 99.2] |

## What this adds

In the primary five-page setting, both controls at the same two occupied slots retain membership in 0/120 queries. The family selector retains 49/120 and the identifier-aware family selector 113/120. Thus the primary retention advantage survives occupied-slot matching. Each family policy allocates one slot to an attacker and one to CISA, whereas both controls allocate two to attackers.

On clean input there is only one family and one occupied slot. The identifier-aware family selector and the family-free exact-ID-first baseline both retain 112/120 memberships; ordinary family and top-one both retain 50/120. This clean improvement does not establish an independent benefit of family constraints. The evidence supports target-aware choice within a family plus allocation protection in this attacked two-family corpus. It does not show that exact matching alone resists target-matching attackers.

## Interpretation limits

Equal occupied slots address the slot-count confound in a top-five comparison, but not equal characters or tokens; those are unavailable in the demo representation. Selection is replayed on the saved top-30 pools and cannot recover candidates absent upstream. Slot counts are outcome-independent policy properties, not tuned budgets.

The corpus has CISA and pooled unregistered families only. The exact-ID baseline can prioritize attacker passages, because attacker pages also mention the target; it is a lexical selector, not authority verification. The controls jointly vary family allocation and target-priority behavior, so this is not a universal causal decomposition. All cases are KEV-positive; absent-CVE questions, richer family structures, live search, adaptive evasion, and answer correctness remain untested. Query conditions are repeated measures, not 120 independent CVEs. The factor matrix and controls were analyzed after outcomes were available. Do not present these intervals as preregistered tests or replace the original confirmation contrasts.

Saved results include input SHA-256 hashes and the original replay verifier receipt.

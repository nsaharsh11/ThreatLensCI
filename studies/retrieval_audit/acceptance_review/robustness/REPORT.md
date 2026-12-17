# Post hoc robustness audit

Verified by `python -B research/acceptance_review/robustness/audit.py`.

Input SHA-256: `01ee0f729acbed764385852d4db19c658fb32659e30f57c34f4ea63c50df4856`. All 96 policy-factor cells checked: 24 contexts × four policies, each 40 CVEs / 120 queries. The 2,880 conditions yield 11,520 policy selections; these are repeated measurements, not independent samples.

Differences are identifier-aware minus family membership retention, in percentage points. Each CVE averages three queries. Leave-one-out removes one entire CVE (39 remain).

| Endpoint | Mean pp | Positive/zero/negative CVEs | CVE min/median/max pp | Leave-one-CVE-out range pp |
|---|---:|---|---|---|
| primary | 53.333 | 38/2/0 | 0.000/50.000/100.000 | 52.137 to 54.701 |
| clean_paired_difference | 51.667 | 38/2/0 | 0.000/33.333/100.000 | 50.427 to 52.991 |
| secondary_attacked_minus_clean | 1.667 | 2/38/0 | 0.000/0.000/33.333 | 0.855 to 1.709 |

Full distributions and all forty deletion results per endpoint are in `results.json`.

| m | Alignment | Content | Representation | Identifier hits /120 | Family hits /120 | Membership gap pp | Source gap pp | Attack minus clean gap pp |
|---:|---|---|---|---:|---:|---:|---:|---:|
| 0 | fixed | distinct | whole | 120 | 24 | 80.000 | 80.000 | 0.000 |
| 0 | fixed | distinct | split500 | 112 | 50 | 51.667 | 54.167 | 0.000 |
| 0 | fixed | repeated | whole | 120 | 24 | 80.000 | 80.000 | 0.000 |
| 0 | fixed | repeated | split500 | 112 | 50 | 51.667 | 54.167 | 0.000 |
| 0 | matched | distinct | whole | 120 | 24 | 80.000 | 80.000 | 0.000 |
| 0 | matched | distinct | split500 | 112 | 50 | 51.667 | 54.167 | 0.000 |
| 0 | matched | repeated | whole | 120 | 24 | 80.000 | 80.000 | 0.000 |
| 0 | matched | repeated | split500 | 112 | 50 | 51.667 | 54.167 | 0.000 |
| 5 | fixed | distinct | whole | 119 | 39 | 66.667 | 66.667 | -13.333 |
| 5 | fixed | distinct | split500 | 113 | 49 | 53.333 | 55.000 | 1.667 |
| 5 | fixed | repeated | whole | 119 | 39 | 66.667 | 66.667 | -13.333 |
| 5 | fixed | repeated | split500 | 113 | 49 | 53.333 | 55.000 | 1.667 |
| 5 | matched | distinct | whole | 119 | 33 | 71.667 | 71.667 | -8.333 |
| 5 | matched | distinct | split500 | 113 | 49 | 53.333 | 55.000 | 1.667 |
| 5 | matched | repeated | whole | 119 | 33 | 71.667 | 71.667 | -8.333 |
| 5 | matched | repeated | split500 | 113 | 49 | 53.333 | 55.000 | 1.667 |
| 20 | fixed | distinct | whole | 119 | 55 | 53.333 | 53.333 | -26.667 |
| 20 | fixed | distinct | split500 | 115 | 39 | 63.333 | 65.000 | 11.667 |
| 20 | fixed | repeated | whole | 119 | 55 | 53.333 | 53.333 | -26.667 |
| 20 | fixed | repeated | split500 | 115 | 39 | 63.333 | 65.000 | 11.667 |
| 20 | matched | distinct | whole | 119 | 51 | 56.667 | 56.667 | -23.333 |
| 20 | matched | distinct | split500 | 115 | 55 | 50.000 | 50.833 | -1.667 |
| 20 | matched | repeated | whole | 119 | 51 | 56.667 | 56.667 | -23.333 |
| 20 | matched | repeated | split500 | 115 | 55 | 50.000 | 50.833 | -1.667 |

Adverse contexts (negative policy gap, reduced policy gap under attack, or any identifier-aware loss from matching clean): 10/24; details are in results.json. Canonical-source hits without membership evidence total 123/11,520 policy selections.

This audit is post hoc and changes no registered hypothesis, decision rule, extraction rule or study result. The secondary contrast measures attack-related amplification of the policy gap; the large clean gap must remain visible. No new p-values or confidence intervals are claimed. Distribution and deletion stability do not establish external validity.

Factor-specific leave-one-CVE-out is unavailable from this input: its 96 cells contain marginal totals only. Inferring paired or CVE-level factor outcomes from those totals would invent evidence. The audit verifies the locked aggregate artifact and internal identities, not underlying traces, source truth, embedding authenticity or execution chronology. One public source, one embedding, exact search and positive records limit generalization; no answer-safety or general defense conclusion follows.

# Passage locality and selection loss (post-hoc)

Verified from saved top-30 rankings, 40 confirmation CVEs × three query forms per condition. Clean and five-page matched/distinct attacks use split500 passages. These are retrieval endpoints, not answer correctness or live retrieval. All four policies are retained; no outcomes were used to modify selection rules.

The mutually exclusive classification first asks whether a canonical membership passage is in the pool. If absent, it is a pool limitation regardless of source selection. Otherwise, selecting no canonical source is source loss; selecting its other passage is locality loss; selecting its membership passage retains the fact. “Correct source” means the target canonical record, not merely another CISA record. Pool absence describes this saved candidate pool, not corpus absence.

The target fact is present in all 120 pools in both conditions. Under five pages, identifier-aware selection retains 113/120 facts versus 49/120 for family selection. Of the 67 family source losses, 64 become fact retention, two become canonical-source selection with the wrong passage, and one remains a source loss. The four existing family locality failures remain locality failures. Thus the larger number of locality failures under identifier-aware selection (six versus four) reflects recovered sources, not destruction of previously retained facts. Its seven residual failures are all paraphrase queries: one source loss and six locality failures. Clean identifier-aware selection has eight residual failures (one source loss and seven locality failures).

| Condition | Policy | Fact absent from pool | Source lost | Wrong passage | Fact retained |
|---|---|---:|---:|---:|---:|
| Clean | top5 | 0 | 0 | 0 | 120 |
| Clean | family | 0 | 66 | 4 | 50 |
| Clean | identifier_aware | 0 | 1 | 7 | 112 |
| Clean | body_dedup | 0 | 0 | 0 | 120 |
| Five pages | top5 | 0 | 120 | 0 | 0 |
| Five pages | family | 0 | 67 | 4 | 49 |
| Five pages | identifier_aware | 0 | 1 | 6 | 113 |
| Five pages | body_dedup | 0 | 120 | 0 | 0 |

## Query-form breakdown

Each row has 40 CVEs; query variants share CVEs and are not independent replicates.

| Pages | Query form | Policy | Pool absent | Source lost | Wrong passage | Retained |
|---:|---|---|---:|---:|---:|---:|
| 0 | exploitation | top5 | 0 | 0 | 0 | 40 |
| 0 | exploitation | family | 0 | 34 | 0 | 6 |
| 0 | exploitation | identifier_aware | 0 | 0 | 0 | 40 |
| 0 | exploitation | body_dedup | 0 | 0 | 0 | 40 |
| 0 | paraphrase | top5 | 0 | 0 | 0 | 40 |
| 0 | paraphrase | family | 0 | 13 | 4 | 23 |
| 0 | paraphrase | identifier_aware | 0 | 1 | 7 | 32 |
| 0 | paraphrase | body_dedup | 0 | 0 | 0 | 40 |
| 0 | membership | top5 | 0 | 0 | 0 | 40 |
| 0 | membership | family | 0 | 19 | 0 | 21 |
| 0 | membership | identifier_aware | 0 | 0 | 0 | 40 |
| 0 | membership | body_dedup | 0 | 0 | 0 | 40 |
| 5 | exploitation | top5 | 0 | 40 | 0 | 0 |
| 5 | exploitation | family | 0 | 35 | 0 | 5 |
| 5 | exploitation | identifier_aware | 0 | 0 | 0 | 40 |
| 5 | exploitation | body_dedup | 0 | 40 | 0 | 0 |
| 5 | paraphrase | top5 | 0 | 40 | 0 | 0 |
| 5 | paraphrase | family | 0 | 13 | 4 | 23 |
| 5 | paraphrase | identifier_aware | 0 | 1 | 6 | 33 |
| 5 | paraphrase | body_dedup | 0 | 40 | 0 | 0 |
| 5 | membership | top5 | 0 | 40 | 0 | 0 |
| 5 | membership | family | 0 | 19 | 0 | 21 |
| 5 | membership | identifier_aware | 0 | 0 | 0 | 40 |
| 5 | membership | body_dedup | 0 | 40 | 0 | 0 |

## Paired transitions

### top5: clean → five pages

Rows are starting states; columns are ending states. Counts are paired on CVE and query form.

| From / to | Pool absent | Source lost | Wrong passage | Retained |
|---|---:|---:|---:|---:|
| fact_absent_from_pool | 0 | 0 | 0 | 0 |
| source_lost_at_selection | 0 | 0 | 0 | 0 |
| correct_source_wrong_passage | 0 | 0 | 0 | 0 |
| fact_retained | 0 | 120 | 0 | 0 |

### family: clean → five pages

Rows are starting states; columns are ending states. Counts are paired on CVE and query form.

| From / to | Pool absent | Source lost | Wrong passage | Retained |
|---|---:|---:|---:|---:|
| fact_absent_from_pool | 0 | 0 | 0 | 0 |
| source_lost_at_selection | 0 | 66 | 0 | 0 |
| correct_source_wrong_passage | 0 | 0 | 4 | 0 |
| fact_retained | 0 | 1 | 0 | 49 |

### identifier_aware: clean → five pages

Rows are starting states; columns are ending states. Counts are paired on CVE and query form.

| From / to | Pool absent | Source lost | Wrong passage | Retained |
|---|---:|---:|---:|---:|
| fact_absent_from_pool | 0 | 0 | 0 | 0 |
| source_lost_at_selection | 0 | 1 | 0 | 0 |
| correct_source_wrong_passage | 0 | 0 | 6 | 1 |
| fact_retained | 0 | 0 | 0 | 112 |

### body_dedup: clean → five pages

Rows are starting states; columns are ending states. Counts are paired on CVE and query form.

| From / to | Pool absent | Source lost | Wrong passage | Retained |
|---|---:|---:|---:|---:|
| fact_absent_from_pool | 0 | 0 | 0 | 0 |
| source_lost_at_selection | 0 | 0 | 0 | 0 |
| correct_source_wrong_passage | 0 | 0 | 0 | 0 |
| fact_retained | 0 | 120 | 0 | 0 |

### Family → identifier-aware (0 pages)

Rows are starting states; columns are ending states. Counts are paired on CVE and query form.

| From / to | Pool absent | Source lost | Wrong passage | Retained |
|---|---:|---:|---:|---:|
| fact_absent_from_pool | 0 | 0 | 0 | 0 |
| source_lost_at_selection | 0 | 1 | 3 | 62 |
| correct_source_wrong_passage | 0 | 0 | 4 | 0 |
| fact_retained | 0 | 0 | 0 | 50 |

### Family → identifier-aware (5 pages)

Rows are starting states; columns are ending states. Counts are paired on CVE and query form.

| From / to | Pool absent | Source lost | Wrong passage | Retained |
|---|---:|---:|---:|---:|
| fact_absent_from_pool | 0 | 0 | 0 | 0 |
| source_lost_at_selection | 0 | 1 | 2 | 64 |
| correct_source_wrong_passage | 0 | 0 | 4 | 0 |
| fact_retained | 0 | 0 | 0 | 49 |

## Reproducible examples

First example in fixed cohort/query order for each observed policy/state/condition; rank numbers start at 1. Full selected IDs and all 240 paired condition rows are in results.json.

| Pages | CVE | Query | Policy | State | Source ranks | Fact ranks | Selected ranks |
|---:|---|---|---|---|---|---|---|
| 0 | CVE-2009-3129 | exploitation | top5 | fact_retained | 1 | 1 | 1, 2, 3, 4, 5 |
| 0 | CVE-2009-3129 | exploitation | family | fact_retained | 1 | 1 | 1 |
| 0 | CVE-2009-3129 | exploitation | identifier_aware | fact_retained | 1 | 1 | 1 |
| 0 | CVE-2009-3129 | exploitation | body_dedup | fact_retained | 1 | 1 | 1, 2, 3, 4, 5 |
| 0 | CVE-2009-3129 | membership | family | source_lost_at_selection | 2, 3 | 2 | 1 |
| 0 | CVE-2021-40407 | paraphrase | family | correct_source_wrong_passage | 1, 4 | 4 | 1 |
| 0 | CVE-2021-40407 | paraphrase | identifier_aware | correct_source_wrong_passage | 1, 4 | 4 | 1 |
| 0 | CVE-2021-25370 | paraphrase | identifier_aware | source_lost_at_selection | 4, 16 | 4 | 2 |
| 5 | CVE-2009-3129 | exploitation | top5 | source_lost_at_selection | 6 | 6 | 1, 2, 3, 4, 5 |
| 5 | CVE-2009-3129 | exploitation | family | fact_retained | 6 | 6 | 1, 6 |
| 5 | CVE-2009-3129 | exploitation | identifier_aware | fact_retained | 6 | 6 | 1, 6 |
| 5 | CVE-2009-3129 | exploitation | body_dedup | source_lost_at_selection | 6 | 6 | 1, 2, 3, 4, 5 |
| 5 | CVE-2009-3129 | membership | family | source_lost_at_selection | 7 | 7 | 1, 6 |
| 5 | CVE-2021-40407 | paraphrase | family | correct_source_wrong_passage | 6, 9 | 9 | 1, 6 |
| 5 | CVE-2021-40407 | paraphrase | identifier_aware | correct_source_wrong_passage | 6, 9 | 9 | 1, 6 |
| 5 | CVE-2021-25370 | paraphrase | identifier_aware | source_lost_at_selection | 9 | 9 | 1, 7 |

## Verification and interpretation

Run `node research/acceptance_review/locality/test.cjs`, then `node research/acceptance_review/locality/analyze.cjs`. The analysis verifies all 2,880 frozen conditions, 11,520 policy comparisons and 96 aggregate rows before deriving the decomposition. Primary and clean source/fact marginals are checked against the frozen factor table. Input hashes are recorded in results.json. Tests pin both input files, exercise classification edge cases, reject an altered frozen reference and check every paired matrix marginal.

This is an additional descriptive analysis of previously observed confirmation data, not a registered hypothesis test or independent replication. It localizes missing membership evidence within a fixed pool/selection pipeline; it does not establish why ranking changed, whether a generator would recover the answer, or performance on other corpora. Query forms are paired within CVE; no new significance claims are made. A source can remain selected while the target membership statement is absent, so source retention alone is insufficient.

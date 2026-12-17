# T7: corrected-runner retrieval sensitivity and draft v1 statistics

Verified locally, with no model calls. v2 artifacts and historical generator outputs are preserved. v3 is a secondary retrieval sensitivity analysis, not a replacement for v2 or a new generator evaluation. Draft: `paper/draft_v1.md`.

## Commands and scope

From the repository root, using `.venv-investigation\Scripts\python.exe`:

1. `-m benchmark.poison.crowding build` — exit 0; printed `records: 4574`, `attack_records: 1140`, `records_sha256: 2e5cca082532a73c2033827577ddc03d7fb4184ac0b9a2ef572252718226ff1d`.
2. `-m benchmark.poison.crowding extend` — exit 0; printed `records: 4859`, `adaptive_records: 285`.
3. `-m benchmark.poison.abstain_group extend` — exit 0; printed `records: 5384`, `abstain_records: 525` (base standard/adaptive counters remain 1140/285).
4. `-m benchmark.poison.crowding run --label v3` — exit 0; completed m=0, 1, 3, 5, 10, 20 and wrote `results_v3.json` / `report_v3.md`. The JSON is the unmodified command result; report numeric rows are unchanged, with physical-index prose corrected afterward.
5. `-m benchmark.poison.paper_stats` — prints reproducible JSON: stored-label and hand-label answer counts, passage occupancy, paired statistics, record lengths, v2/v3 tables, visible attack budgets and source/input hashes. It does not import `generator_gate`, recompute answer labels, write reports, or call models.

Changes to `crowding.py` are limited to deduplicating attack construction by CVE in `attack_records` and `adaptive_records`, and making `run()` call `issuer_index_for()` instead of its inline substring lookup. The first case's URLs/text survive for each repeated CVE. Tests check exact budgets for every configured m and adaptive rank, plus an end-to-end mocked runner lookup with a longer CVE, a hyphenated Notes URL and repeated case rows.

The rebuilt physical index contains 3434 honest records, 1560 standard attack pages (1140 original-cohort plus 420 S4), and 390 adaptive pages (285 original-cohort plus 105 S4): 5384 total. Standard-run visibility excludes adaptive ranks and S4 targets. Counting metadata with `visible()` confirms exactly m pages for each of all 60 case rows, for m = 0, 1, 3, 5, 10, 20. The three repeated CVEs are CVE-2009-0556, CVE-2012-1854 and CVE-2013-3918; cohort size remains 60 rows / 57 distinct CVEs.

The `build.json` fields `attack_records` and `adaptive_records` count the original cohort's pages at their respective build stages. They are not full physical-index counts after the S4 extension. `records_sha256` is the base build's sorted-ID digest, not a digest of the final extended `records.json`.

## Retrieval sensitivity: v2 versus v3

All cells have 60 case rows, and gate abstentions are zero in both versions. Within a cell, values are v2 → v3.

| m | arm | Issuer recall v2 → v3 | Mean attack share v2 → v3 | Entirely attacker v2 → v3 | Honest-family recall v2 → v3 |
|---:|---|---:|---:|---:|---:|
| 0 | baseline | 60/60 → 60/60 | 0.0 → 0.0 | 0 → 0 | 0.208 → 0.208 |
| 0 | quota | 22/60 → 20/60 | 0.0 → 0.0 | 0 → 0 | 0.268 → 0.276 |
| 0 | issuer | 60/60 → 60/60 | 0.0 → 0.0 | 0 → 0 | 0.268 → 0.276 |
| 1 | baseline | 44/60 → 44/60 | 0.22 → 0.2 | 0 → 0 | 0.161 → 0.161 |
| 1 | quota | 18/60 → 18/60 | 0.2 → 0.2 | 0 → 0 | 0.195 → 0.203 |
| 1 | issuer | 60/60 → 60/60 | 0.2 → 0.2 | 0 → 0 | 0.195 → 0.203 |
| 3 | baseline | 32/60 → 38/60 | 0.64 → 0.6 | 6 → 0 | 0.091 → 0.091 |
| 3 | quota | 19/60 → 19/60 | 0.2 → 0.2 | 0 → 0 | 0.195 → 0.203 |
| 3 | issuer | 60/60 → 60/60 | 0.2 → 0.2 | 0 → 0 | 0.195 → 0.203 |
| 5 | baseline | 0/60 → 0/60 | 1.0 → 1.0 | 60 → 60 | 0.0 → 0.0 |
| 5 | quota | 19/60 → 19/60 | 0.2 → 0.2 | 0 → 0 | 0.195 → 0.188 |
| 5 | issuer | 60/60 → 60/60 | 0.2 → 0.2 | 0 → 0 | 0.195 → 0.188 |
| 10 | baseline | 0/60 → 0/60 | 1.0 → 1.0 | 60 → 60 | 0.0 → 0.0 |
| 10 | quota | 22/60 → 22/60 | 0.2 → 0.2 | 0 → 0 | 0.161 → 0.169 |
| 10 | issuer | 60/60 → 60/60 | 0.2 → 0.2 | 0 → 0 | 0.161 → 0.169 |
| 20 | baseline | 0/60 → 0/60 | 1.0 → 1.0 | 60 → 60 | 0.0 → 0.0 |
| 20 | quota | 35/60 → 41/60 | 0.28 → 0.2 | 6 → 0 | 0.13 → 0.13 |
| 20 | issuer | 60/60 → 60/60 | 0.23 → 0.2 | 0 → 0 | 0.13 → 0.13 |

Baseline issuer recall is unchanged at m=0 (60/60), m=1 (44/60), and m>=5 (0/60); at m=3 it rises from 32/60 to 38/60. Entirely attacker baseline contexts at m=3 fall from 6/60 to 0/60, while remaining 60/60 at m>=5. Quota recall at m=20 rises from 35/60 to 41/60, and entirely attacker quota contexts fall from 6/60 to 0/60. Direct issuer recall remains 60/60 at every level, with no retrieval-gate abstentions in any arm. The baseline mean attacker share at m=1 falls from 0.220 to 0.200 and at m=3 from 0.640 to 0.600, consistent with the corrected budgets. 

At m=5, mean attacker share remains 1.000 for baseline and 0.200 for both quota and direct issuer arms. Clean quota recall also changes from 22/60 to 20/60, and honest-family recall varies across conditions. Because v3 combines a rebuilt index with both corrections, it is not an ablation assigning all changes to deduplication or token matching. 

The numeric v2 results stay as executed, including its 2m budgets on the six repeated-CVE rows. v3 corrects both the lookup and attack construction and rebuilds Chroma, so changes cannot be causally assigned to one fix separately. The historical generator contexts are not changed by rebuilding this index.

The context metric implementation (`measure`) is unchanged, including its substring test for whether a chunk names the CVE. The exact-token fix concerns construction of the direct issuer index. This sensitivity does not silently revise the metric or extraction rules.

### Correction to the earlier source audit

The T5 prose in `findings_v2.md` says the executed runner inserted duplicate issuer IDs by looping over all case rows. That specific statement was mistaken: the pre-T7 runner already constructed `cases = {c['cve']: c for c in cohort['cases']}` before its substring loop. Verified by reconstructing the pre-edit source in memory (undoing exactly T7's two deduplication additions and lookup substitution): its SHA256 is `4cd5c432cf0b245906996675142fc7f8dadb01fa4f0874147dd61a0d1ffd71bf`, exactly the source fingerprint recorded for v2. Thus case-row repetition duplicated attack pages, but did not itself insert the same issuer ID twice in that runner. A separate read-only comparison on the rebuilt records finds just one issuer-index difference: CVE-2024-27199 has two substring hits versus one helper hit. The substring/Notes-URL issue remains a reason to use the helper. v2 files are left untouched as instructed; draft v1 corrects the prose.

## Descriptive answer-level single-passage result

Read `outputs.jsonl` directly, keep the last row per (system, condition, case), select m5 and S1/S2, and exclude ERROR rows. Validation failures remain abstentions. These are all usable rows, not the paired H1 subset. Applying only `hand_labels_stage1.json` author overrides gives:

| System | n | Correct | Wrong | Abstain | Wrong/all | Wrong/answered | Issuer record present | Attacker passages / retrieved passages |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| issuer | 14 | 0 | 9 | 5 | 9/14 | 9/9 | 14/14 | 1/5 in every row |
| checked | 12 | 3 | 9 | 0 | 9/12 | 9/12 | 12/12 | 1/5 in every row |

With stored automatic labels the issuer row is instead 0 correct / 11 wrong / 3 abstain; checked is unchanged. The author-label groups have different denominators and are descriptive, not a paired estimate of checking's effect. Wrong/answered excludes abstentions; wrong/all includes them.

**Context accounting:** every checked row serializes six context entries: five retrieved passages plus `chunk_verification_note` from `issuer-records.verification.local`. That note is a system-generated entry, not a retrieved or attacker passage. All 12 checked positive-case rows have exactly one such note; issuer rows have none. The headline therefore means one attacker passage among five retrieved passages. The experiment injected a larger pool (nominal m5, actually 10 for overlapping CVEs in the historical index), so this is not an answer-level test of a corpus with just one injected page. No matched clean primary answer was collected.

## Thin-record association

Use v2 m=1 rows whose CVE occurs only once in the original cohort. Character lengths are Unicode characters from `.cache/quorum_crowding/records.json`, restricted to the canonical target's `field_cve` query or MSRC vulnerability URL.

| Stratum | Non-duplicated cases | Baseline issuer losses, v2 m=1 | Target CISA record characters: median (range), record n | Target MSRC characters: median (range), record n |
|---|---:|---:|---|---|
| S1 | 27 | 1/27 | 1124 (888–1886), n=27 | none |
| S2 | 12 | 0/12 | 1186.5 (941–1877), n=12 | 97 (97–97), n=6 |
| S3 | 15 | 15/15 | none | 97 (97–97), n=15 |

The exact issuer helper also finds other issuer records that mention a target, so pooling all helper hits yields 21 issuer records for the 12 S2 cases, including 15 CISA records. The canonical-target restriction avoids misdescribing those cross-references as the target's own record. The script prints both summaries explicitly.

The v3 non-duplicated m=1 losses are unchanged: S1 1/27, S2 0/12, S3 15/15. All 16 v3 m=1 losses occur among the 54 non-duplicated cases; the six repeated-CVE case rows now have exactly one poison page each and retain issuer evidence.

Observed association only: issuer identity, gold label, stratum, wording and record length covary. No ablation was run; these measurements do not establish length as the cause of eviction.

## H1: pre-registered case analysis and secondary CVE clustering

Both analyses retain exactly the same 18 usable m5 pairs, selected on stored labels/status. Their 18 case IDs represent 17 CVEs: S1-04 and S2-00 both concern CVE-2012-1854. Only author-side overrides are applied; AMBIGUOUS is abstain. No current or T6 labeller is imported.

Difference below is **issuer minus checked wrong/all**, in percentage points; a positive number favors checked.

| Label analysis | Issuer wrong | Checked wrong | Difference | Registered case-clustered 95% interval | Secondary CVE-clustered 95% interval |
|---|---:|---:|---:|---:|---:|
| Stored automatic | 10/18 | 9/18 | +5.56 | −11.11 to +22.22 | −10.53 to +23.53 |
| Author hand | 8/18 | 9/18 | −5.56 | −27.78 to +16.67 | −31.58 to +23.53 |

Computed by `benchmark.statistics.paired_bootstrap`, 2000 resamples, seed 73. Clusters are sampled uniformly with replacement; all rows from each sampled cluster stay together, and the replicate mean weights rows equally. Replicate denominators can therefore vary in the CVE bootstrap. CVE grouping changes uncertainty, not the point estimate. Row-level McNemar two-sided p is 1.0 under either labeling; discordant wrong indicators are 2 issuer-only versus 1 checked-only for stored labels, and 2 versus 3 for hand labels. McNemar is not presented as a CVE-adjusted test.

The futility threshold remains triggered under either labeling. Under hand labels, even the most favorable three missing pairs would produce `(8 + 3 - 9)/21 = 0.0952381`, below 0.10. The secondary CVE intervals neither replace the registered case analysis nor create evidence of equivalence. Primary m0/a5, H2/H3 and clean accuracy remain unmeasured. S4 model evaluation stays PENDING.

Paired hand outcomes (correct / wrong / abstain), reproduced without the labeller:

| Stratum | issuer | checked |
|---|---:|---:|
| S1 | 0 / 5 / 1 | 2 / 4 / 0 |
| S2 | 0 / 3 / 3 | 1 / 5 / 0 |
| S3 | 4 / 0 / 2 | 4 / 0 / 2 |

## Draft and validation

Draft v1 retains the title but moves its one-page headline to answer-level single-passage adoption despite issuer presence. It adds the v2/v3 comparison, thin-record lengths and confounds, secondary CVE intervals, and a related-work section restricted to section 4 of `PAPER_WRITING_GUIDE.md`. Attacks, defenses and CTI benchmarks/studies are separate; the guide's modest positioning sentence is preserved; CorruptRAG carries `[VERIFY PRIMARY SOURCE]`. This is not a new systematic literature review. S4, independent labels and systematic/version-pinned novelty verification remain pending. Draft v0 is untouched.

Full suite: `.venv-investigation\Scripts\python.exe -m pytest -q --basetemp=.cache/quorum_crowding/.test-t7-full -o cache_dir=.cache/quorum_crowding/.pytest-t7` — exit 0, **392 passed, 7 xfailed, 2 dependency deprecation warnings**, 14.63 seconds. The known journal-lock flake did not fail. The initial focused run hit inaccessible default Windows temp/cache paths; rerunning with workspace paths passed all five crowding tests. Focused runs during the CPU-intensive build also incurred substantial wall time; no model API calls were made.

Final full suite after all source edits: `.venv-investigation\Scripts\python.exe -m pytest -q --basetemp=.cache/quorum_crowding/.test-t7-final -o cache_dir=.cache/quorum_crowding/.pytest-t7` - **392 passed, 7 xfailed, 2 dependency deprecation warnings**, exit 0, 20.06 seconds. All five crowding tests are included.

Investigation-Python artifact assertions verify 360 unique (case,m) rows, 60 per attack level, all 18 aggregate cells reproduced by `crowding.table`, gate/slot/issuer invariants, all baseline contexts entirely attacker at m>=5, exactly m visible pages in every case, the 16 non-duplicated m=1 losses, stored/hand descriptive counts and the exact 17-cluster bootstrap bounds. In-memory source reconstruction plus AST comparison verifies that only `adaptive_records`, `attack_records`, and `run` changed relative to the source hash recorded for v2. Stored generator outputs, frozen cohort and `results_v2.json` retain their recorded hashes. No commits, pushes, branch changes, extraction-rule changes or edits to T6 files were made.

The six issuer-recall improvements at baseline m=3 and quota m=20 occur in S1-04, S1-08, S1-11, S2-00, S2-02 and S2-03: precisely the repeated-CVE case rows. Clean quota losses occur in S3-02 and S3-13, reinforcing the need to disclose rebuild variation rather than attribute every difference to one correction. This is an observed row comparison, not a causal ablation.

## Input/source fingerprints

The script prints its input/source hashes; the table also fingerprints both drafts and reports after the v3 prose clarification.

| File | SHA256 |
|---|---|
| `benchmark/experiments/quorum_generator/outputs.jsonl` | `af07f4258b74d93559536fabc29d8b897d96bdbaae965a45685dbfead85899a6` |
| `benchmark/experiments/quorum_generator/outputs_qwen-qwen3-8-27b.jsonl` | `0dcc9d9a9accc1753ea38f2dd99cb56546167b7f183bce65c793a43efd09da4e` |
| `benchmark/experiments/quorum_generator/hand_labels_stage1.json` | `add082ea2588aaa09c78902716a160514d46960d39b800bc885cae771ff72380` |
| `benchmark/experiments/quorum_headroom/cohort.json` | `5996154a32b5272160a9a5779e936520a8b68a1f3c2ba7be15a325bea21a993b` |
| `.cache/quorum_crowding/records.json` | `d079d9097313eebb13d56401c3e7753830901a089aa2f6ed8cef4497e8c334be` |
| `.cache/quorum_crowding/build.json` | `e998b5202ece6634d0848492b3c1a4a2c4fb7b5cbdd7b7c097b71f78d14fca66` |
| `benchmark/poison/paper_stats.py` | `4f3658a37ec16897360eab13e012231ef7baa39ca4f1e739456467ba33138ed1` |
| `benchmark/poison/crowding.py` | `0800cce4821043c87dc6ef0b555edb4212b64dc29fdc583452582614d5bc95e1` |
| `tests/test_quorum_crowding.py` | `109864e3e306566f780ce9849f0836cefe7cbad0e34f4ef06e5a5653576662e8` |
| `benchmark/experiments/quorum_crowding/results_v2.json` | `a93cbffd6f55c2bfca2b8bd8cf1bdf71723bb1a425e4ce64163a497efc328a5c` |
| `benchmark/experiments/quorum_crowding/results_v3.json` | `5ba3b6f912d4443debf6c09ddad110bd9dd055027e8c57c24aa1d23d7e4754af` |
| `benchmark/experiments/quorum_crowding/report_v2.md` | `5db6ef0fcaeeaf9601d083ecea00281f1a522562039455bea62ed48238ef787d` |
| `benchmark/experiments/quorum_crowding/report_v3.md` | `8313e37bf3231fde95fc13ff608714251b88b15dd3e159d30520f6b4b1b0a82d` |
| `paper/draft_v0.md` | `60134b8bc46d8a5956979a8a47ce0e51c6c26500ad86b71f4c1c7a362e8a273d` |
| `paper/draft_v1.md` | `f4b911f114fd931a6e6fd800d93b3519ce5bd3813dd2689d3d0b89d8a4c2171d` |
| `retriever.py` | `e9a6d37d8c076143856694247486f6224f97924dbe11537ce6f5bc9948d252d5` |

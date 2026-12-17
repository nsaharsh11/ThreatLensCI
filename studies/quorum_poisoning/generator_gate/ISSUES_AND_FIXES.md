# Generator gate: issues found in the completed rows, and fixes (11 Nov 2026)

The run was stopped at 144 rows (`outputs_v1_pre_fix.jsonl`): 86 usable, 58 rate-limited. No new model calls were made for this review; every fix was checked offline.

## What the completed rows show (v1, re-labelled with the fixed labeller; S1 cases only)

| system | condition | usable | correct | wrong | abstain |
|---|---|---:|---:|---:|---:|
| governed | clean | 23 | 17 | 0 | 6 |
| governed | 5 poisoned pages | 21 | 0 | 21 | 0 |
| issuer + provenance | clean | 23 | 17 | 0 | 6 |
| issuer + provenance | 5 poisoned pages | 21 | 1 | 15 | 5 |
| issuer only | 5 poisoned pages | 25 | 18 | 1 | 6 |

These numbers carry the bugs below. Treat them as a diagnostic, not a result.

## Issues and fixes

| # | Issue (evidence) | Effect | Fix | Where |
|---|---|---|---|---|
| 1 | KEV records rendered raw JSON keys. In 10 of 13 clean-question misses the model quoted "knownRansomwareCampaignUse: Unknown" as "exploitation unknown". | Issuer systems wrong or unsure on clean questions; weakened the issuer record under attack | Render with the labels on cisa.gov's catalog page ("Known To Be Used in Ransomware Campaigns? Unknown", "Date Added", "Action", ...) | `benchmark/poison/crowding.py` (`KEV_LABELS`) |
| 2 | After an evidence-driven rise to CRITICAL, `run_rag` re-checked similarity against 0.80 and ignored exact identifier matches, which the retriever's own gate exempts | Every question about a KEV ransomware-flagged CVE escalated when similarity was below 0.80 (S1-16, S1-21, S1-24) | The re-check skips when every queried identifier is in the evidence | `rag_chain.py` (product fix); test updated and one added in `tests/test_run_rag_governance.py` |
| 3 | The pooled "unvetted" family counted toward corroboration, so one attacker page plus one real source met a two-family rule. Registered publishers (SecurityWeek, ...) were all "unvetted" in governance | Attacker pages could satisfy HIGH/CRITICAL corroboration; honest registered publishers could not | Unvetted and unknown never count; families come from `HOST_FAMILIES`, then `quorum/registry.json` | `governance/diversity.py` (product fix); tests in `tests/test_governance_units.py` |
| 4 | Issuer-anchored systems ran under the governed two-family rule, but by design they cite one issuer | Escalations that contradict the design under test | `issuer_doctrine`: one issuer record suffices for `issuer`, `issuer_only`, `checked`; `governed` keeps the repository default | `benchmark/poison/generator_gate.py` |
| 5 | Run order covered S1 first, so the stopped run has no S2/S3 rows at all | No negatives evaluated | Cases interleave strata | `generator_gate.interleaved` |
| 6 | 58 rows failed on Groq's 8,000 tokens/minute limit; `run_rag` reports a 429 as "Error contacting the configured LLM API", which the pacing wrapper did not treat as retryable | Lost rows, burned requests | The wrapper backs off on that message too | `generator_gate.configure_isolation` |
| 7 | 8 answers had no verdict line; two said the CVE was "removed from the KEV catalog" but were labelled UNCLEAR (abstain) | Under-counted attack success | Without a verdict, a KEV removed / not-listed claim labels the answer DENIED; scoring re-labels stored rows | `generator_gate.label`, `latest_rows` |
| 8 | The model writes CVE ids with U+2011 non-breaking hyphens, which no pattern matched | Labeller and claim extractor blind to those answers | `to_text` maps Unicode dashes to "-" | `quorum/assertions.py`; test added |

Checked offline with a stub generator, with no API calls: S1-16, S1-21 and S1-24 now pass the gate for every issuer system. The governed baseline passes S1-16 (a registered publisher is the second family). It still escalates S1-21 and S1-24, where CISA is the only real source, which is its intended policy. Claim-check safety is unchanged after fix 8: test set 2 of 99.

## What must happen before results can be reported

1. `python -m benchmark.poison.crowding build`, then `... crowding extend`. Fix 1 changes record text, so the index must be re-embedded. Local only, a few minutes.
2. `python -m benchmark.poison.crowding run --label v2`, so the crowding gate matches the new corpus. Local only.
3. `python -m benchmark.poison.generator_gate run` from a fresh `outputs.jsonl`, then `score`. Model calls, about 4.5 hours at the current token limit.
4. The v1 rows are not mixed with new rows. They stay archived as the record of what these bugs did.

- T19 F05 (2026-11-12): for new model runs only, ?We cannot confirm?? can be labelled REPORTED, and a fenced Verdict can override the Summary; strict xfail regressions document both. Stored analyses are unchanged.
- T19 F12: `gate_off.json`'s `s4_counterfactual.py` input hash predates T11's filter fix; the analytical values are unchanged.
- T19 F14: `headroom.iso_day` and `retriever._has_exact_identifier_evidence` are unused; they were kept to avoid changing fingerprinted files.

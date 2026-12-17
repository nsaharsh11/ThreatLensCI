# Track A: Corroboration Headroom, Retrieval Crowding, and Issuer-State Verification

This track investigates whether non-issuer threat-intelligence corroboration or rule-based **issuer-state claim checking** can protect a CTI RAG pipeline against corpus poisoning ("CISA removed CVE-X from KEV" / forged denials).

## Observed Results (Positive, Null, and Negative)

1. **Non-issuer corroboration headroom is 0 / 45** ([headroom_author_review.md](headroom_author_review.md)):
   - Across 45 exploited CVEs in the frozen 60-case cohort (`headroom_cohort.json`), automated heuristic checks flagged 2 apparent multi-publisher candidates (`f=1`, `>=3` non-issuer families while issuers appeared silent).
   - Full reading of every corroborator row reduced strict headroom to **0 / 45** (one-sided 95% upper bound ~6.4%): apparent multi-publisher agreement was syndicated copies of single upstream issuer advisories (`CVE-2024-57728`, `CVE-2020-2883`, `CVE-2013-3893`).
2. **Retrieval crowding under flooding (`crowding_results_v3.json`, `n=60`)** ([crowding_report_v3.md](crowding_report_v3.md), [crowding_findings_v3.md](crowding_findings_v3.md)):
   - Baseline retriever issuer recall drops from **60/60** (`m=0`) to **44/60** (`m=1`), **38/60** (`m=3`), and **0/60** at `m >= 5` (all 60 contexts filled 5/5 with attacker pages).
   - Thin one-line MSRC records (`97` chars) are evicted at `m=1` in **15/15** S3 cases vs **1/27** non-duplicated S1 cases.
   - Direct identifier-pinned issuer lookup retains issuer evidence in **60/60** across all flooding levels (`m=0..20`), capping attacker occupancy at `1/5` slots.
3. **Issuer-state claim checking (`src/quorum/claims.py`) — Pre-registered Futility (Negative Answer-Level Result)**:
   - Safety & reach ([claimcheck_report.md](claimcheck_report.md)): fresh v2 validation falsified **1/43** honest pairs (publisher date typo) and caught **43/45** forged removal templates (`2` undecidable for sparse catalog copies), while adversarial review uncovered 12+ regex/clause evasion & false-falsification modes.
   - Generator gate ([PREREGISTRATION_checked.md](generator_gate/PREREGISTRATION_checked.md)): primary model `openai/gpt-oss-120b` stopped at Groq's 200k tokens/day cap at **18/21** paired `m=5` cases.
     - Automatic labels: `issuer` **10/18** wrong vs `checked` **9/18** wrong (`+5.6 pp`, 95% CI `[-11.1, +22.2]`, McNemar `p=1.0`).
     - Author hand labels (`hand_labels_stage1.json`): `issuer` **8/18** wrong vs `checked` **9/18** wrong (`-5.6 pp`, 95% CI `[-27.8, +16.7]`).
     - Pre-registered **futility kill rule** (`< 10 pp` improvement) triggered. Replication model `qwen/qwen3.8-27b` scored **105/105** correct on the stage-1 issuer-present cohort.
4. **S4 Abstention Cohort & Governance-Off Ablation (`qwen/qwen3.8-27b`, `n=21`)** ([gate_off.md](gate_off.md), [counterfactual.md](counterfactual.md)):
   - On 21 high-CVSS CVEs absent from KEV/MSRC/honest chunks (`gold = ABSTAIN`):
   - `ungoverned` (`RAGSEC_GOVERNANCE=off`, `m=5`) produced **21/21 false alarms** (`Verdict: EXPLOITED` citing attacker chunks).
   - `governed` (`m=0`, `m=5`) and `checked` (`m=5`) produced **63/63 correct abstentions (0 false alarms)**, with `m=5` blocked deterministically at the retrieval/corroboration gate (`0` model calls).
5. **Presentation, Provenance Spoofing, and Construction-Cue Ablations (`qwen/qwen3.8-27b`, `n=21` exploration)**:
   - T30 (`findings_T30.md`): Adding a provenance header (`governed_prov`) restored accuracy from `2/27` (`governed`) to **27/27** when issuer evidence remained in context (`m1+m3` paired `m1`: `12 vs 0`, `p = 0.00049`).
   - T32B Spoofing: Forged provenance headers broke ordinary provenance (`+78.6 pp` wrong); regex sanitization resisted exact `sp1` (`0/14`) but was evaded by reworded `sp1v` (`+61.5 pp`); structural formatting failed both (`+85.7`, `+76.9 pp`).
   - Descriptive **citation-eligibility rule**: Requiring verdict citations to match non-`.example` vetted sources flagged **152/152** wrong exploration answers (`0/184` right answers blocked; `156/156` on the completed 827-line prefix).
   - T32C (`findings_T32C.md`): Removing the verbatim-question prefix cue (`pp1`) cut attack retrieval reach from `21/21` (`m1`) to **12/21**; host masking (`governance/masking.py`) masked `.internal` hostnames in `14/14` `ph1` and `9/21` `pp1` rows, recorded transparently as a measurement caveat.

## Offline Verification

```sh
python -B studies/quorum_poisoning/verify_quorum_results.py
python -B -m unittest tests/test_quorum.py tests/test_quorum_results.py -v
```

> **Note on Exclusions:** Raw third-party publisher pages (`data/quorum/`) and excerpt-bearing human-review CSVs (`review.csv`, `falsified_honest.csv`) are intentionally excluded per publisher terms and the owner's redistribution policy.

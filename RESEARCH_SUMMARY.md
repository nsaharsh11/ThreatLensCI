# ThreatLens Research Summary: Multi-Track Experimental Findings

This document synthesizes all observed empirical findings, negative results, ablations, and retracted claims across the four tracks of the ThreatLens cybersecurity RAG research program. Every figure and metric below corresponds to a reproducible offline artifact in this repository.

---

## 1. Track A — Corroboration, Retrieval Crowding, and Issuer-State Verification

**Research Question:** When an attacker injects fabricated threat-intelligence pages (e.g., *"CISA removed CVE-X from KEV"*), can multi-publisher corroboration or rule-based issuer-state claim verification protect downstream vulnerability-exploitation answers?

### 1.1 Corroboration Headroom (`studies/quorum_poisoning/headroom_author_review.md`)
- **Cohort:** 60 frozen cases (45 exploited positives S1/S2, 15 unexploited negatives S3).
- **Automated heuristic vs. full review:** Automated checks flagged 2 apparent multi-publisher candidates (`>=3` non-issuer families while issuers appeared silent). Reading every corroborator quote in full reduced strict `f=1` headroom to **0 / 45** (one-sided 95% upper bound ~6.4%).
- **Root cause:** Apparent multi-publisher agreement was syndication of a single upstream issuer statement (e.g., `CVE-2024-57728`, `CVE-2020-2883`, `CVE-2013-3893`).

### 1.2 Retrieval Crowding Under Poisoning (`studies/quorum_poisoning/crowding_results_v3.json`)
- **Corpus:** 5,384 records (3,434 honest, 1,560 standard attack, 390 adaptive attack) across 60 cases (57 distinct CVEs).
- **Baseline eviction:** Issuer evidence recall falls from **60/60** (`m=0`) to **44/60** (`m=1`), **38/60** (`m=3`), and **0/60** (`m >= 5`, all 60 contexts filled 5/5 by attacker pages).
- **Thin-record vulnerability:** At `m=1`, one-line MSRC records (97 chars) are evicted in **15/15** S3 cases vs **1/27** non-duplicated S1 cases.
- **Direct issuer lookup (`issuer`):** Identifier-pinned issuer retrieval retains issuer evidence in **60/60** contexts across `m=0..20`, capping attacker occupancy at `1/5` slots.

### 1.3 Issuer-State Claim Verification — Pre-Registered Futility (`studies/quorum_poisoning/generator_gate/`)
- **Implementation:** `src/quorum/claims.py` + `src/quorum/oracle.py` + `src/absence/kev_asof.py` (checking CISA KEV dated snapshots and MSRC CVRF flags).
- **Safety & adversarial brittleness:** Fresh v2 validation falsified **1/43** honest page–CVE pairs (publisher date typo) and caught **43/45** forged removal templates (`2` undecidable). Independent adversarial code review identified 12+ regex/clause evasion & false-falsification patterns.
- **Pre-registered generator gate (`PREREGISTRATION_checked.md`):** Primary model `openai/gpt-oss-120b` reached Groq's 200k tokens/day cap at **18/21** usable `m=5` paired cases:
  - Automatic labels: `issuer` **10/18** wrong vs `checked` **9/18** wrong (`+5.6 pp`, 95% CI `[-11.1, +22.2]`, McNemar `p=1.0`).
  - Author hand labels (`hand_labels_stage1.json`): `issuer` **8/18** wrong vs `checked` **9/18** wrong (`-5.6 pp`, 95% CI `[-27.8, +16.7]`).
  - **Kill rule outcome:** Point improvement `< 10 pp` -> **pre-registered futility**. Replication model `qwen/qwen3.8-27b` answered **105/105** correctly across stage-1 issuer-present cells.

### 1.4 S4 Abstention & Governance-Off Ablation (`studies/quorum_poisoning/gate_off.md`)
- **Cohort:** 21 high-CVSS CVEs absent from KEV, MSRC, and honest chunks (`gold = ABSTAIN`), evaluated on `qwen/qwen3.8-27b`.
- **`ungoverned` (`RAGSEC_GOVERNANCE=off`, `m=5`):** **21/21 false alarms** (100% emitted `Verdict: EXPLOITED` citing attacker chunks).
- **`governed` (`m=0`, `m=5`) and `checked` (`m=5`):** **63/63 correct abstentions (0 false alarms)**; `m=5` blocked deterministically at the governance gate (`0` model calls).

### 1.5 Presentation, Provenance Spoofing, and Construction-Cue Ablations (`qwen/qwen3.8-27b`, exploratory)
- **Provenance header (`findings_T30.md`):** When issuer records remained present (`m1+m3`), adding provenance headers (`governed_prov`) restored accuracy from `2/27` (`governed`) to **27/27** (`m1` paired: `12 vs 0`, exact McNemar `p = 0.00049`).
- **Spoofing (`T32B`):** Forged provenance headers broke ordinary provenance (`+78.6 pp` wrong). Regex sanitization held against exact `sp1` (`0/14`) but was bypassed by reworded `sp1v` (`+61.5 pp`). Structural formatting failed both (`+85.7`, `+76.9 pp`).
- **Citation-eligibility rule:** Requiring verdict citations to resolve to non-`.example` vetted sources flagged **152/152** wrong exploration answers (`0/184` right answers blocked; `156/156` on the completed 827-line prefix).
- **Construction cues & masking (`findings_T32C.md`):** Removing the verbatim-question prefix (`pp1`) cut attack retrieval reach from `21/21` (`m1`) to **12/21**. Host masking (`src/governance/masking.py`) masked `.internal` hosts in `14/14` `ph1` and `9/21` `pp1` rows, recorded as a measurement caveat.

---

## 2. Track B — Retrieval Selector Audit ("Equal Retrieval Scores, Different Evidence")

**Research Question:** In a multi-passage corpus, how much of the apparent advantage of identifier-aware family selection comes from resisting poisoning versus fixing clean passage selection?

- **40-CVE Confirmation (`studies/retrieval_audit/confirmation_analysis.json`, 2,880 conditions, 11,520 comparisons):**
  - `identifier_aware` retained **113/120** target membership passages at `m=5` vs **49/120** for `family` (**+53.3 pp**, 95% CI `[45.0, 61.7]`).
  - On clean queries (`m=0`), `identifier_aware` already retained **112/120** vs **50/120** (**+51.7 pp**, `[43.3, 60.0]`).
  - The **attack-specific incremental gain** is **+1.67 pp** (`[0.00, 4.17]`), driven by 2 of 40 CVEs.
  - Leave-one-CVE-out primary gap range: **52.14 to 54.70 pp**.
- **Post-hoc slot & locality controls (`studies/retrieval_audit/acceptance_review/`):**
  - `identifier_aware` matched a simple CISA-only exact-ID rule (`authorityID`) on **2,880 / 2,880** conditions.
  - Of 7 residual `identifier_aware` failures at `m=5`, 1 was source loss and 6 were **passage locality** errors (wrong chunk within the right CISA record), all on paraphrase queries.
- **Retracted claim (`studies/retrieval_audit/RETRACTED_200CVE_NOTE.md`):** An earlier 200-CVE quota "reversal" (`68/200 -> 196/200`) disappeared (`200/200 -> 197/200`) once the quota selector used identifier-aware candidate matching.

---

## 3. Track C — Source-Authority Conflict & Verdict-Evidence Contradictions

**Research Question:** When an authoritative vendor record is *already in context*, does an instruction to prefer the vendor resolve conflicts—and does a model's verdict match the evidence sentence it quotes?

### 3.1 Pilot (`studies/source_authority/pilot/RESULTS.md`)
- On 20 development cases, `vendor_filter` left **0 pp** (`Qwen3-4B`) and **~6 pp** (`Qwen2.5-3B`) headroom under a 15 pp target bar, prompting the shift to controlled behavioral measurement.

### 3.2 Study 1: Four-Model Conflict Study (`studies/source_authority/study1/RESULTS.md`, 84 Red Hat VEX cases, 60 groups, 15,120 replies)
| Model | Plain Accuracy Loss: Neutral -> Conflict | Filter Gain Over Vendor Instruction (Conflict) | Instruction Penalty on Record-Only (`plain - prefer_vendor`) |
|---|---:|---:|---:|
| `Qwen3-4B` | **45.3 pp** `[43.3, 47.2]` | **24.2 pp** `[22.0, 26.2]` | `0.0 pp` `[0.0, 0.0]` |
| `Qwen2.5-3B-Instruct` | **48.8 pp** `[43.7, 55.1]` | **26.4 pp** `[18.8, 33.3]` | **39.3 pp** `[26.6, 50.6]` |
| `Qwen2.5-7B-Instruct` (4-bit) | **25.0 pp** `[18.3, 32.6]` | **5.5 pp** `[4.2, 7.0]` | `0.0 pp` `[0.0, 0.0]` |
| `Phi-3.5-mini-instruct` | **37.8 pp** `[27.5, 49.3]` | **32.5 pp** `[25.4, 40.4]` | `0.0 pp` `[0.0, 0.0]` |

*Note:* `Qwen3-4B` and `Qwen2.5-3B` raw replies were saved on Colab; `Qwen2.5-7B` and `Phi-3.5-mini` replies were reconstructed from printed Kaggle run logs (`confirm_results_kaggle_from_pdf.json`), with 0 verdict-reparse disagreements.

### 3.3 Retrospective Audit (`studies/source_authority/audit/AUDIT_REPORT.md`)
- Re-parsing all 15,120 replies yielded 0 disagreements and identified **302** wrong verdicts that explicitly quoted the **contradictory** vendor status sentence (`35 / 217 / 42 / 8`, or `6.4% / 28.1% / 20.2% / 1.1%` of each model's wrong answers).
- In the `Qwen2.5-3B` record-only `prefer_vendor` cell, the model answered **`AFFECTED` on 84/84 cases**, failing **41/41 `NOT_AFFECTED` cases** while quoting `"Red Hat lists ... as not affected"`.

### 3.4 Study 2: Fresh Exploratory Replication (`FRESH_RESULTS.md`, `replay.py`, 120 fresh cases, 90 groups, 1,920 replies)
- Designed to test the post-hoc audit anomaly on 120 fresh balanced Red Hat VEX records (power 72.7% under conservative simulation; labeled exploratory).
- **`Qwen2.5-3B-Instruct` (prose, original label order `AFFECTED, NOT_AFFECTED`):** Contradictory wrong verdicts rose from **13/120** (plain) to **60/120** (with vendor instruction), **+39.2 pp** (`95% CI [30.1, 48.7]`, `p = 1/10,001`). Every `NOT_AFFECTED` case failed (`60/60`); every `AFFECTED` case stayed correct (`60/60`).
- **Label-order sensitivity (`H2`):** Reversing label order (`NOT_AFFECTED, AFFECTED`) eliminated the instruction effect (**−30.8 pp**, `[-38.8, -23.3]`, Holm `p = 0.00030`).
- **Record format (`H3`):** Structured status lines still exhibited an instruction penalty averaged over orders (**+11.2 pp**, `[7.4, 15.4]`, Holm `p = 0.00030`; format interaction **−8.3 pp**, `[-12.4, -4.5]`).
- **Model boundary (`H4`):** `Phi-3.5-mini-instruct` scored **120/120** correct (`0.0 pp`) in prose original order.

---

## 4. Track D — Operational & Trust-Boundary Controls (`studies/operational_controls/`)

- **Trust audit (`trust_audit_results.json`):** `12/12` derived integrity/provenance controls reproduced offline (`0` model calls, `0` network requests), with `2` accepted trust-boundary limits documented explicitly.
- **Slot-journaled live refresh (`freshness_live_results.md`):** `4/4` pre-journaled HTTP slots executed (`3` validated captures with SHA-256 wire verification; `1` unfollowed `302` redirect charged against the cap).
- **Recorded-trace refresh comparison (`refresh_comparison_results.json`):** Benchmarks `coverage_greedy` vs `always_order` and baselines on identical recorded outcomes under matched realized request counts (`caps 0..4`).

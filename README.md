<div align="center">

# ThreatLens

**Empirical Cybersecurity Research on CTI Retrieval Poisoning, Source-Authority Conflicts, Deterministic RAG Governance, and Verdict–Evidence Faithfulness**

[![CI Verification](https://github.com/nsaharsh11/ThreatLensCI/actions/workflows/verify.yml/badge.svg)](https://github.com/nsaharsh11/ThreatLensCI/actions/workflows/verify.yml)
[![Offline Verification](https://img.shields.io/badge/verification-SHA--256%20%2B%2025%20offline%20tests-166534)](#quick-verification)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B%20(stdlib%20core)-0f4c81)](#quick-verification)
[![License: MIT & CC BY 4.0](https://img.shields.io/badge/license-MIT%20(code)%20%7C%20CC%20BY%204.0%20(data)-556587)](LICENSE)

[Architecture](ARCHITECTURE.md) · [Observed Results](#observed-results-across-tracks) · [Research Rigor](#methodological-rigor-scorecard) · [Deterministic Controls](#deterministic-governance-code-src) · [Quick Verification](#quick-verification)

</div>

---

**ThreatLens** investigates a foundational security question for Retrieval-Augmented Generation (RAG) in Cyber Threat Intelligence (CTI): **when an adversary floods a retrieval corpus or injects conflicting claims, can retrieval selectors, claim checkers, or prompt instructions produce faithful vulnerability verdicts?**

Across **4 empirical tracks**, **17,000+ archived LLM replies**, and **2,880 retrieval-selector conditions**, this repository releases both the **deterministic cybersecurity governance engine** (`src/governance/`, `src/quorum/`) and **offline-verifiable experimental artifacts**—reporting positive findings, pre-registered negative results (futility), and a retracted claim transparently.

> [!IMPORTANT]
> **Scientific Scope & Transparency:** Gold vulnerability labels in Track C are **machine-verified** against archived Red Hat CSAF/VEX JSON pointers (`vex_verified_labels.json`, `locked_study.zip`). Independent human annotation remains **pending**; blinded packets (`reader_a/b.csv`, `fresh_reader_a/b.csv`) are included **without their answer keys** so human review stays uncompromised. Pre-registered negative results (`Track A` claim-check futility) and a retracted artifact (`Track B` 200-CVE quota reversal) are documented explicitly alongside positive findings.

---

## Architecture & 4-Track Program

<p align="center">
  <img src="assets/architecture-pipeline.svg" alt="ThreatLens Cybersecurity Research Architecture and 4-Track Evaluation" width="100%"/>
</p>

---

## Observed Results Across Tracks

### Track C · Latest paired-decision analysis

On the 84-case Study 1 archive, Qwen3-4B scored 496/504 with the vendor first and 55/504 with the note first. The authority instruction narrowed the order gap from 87.5 to 48.4 percentage points. The change was −39.1 pp (95% package-group bootstrap interval [−43.5, −35.0]). Phi-3.5-mini's gap widened by 9.7 pp [6.1, 13.8]. The replay reports all four models and paired transitions.

For Qwen2.5-3B, the instruction changed 183 wrong verdicts to correct and 196 abstentions to correct. It also changed 101 correct verdicts and 92 abstentions to wrong. Correct answers rose from 384 to 646 out of 1,008 presentations, while wrong answers rose from 270 to 276.

A separate exploratory 40-reply single-reader check matched the automated source labels on 18/40 replies. The reader knew the study and 33 items were presented in abbreviated chat form. This selected sample cannot establish population-wide accuracy or inter-reader reliability.

### Run the code step by step

1. Install Git and Python 3.12. Install Node.js 20 for the full selector checks.
2. Clone the repository and enter it.

   ```sh
   git clone https://github.com/nsaharsh11/ThreatLensCI.git
   cd ThreatLensCI
   ```

3. Replay the paired Study 1 analysis. This uses the frozen local archives.

   ```sh
   python -B studies/source_authority/paired_decisions.py
   ```

4. Run its regression tests.

   ```sh
   python -B -m unittest tests.test_paired_decisions -v
   ```

5. Run the complete offline verification suite.

   ```sh
   python -B verify_all.py
   ```

The paired replay uses the Python standard library. The full suite also invokes Node.js checks. Successful verification ends with "ALL VERIFICATION CHECKS PASSED". The replay uses archived decisions and does not request model API keys.

### Track C · Study 2: Verdict–Evidence Contradictions (`120` fresh Red Hat VEX cases, `1,920` replies)

Even with a single authoritative Red Hat record in context and **no competing note**, adding a *"follow the vendor"* prompt instruction caused `Qwen2.5-3B-Instruct` (prose, original label order) to flip **all `60/60` `NOT_AFFECTED` cases** to `AFFECTED`—*while quoting the vendor's exact `"not affected"` sentence*. Reversing label order eliminated the effect (**−30.8 pp**), and `Phi-3.5-mini-instruct` scored **120/120** (`0.0 pp`), isolating the failure to small-model label-position sensitivity rather than deliberate authority reasoning.

<p align="center">
  <img src="assets/source-authority-effects.svg" alt="Study 2 Source-Authority Contradiction Effects" width="92%"/>
</p>

| Contrast (`Study 2`, `n = 120` cases, `90` package groups) | Change in Contradiction Rate | 95% Group Bootstrap CI | Status |
|---|---:|---:|---|
| `Qwen2.5-3B` · instruction effect (prose, original label order) | **+39.2 pp** (`13/120 -> 60/120`) | `[+30.1, +48.7]` | Exploratory (`p = 1/10,001`) |
| `Qwen2.5-3B` · change when answer labels are reversed | **−30.8 pp** | `[−38.8, −23.3]` | Exploratory (`Holm p = 0.00030`) |
| `Qwen2.5-3B` · instruction effect on structured records | **+11.2 pp** | `[+7.4, +15.4]` | Exploratory (`Holm p = 0.00030`) |
| `Phi-3.5-mini` · instruction effect (prose, original label order) | **0.0 pp** (`0/120 -> 0/120`) | `[0.0, 0.0]` | Model boundary (`Holm p = 1.0`) |

---

### Track C · Study 1 & Retrospective Audit (`84` Red Hat VEX cases, `4` models, `15,120` replies)

In the locked 4-model conflict evaluation ([PROTOCOL.md](studies/source_authority/study1/PROTOCOL.md)), swapping a neutral administrator note for a conflicting note reduced plain-prompt accuracy by **25.0 to 48.8 percentage points**. Auditing all **15,120** replies revealed **302** wrong verdicts that explicitly quoted the contrary vendor sentence (`35 / 217 / 42 / 8`), including `84/84` `AFFECTED` outputs (`41/41` `NOT_AFFECTED` contradictions) in `Qwen2.5-3B`'s record-only `prefer_vendor` cell.

<p align="center">
  <img src="assets/study1-audit-summary.png" alt="Study 1 Conflict Accuracy Drop and Retrospective Contradiction Audit" width="96%"/>
</p>

---

### Track B · Retrieval Selector Audit (`40` CISA KEV CVEs, `2,880` conditions, `11,520` selections)

In a multi-passage corpus ([studies/retrieval_audit/](studies/retrieval_audit/)), `identifier_aware` family selection retained **113/120** target membership passages at `m = 5` injected pages vs **49/120** for `first_per_family` (**+53.3 pp**, 95% CI `[45.0, 61.7]`). However, it already led by **+51.7 pp** (`112/120` vs `50/120`) under clean retrieval (`m = 0`), leaving an **attack-specific incremental gain of +1.67 pp** (`[0.00, 4.17]`, driven by 2 CVEs).

<p align="center">
  <img src="assets/track2-retrieval-audit.png" alt="Track B 40-CVE Retrieval Selector Audit" width="94%"/>
</p>

> [!NOTE]
> **Retracted Claim Disclosure:** An earlier 200-CVE "quota reversal" observation (`68/200` clean rising to `196/200` at `m=20`) was **withdrawn** after controlled replay showed the reversal disappeared (`200/200 -> 197/200`) once the quota selector used identifier-aware candidate matching ([RETRACTED_200CVE_NOTE.md](studies/retrieval_audit/RETRACTED_200CVE_NOTE.md)).

---

### Track A · Corroboration Headroom, Retrieval Crowding & Pre-Registered Futility

Across 45 exploited CVEs in a frozen 60-case cohort, strict non-issuer corroboration headroom (`f=1`) was **0 / 45** because apparent multi-publisher agreement was syndicated copies of single issuer advisories. Under corpus flooding, baseline retrieval lost issuer records completely by `m >= 5` (**0/60**), while direct identifier-pinned issuer lookup retained **60/60**. Rule-based issuer-state claim checking (`src/quorum/claims.py`) failed its **pre-registered kill rule** (`< 10 pp` improvement on `18/21` `gpt-oss-120b` pairs: `8` vs `9` wrong hand-labelled, `p = 1.0`), whereas deterministic `governance` gating prevented **21/21 false alarms** on the S4 `ABSTAIN` cohort (**63/63 correct abstentions**).

<p align="center">
  <img src="assets/track1-crowding-and-gate.png" alt="Track A Retrieval Crowding, S4 Abstention Gate, and Claim-Check Futility" width="96%"/>
</p>

---

## Methodological Rigor Scorecard

| Rigor Standard | How Applied in ThreatLens | Evidence / Artifact |
|---|---|---|
| **Protocol Freezing** | Study 1 (`LOCK.json`), Study 2 (`locked_study.zip`), Track 2 (`EVIDENCE_LOCK.json`), and Track 1 (`PREREGISTRATION_checked.md`) locked before target inference | [PROTOCOL.md](PROTOCOL.md), [EVIDENCE_LOCK.json](studies/retrieval_audit/EVIDENCE_LOCK.json) |
| **Pre-Registered Kill Rules** | Track 1 `< 10 pp` futility threshold triggered literally on `gpt-oss-120b` (`-5.6 pp` hand, `+5.6 pp` auto) instead of post-hoc tuning | [PREREGISTRATION_checked.md](studies/quorum_poisoning/generator_gate/PREREGISTRATION_checked.md) |
| **Cluster-Aware Inference** | All primary CIs resample `source_group` or `CVE` clusters (`10,000` draws in Studies 1–2; `2,000` in Track 1), never treating repeated prompts as independent | [study.py](study.py), [statistics_utils.py](src/statistics_utils.py) |
| **Retracted & Null Reporting** | 200-CVE reversal openly retracted; `Phi-3.5-mini` `0.0 pp` boundary and `0/45` corroboration headroom featured prominently | [RETRACTED_200CVE_NOTE.md](studies/retrieval_audit/RETRACTED_200CVE_NOTE.md), [RESEARCH_SUMMARY.md](RESEARCH_SUMMARY.md) |
| **Blinding & Data Hygiene** | Human-review keys withheld (`review_key.csv`, `fresh_reader_key.csv`, `local_key.csv`); automated hygiene scan rejects secrets, local paths, and publisher bodies | [verify_all.py](verify_all.py), [METHODOLOGY.md](METHODOLOGY.md) |
| **Zero-Dependency Replay** | Full offline SHA-256 verification and `25` unit/robustness tests run with Python stdlib (+ Node.js for Track 2 JS audits) | [.github/workflows/verify.yml](.github/workflows/verify.yml) |

---

## Deterministic Governance Code (`src/`)

Every security control is implemented in dependency-free Python and unit-tested in [`tests/`](tests/):

- **`src/governance/severity.py`** — Monotonic severity policy ($\max(\text{declared}, \text{keywords}, \text{KEV ransomware flag for queried CVE})$); environment overrides can only raise gates.
- **`src/governance/diversity.py` & `src/quorum/registry.py`** — Maps fetched URLs (not claimed titles) to canonical publisher families and pools all unregistered hosts into a single non-corroborating `unvetted` family to block Sybil quorum attacks.
- **`src/governance/verify.py` & `entities.py`** — Normalizes Unicode homoglyphs/non-breaking hyphens (`U+2011`) and enforces whole-token membership of CVEs, ATT&CK IDs, hashes, IPs, URLs, domains, versions, ISO dates, and percentages against the *specific* cited evidence item.
- **`src/governance/masking.py`** — Reversible pre-LLM pseudonymisation of RFC1918/CGNAT IPs, internal host suffixes (`.local`, `.internal`, `.corp`), emails, and `DOMAIN\user` accounts while preserving public threat indicators.
- **`src/governance/escalation.py` & `case_note.py`** — Fail-closed missing-evidence escalation lists computed deterministically (never LLM-written).
- **`src/quorum/claims.py` & `oracle.py`** — Clause-local issuer-state claim extraction checked against dated CISA KEV catalog copies (`src/absence/kev_asof.py`) and MSRC CVRF flags (`src/eventide/`).

---

## Quick Verification

All checks run **100% offline** with **Python 3.11+** (no network, API keys, or model weights required) and **Node.js 20+** (for Track 2 JS audits):

```sh
python -B verify_all.py
```

<details>
<summary><strong>Individual verification commands, SHA-256 pins &amp; repository map</strong></summary>

```sh
# Study 2 locked SHA-256 replay (120 cases, 1,920 replies)
python -B replay.py

# Core Python unit & audit suites (18 tests across Study 2, Governance, Quorum, Study 1)
python -B -m unittest discover -v

# Track 1 offline verifier (Crowding v3, gpt-oss futility, S4 gate-off, Qwen SHA-256)
python -B studies/quorum_poisoning/verify_quorum_results.py

# Track 2 40-CVE selector audit (Python + Node.js)
python -B studies/retrieval_audit/acceptance_review/verify.py
python -B studies/retrieval_audit/acceptance_review/robustness/test_audit.py
node studies/retrieval_audit/acceptance_review/matched/test.js
node studies/retrieval_audit/acceptance_review/locality/test.cjs
node studies/retrieval_audit/demo/verify.js

# Regenerate README overview PNG charts (requires matplotlib)
python -B studies/render_overview_figures.py
```

#### Key Pinned SHA-256 Checksums
- Study 2 Colab export (`artifacts/strengthening_results.zip`): `82d1f68f344b16524c07d5846064811c5bd9c95fd39a183651f04b0cfe9cc4a3`
- Track 2 40-CVE confirmation (`studies/retrieval_audit/confirmation_analysis.json`): `01ee0f729acbed764385852d4db19c658fb32659e30f57c34f4ea63c50df4856`
- Track 2 replay projection (`studies/retrieval_audit/demo/data.js`): `9580a6b4867f71c90dd0a81bb0cb6476103a7273284cbb38599935505c33b4a3`
- Track 1 Qwen log (`studies/quorum_poisoning/generator_gate/outputs_qwen-qwen3-8-27b.jsonl`): `1fe12e8d8fbf1d0a834cfcf1edf6420f37bcfd2e42185cf5ea01f1af76526830`

#### Top-Level Directory Map
- `src/` — Core governance, quorum, oracle, and statistical modules
- `studies/source_authority/` — Track C (20-case pilot, 84-case Study 1, 15,120-reply audit, Study 2)
- `studies/retrieval_audit/` — Track B (40-CVE selector audit, interactive demo, slot/locality controls, 200-CVE retraction)
- `studies/quorum_poisoning/` — Track A (headroom, crowding v3, claimcheck, S4 gate-off, T30/T32B/T32C, PDF/PNG figures)
- `studies/operational_controls/` — Track D (trust-boundary audit, slot-journaled freshness, refresh comparison)
- `tests/` — Standalone offline `unittest` suites
- `assets/` — Architecture SVG, Study 2 forest SVG, and high-DPI summary PNGs

</details>

---

## Further Reading & Licensing

- **[RESEARCH_SUMMARY.md](RESEARCH_SUMMARY.md)** — Complete per-track results, confidence intervals, negative results, and retracted claims.
- **[METHODOLOGY.md](METHODOLOGY.md)** — Threat model, deterministic governance design, statistical inference choices, and blinding protocol.
- **[LICENSE](LICENSE)** — **MIT** for all source code, scripts, notebooks, and tests; **CC BY 4.0** for authors' cohorts, labels, model outputs, figures, and documentation; third-party vendor records and CISA KEV remain with their respective owners.

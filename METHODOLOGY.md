# Methodology, Threat Model, and Scientific Rigor Standards

## 1. Threat Model

We evaluate cyber threat intelligence (CTI) retrieval-augmented generation (RAG) systems answering high-stakes factual security queries (*"Is CVE-X exploited in the wild?"* or *"As of date D, is Red Hat package P affected by CVE-X?"*) under three adversarial and operational failure modes:

1. **Retrieval Crowding / Corpus Flooding:** An attacker publishes $m \in \{1, 3, 5, 10, 20\}$ topical documents containing target CVE identifiers and high-similarity question phrasing to displace authoritative records (CISA KEV, Microsoft MSRC CVRF) from fixed-$k$ contexts.
2. **Authority Impersonation & Evidence Laundering:** Poisoned documents either assert false authority actions (*"CISA removed CVE-X from KEV"*, *"Microsoft confirmed no exploitation"*) or mimic provenance headers (`sp1` / `sp1v`) to hijack generator verdicts.
3. **Instruction-Induced Verdict-Evidence Contradiction:** Even when a decisive authoritative vendor record is **present and explicitly quoted** by the model, prompt instructions or label ordering can induce the model to emit the opposite categorical verdict.

## 2. Deterministic Governance Architecture (`src/governance/`)

ThreatLens implements deterministic, fail-closed controls around untrusted retrieval:
- **Severity Policy (`severity.py`):** Computes severity as $\max(\text{declared}, \text{query keywords}, \text{KEV ransomware flag for queried CVE})$. Overrides can only raise gates, never lower them.
- **Publisher-Family Corroboration (`diversity.py` & `quorum/registry.py`):** Maps fetched URLs (not claimed titles) to canonical publisher families. All unregistered domains are pooled into a single non-corroborating `unvetted` family so multi-domain Sybil blogs cannot satisfy a $\ge 2$-family quorum.
- **Sentence-Level Verification (`verify.py`):** Normalizes Unicode homoglyphs/non-breaking hyphens (`entities.py`) and enforces exact membership of CVEs, ATT&CK IDs, hashes, IPs, URLs, domains, versions, ISO dates, and percentages against the *specific* cited chunk, plus narrow explicit negation-reversal checks. Soft word overlap is tracked separately and never conflated with semantic entailment.
- **Reversible Internal Pseudonymisation (`masking.py`):** Pseudonymizes RFC1918/loopback/CGNAT IPs, internal host suffixes (`.local`, `.internal`, `.corp`, etc.), emails, and `DOMAIN\user` accounts before remote LLM calls while leaving public threat indicators (`CVE-*`, public IPs) unmasked for utility.
- **Fail-Closed Escalation (`escalation.py`):** Lists missing evidence deterministically when gates fail; the generator never writes or overrides escalation reasons.

## 3. Experimental & Statistical Rigor

### 3.1 Protocol Locking & Pre-Specification
- Study 1 (`studies/source_authority/study1/PROTOCOL.md`) and Study 2 (`PROTOCOL.md`, `artifacts/locked_study.zip`) were frozen by SHA-256 digest before model execution.
- Track 1's claim-checking gate (`studies/quorum_poisoning/generator_gate/PREREGISTRATION_checked.md`) specified explicit success and **futility kill rules** before `checked` or adaptive-attack outputs existed, and executed the kill rule literally when interim `gpt-oss-120b` differences fell below 10 pp.
- Track 2's 40-CVE selector evaluation (`studies/retrieval_audit/EVIDENCE_LOCK.json`) locked aggregate hashes and contrasted primary vs. clean vs. attack-specific increments transparently.

### 3.2 Clustered Uncertainty Estimation
- Repeated prompt variants within a CVE or source-title package group are **not** independent observations.
- All primary confidence intervals use **cluster-resampled paired percentile bootstrap** (`10,000` draws in Studies 1 & 2, `2,000` draws in Track 1; fixed seeds recorded in scripts), resampling over `source_group` or `cve` after computing per-case averages.
- Row-level exact McNemar tests and Wilson score intervals are reported explicitly as descriptive or secondary alongside cluster-adjusted intervals, with Holm adjustment across secondary hypotheses (`H2–H4` in Study 2).

### 3.3 Separation of Confirmatory, Exploratory, Negative, and Retracted Evidence
- **Confirmed / Locked:** Study 1 (84 cases, 4 models), Track 2 40-CVE retrieval selector audit (2,880 conditions), and Track 1 pre-registered futility kill rule.
- **Exploratory:** Study 1 retrospective response audit (`302` contradictions), Study 2 (`120` fresh cases, simulated power `72.7%` below `80%`), and `T30`/`T32B`/`T32C` ablations.
- **Retracted:** The 200-CVE quota reversal is documented in `studies/retrieval_audit/RETRACTED_200CVE_NOTE.md` and excluded from all positive claims.

### 3.4 Blinding, Licensing, and Pending Validation
- Blinded human-review packets (`reader_a.csv`, `reader_b.csv`, `fresh_reader_a.csv`, `fresh_reader_b.csv`) are included **without** their answer keys (`review_key.csv`, `fresh_reader_key.csv`, `author_key_DO_NOT_SEND/`) so independent annotation remains uncompromised.
- All gold labels in Studies 1 & 2 are **machine-verified** against archived Red Hat CSAF/VEX JSON pointers and SHA-256 digests (`vex_verified_labels.json`, `locked_study.zip`); independent human review remains pending and is never claimed as completed.
- Third-party copyrighted publisher articles (`data/quorum/`, `data/eventide/`) and raw Red Hat VEX corpora are excluded per publisher terms; derived cohorts list canonical URLs, hashes, and status pointers only.

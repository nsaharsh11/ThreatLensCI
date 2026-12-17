# ThreatLens Architecture

<p align="center">
  <img src="assets/architecture-pipeline.svg" alt="ThreatLens Cybersecurity Research Architecture" width="100%"/>
</p>

## System & Research Design

ThreatLens separates **deterministic security controls** (`src/`) from **offline-verifiable empirical evaluations** (`studies/`):

### 1. Deterministic Governance Pipeline (`src/governance/` & `src/quorum/`)
1. **Severity Policy (`src/governance/severity.py`):** Computes query severity monotonically as $\max(\text{declared}, \text{incident keywords}, \text{CISA KEV ransomware flag for queried CVE})$. Overrides can only raise thresholds.
2. **Retrieval & Family Quorum (`src/governance/diversity.py`, `src/quorum/registry.py`):** Binds publisher identity strictly from fetched URLs rather than claimed titles, pooling all unregistered domains into one non-corroborating `unvetted` family so Sybil domains cannot forge multi-source quorum.
3. **Issuer-State Oracle & Claims (`src/quorum/oracle.py`, `src/quorum/claims.py`, `src/absence/kev_asof.py`):** Verifies dated CISA KEV catalog membership and MSRC exploitation flags against archived snapshots without extrapolating beyond observation boundaries.
4. **Reversible Pre-LLM Masking (`src/governance/masking.py`):** Pseudonymizes internal IPv4 ranges (RFC1918/loopback/CGNAT), internal host suffixes (`.local`, `.internal`, `.corp`), emails, and `DOMAIN\user` accounts while preserving public threat indicators (`CVE-*`, public IPs).
5. **Post-Generation Verification & Escalation (`src/governance/verify.py`, `entities.py`, `escalation.py`):** Normalizes Unicode homoglyphs/non-breaking hyphens (`U+2011`), verifies entity and numeric literal grounding per cited chunk, and emits deterministic fail-closed escalation lists.

### 2. Four Empirical Tracks (`studies/`)
| Track | Directory | Scale | Core Question & Finding |
|---|---|---|---|
| **Track A** | [`studies/quorum_poisoning/`](studies/quorum_poisoning/) | `60` cases + `21` ABSTAIN cases | Corroboration headroom (`0/45`), retrieval crowding (`0/60` baseline vs `60/60` issuer), pre-registered claim-check futility (`8` vs `9` wrong), S4 gate-off (`21/21` false alarms vs `0/63` gated) |
| **Track B** | [`studies/retrieval_audit/`](studies/retrieval_audit/) | `40` CVEs, `2,880` conditions | Selector retention (`+53.3 pp` attacked vs `+51.7 pp` clean; `+1.67 pp` attack-specific increment) & retracted 200-CVE reversal |
| **Track C** | [`studies/source_authority/`](studies/source_authority/) | `84` + `120` VEX cases, `17,040` replies | Source-authority conflict drops (`25.0–48.8 pp`), `302` quote–verdict contradictions, exploratory Study 2 (`+39.2 pp [30.1, 48.7]`) |
| **Track D** | [`studies/operational_controls/`](studies/operational_controls/) | `12` trust controls, `4` live slots | Trust-boundary verification (`12/12`), slot-journaled HTTP receipts (`4/4`), recorded-trace refresh comparison |

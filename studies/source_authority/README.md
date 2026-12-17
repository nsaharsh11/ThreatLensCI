# Track C: Source-Authority Conflict & Verdict-Evidence Contradictions

This track examines model verdict behavior when authoritative Red Hat CSAF/VEX records are **present in the prompt** alongside conflicting notes or source-authority instructions.

## Structure

- **`pilot/`** — 20-case Colab headroom pilot (`RESULTS.md`, `build.py`, `units.jsonl`): established that `vendor_filter` leaves 0 pp (`Qwen3-4B`) and ~6 pp (`Qwen2.5-3B`) headroom under a 15 pp bar, shifting the study from method development to behavior measurement.
- **`study1/`** — Locked 84-case, 4-model, 15,120-reply conflict study (`PROTOCOL.md`, `RESULTS.md`, `LOCK.json`, `confirm_results_colab.json`, `confirm_results_kaggle_from_pdf.json`, `vex_verified_labels.json`, `source_groups.json`, `build.py`).
  - Conflicting administrator notes cut plain-prompt accuracy by **45.3 / 48.8 / 25.0 / 37.8 pp** (`Qwen3-4B`, `Qwen2.5-3B`, `Qwen2.5-7B`, `Phi-3.5-mini`).
  - `vendor_filter` outperformed `prefer_vendor` by **24.2 / 26.4 / 5.5 / 32.5 pp**.
  - On `Qwen2.5-3B`, `prefer_vendor` degraded record-only accuracy by **39.3 pp** `[26.6, 50.6]`.
- **`audit/`** — Retrospective audit of all 15,120 Study 1 replies (`AUDIT_REPORT.md`, `audit.py`, `audit_summary.json`, `condition_table.csv`, `failure_taxonomy.csv`, `figures.py`, 4 PDF figures, and blinded reader packets `reader_a.csv`/`reader_b.csv` & `fresh_reader_a.csv`/`fresh_reader_b.csv`).
  - Identified **302** wrong verdicts quoting the contrary vendor sentence (`35 / 217 / 42 / 8`).
  - Discovered the `Qwen2.5-3B` record-only `prefer_vendor` anomaly: **84/84** `AFFECTED` answers, failing **41/41** `NOT_AFFECTED` cases while quoting `"not affected"`.
- **`study2/`** — 120-case exploratory fresh replication (`FRESH_RESULTS.md`, `MANUSCRIPT.md`, `revisions.json`, `verify_fresh.py`; frozen bundle & replay at repo root `replay.py`, `study.py`, `PROTOCOL.md`, `artifacts/`).
  - `Qwen2.5-3B` (prose, original label order): contradictory wrong verdicts rose **13/120 -> 60/120** (**+39.2 pp**, 95% CI `[30.1, 48.7]`, `p = 1/10,001`).
  - Reversing answer-label order eliminated the instruction effect (**−30.8 pp**, `[-38.8, -23.3]`).
  - Structured record format still showed an instruction increase (**+11.2 pp**, `[7.4, 15.4]`).
  - `Phi-3.5-mini` scored **120/120** correct (`0.0 pp` effect) in prose original order.

> **Blinding Notice:** `review_key.csv` and `fresh_reader_key.csv` are intentionally omitted from this repository so the blinded reader packets remain uncompromised pending human review.

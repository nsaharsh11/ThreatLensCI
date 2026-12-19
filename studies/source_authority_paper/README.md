# Source-authority analysis code and derived results

This directory collects source-authority analysis scripts and derived results. For a replay that runs directly from the repository root, use the frozen Study 1 and Study 2 archives.

```sh
python -B studies/source_authority/paired_decisions.py
python -B replay.py
```

The additional scripts preserve their original research layout. They reference companion directories such as `research/verdicts_v4/`, `research/tmlr_strengthening_v3/results/`, and `paper/tmlr_final/analysis/`. Recreating all analyses requires those inputs and layout or corresponding path adjustments. The checked-in Study 2 archive is `artifacts/strengthening_results.zip`.

The upload contains the diagnostic counts and aggregate reader agreement. Reply excerpts from the diagnostic export, individual ratings, and the reader answer key stay private while the independent reader check is pending.

## Where each result comes from

| Paper item | Files |
|---|---|
| Study 1 cases, prompts and replies | `studies/source_authority/study1/` (already in this repository) |
| Tables 2 and 3, Section 4.3 contrasts | `verdicts_v4/reproduce.py`, `verdicts_v4/archive.py`, `verdicts_v4/reports/verified/` |
| Table 4 and Section 4.4 (paired transitions) | `studies/source_authority/paired_decisions.py`; `verdicts_v4/order_review/results.json` (`transitions`) |
| Table 5 and Figure 2 (what wrong answers quoted) | `figures/diagnostics.py`, `figures/diagnostics.json` |
| Table 6 and Figure 3 (passage order, seed 20261219) | `verdicts_v4/order_review/replay.py`, `verdicts_v4/order_review/results.json` |
| Table 7 (Section 4.7, conflict versus neutral) | `verdicts_v4/study3/archived_control.py`, `verdicts_v4/study3/archived_control.json` |
| Table 8 (competing-note wording) | `verdicts_v4/study3/retrospective.py`, `verdicts_v4/study3/RETROSPECTIVE.md` |
| Study 2, Tables 9 and 10, Figure 4 | `artifacts/strengthening_results.zip`, `artifacts/condition_table.csv` (already in this repository) |
| Section 5.3 incomplete-identifier screen | `verdicts_v4/order_review/results.json` (`study1_endings`, `study2_endings`) |
| Table 11 (answer-order agreement) | `verdicts_v4/study3/retrospective.py`, `verdicts_v4/study3/RETROSPECTIVE.md` |
| Appendix C (four-case vendor-mention pilot) | `verdicts_v4/study3/` (`pilot.py`, `runner.py`, `REPORT.md`, `run/summary.json`) |
| Appendix D (additional models) | `verdicts_v4/extension_dec18/` (`results.json`, `replay.py`) |
| Appendix E (single-reader check) | `verdicts_v4/audit_40/` (`audit.py`, `report.py`, `report.md`) |
| Figures | `figures/make_figures_tmlr.py` (journal-style serif), `figures/make_figures_sn.py` (sans-serif) |

Offline replay commands above use frozen archives. The optional hosted-model scripts in `extension_dec18/` and `study3/runner.py` read an API key from a local `.env` file. No key is stored here.

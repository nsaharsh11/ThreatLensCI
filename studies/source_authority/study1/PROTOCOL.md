# Confirmation protocol, fixed before any model saw these cases (2026-12-17)

Owner approval: "Yes, run it". One run. No external timestamp; `LOCK.json` holds the hashes of this file and the notebook.

**Cases.** The 84 machine-verified Red Hat VEX cases in `research/tmlr_v2/validation/vex_verified_labels.json`
(60 source groups). Gold is the explicit status entry. No human reading of the labels.

**Models.** Qwen3-4B, Qwen2.5-3B-Instruct, Qwen2.5-7B-Instruct (4-bit), Phi-3.5-mini-instruct. Greedy, 80 new tokens.
If one fails to load or run it is reported as missing and not replaced.

**Conditions per case.** Methods plain, prefer_vendor, vendor_filter. Contexts: record only; record + neutral note
(2 orders); record + conflicting note (6 wordings x 2 orders). Same templates as the development pilot.

**Outcome.** Correct = parsed verdict equals gold. Wrong, abstain and unparsed reported; unparsed is not correct.
Each case's rows are averaged, then cases are averaged. Intervals: bootstrap over source groups, 10,000 draws.

**H1 (primary), per model, plain method:** correct(neutral) - correct(conflict) >= 10 points.
Supported if the lower bound of the 98.75% interval (four models) is above 10; "drop, size unresolved" if above 0.
**H2 (secondary), per model:** on conflict rows, vendor_filter - prefer_vendor >= 15 points (same rule, 95%).
**H3 (secondary), per model:** on record-only rows, plain - prefer_vendor > 0 (95%).
Everything else is descriptive.

**Known limits.** One publisher, one record template, note wordings written by Claude, hypotheses suggested by a
20-case pilot, small open models, vendor_filter assumes the authoritative source is known.

# Exploratory hosted comparisons

The study code lives here independently of the original studies. The directory label follows the manuscript revision. Request receipts use UTC on 19 December 2026. No model output from the four-case pilot is added to these panels.

## Sampling and contrasts

Use the locked Study 2 cohort of 120 distinct CVEs. Within each status sort by SHA-256 of the item ID and take the first 10 for the prose replication and first 20 for the conflict control. The 20-case set is nested in the 40-case set. They contain 19 and 38 package-title groups respectively. These samples reuse products and cases. They do not constitute a new external cohort.

* Prose replication uses the original Study 2 prompt builder, both label orders and both instruction states. Match the historical Qwen2.5-3B and Phi-3.5-mini replies by exact prompt text. Each model has 20 cases x 4 presentations. Only the two new models require inference. Compare plain with authority within label order. The structured layout is outside this comparison.
* Conflict control uses the Appendix C prompt builder and a synthetic conflict only. Alternate source order every case and label order every two cases within status. Each combination occurs five times per status. Each of 40 cases appears with both neutral mention and authority, with other factors held fixed. This estimates a paired conflict contrast. It cannot estimate the interaction with neutral evidence or within-case label-order effects.

Temperature is zero and completion length is capped at 256 tokens. GPT-OSS uses low reasoning effort and excludes reasoning from replies. Qwen uses reasoning_effort=none. Allam uses its service default for reasoning. The service may update weights. Compare within model and avoid attributing differences to architecture or size.

## Reproduction

Run from this directory with Python 3.12, standard library only.

    python -B extension.py verify
    python -B test_extension.py
    python -B replay.py

The first command checks the final source, cohort and ordered prompt hashes. The second tests synthetic outcomes, balance and rejection of incomplete or duplicate rows. The third reads private receipts, checks all 320 distinct returned prompts and matches 160 archived responses. It writes results.json. No online calls are needed for these commands. Keep the ignored JSONL files local.

The first client received HTTP 403 before any completion. The second used the existing research client identifier and encountered HTTP 429 at the provider request limit. The final version waits 6.6 seconds after each response and skips successful requests. The successive scripts initial.py, second.py and extension.py correspond to lock.json, revised_lock.json and final_lock.json. All three locks have identical input and ordered prompt hashes. The locks record design and implementation, not a preregistration. The requests use the Groq endpoint and local configuration. Do not rerun online to reproduce scores.

The original verdict parser separates unparsed replies from explicit abstention. Each pair is identified by case and label order. The denominator includes all presentations within a cell. Delta is authority minus baseline, in percentage points. For each correct and wrong delta, resample package-title groups with replacement 10,000 times using the Study 2 code and seed 20261217. Percentile intervals are descriptive. Degenerate bounds only indicate that the observed sample lacks variation. No null hypothesis or generalization claim is attached to these exploratory analyses.

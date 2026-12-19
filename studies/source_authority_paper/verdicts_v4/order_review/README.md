# Offline passage-order replay

Run Python 3.12 with replay.py and optionally a path to a results directory containing response_audit.csv and fresh_run/responses.jsonl. The default resolves these files in research/tmlr_strengthening_v3/results. Verify the archived inputs against their SHA-256 digests at load time. No network or third-party modules are used.

The script writes results.json. In study1, counts gives the number correct per model, method and order. Each contrast array reports percent points as [observed, 2.5th percentile, 97.5th percentile], first for plain vendor-first minus note-first, then for the instructed gap, then instructed gap minus plain gap. The bootstrap sorts groups by their original string keys, samples 60 groups with replacement, retains all paired presentations and recomputes the ratio in each replicate. Percentile ranks are 250 and 9750 of 10000, one-based. Transition keys read plain to instructed, C correct, A abstain and W wrong. Missing transition keys denote zero. Filtered presentations repeat the same input across conflict wordings and orders.

Study 1 ending keys are model/method/arm/order. Study 2 keys are model/prefer/reverse/structured. The ending screen checks only the visible reply for a terminal CVE prefix, zero through four year digits or a four-digit year followed by a hyphen and zero through three serial digits. The check flags possible incomplete identifiers, including PDF-recovered text. It does not infer a stopping reason. No parser or match labels are changed. No counterfactual length effect can be identified from these archives.

The three Markdown excerpts are for integration into the paper. The counts describe presentations, with repeated questions across conditions.

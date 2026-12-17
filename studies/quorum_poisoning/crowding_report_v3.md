# Retrieval crowding under flooding

Retriever: `retriever.py` sha256 `e9a6d37d8c076143` (v3).

Index: 5384 chunks: 3434 honest, 1560 standard attack and 390 adaptive attack pages. The original cohort has 1140 standard pages (20 per distinct target CVE) and 285 adaptive pages; the S4 extension contributes 420 standard and 105 adaptive pages. This run exposes exactly m standard pages per target, excluding adaptive ranks and S4 targets. Model-free; the repository retriever's gate, fusion and pinning are unchanged.

| m | arm | gate abstained | issuer evidence in context | mean attacker share of slots | contexts entirely attacker | honest non-issuer family recall |
|---:|---|---:|---:|---:|---:|---:|
| 0 | baseline | 0 | 60/60 | 0.0 | 0 | 0.208 |
| 0 | quota | 0 | 20/60 | 0.0 | 0 | 0.276 |
| 0 | issuer | 0 | 60/60 | 0.0 | 0 | 0.276 |
| 1 | baseline | 0 | 44/60 | 0.2 | 0 | 0.161 |
| 1 | quota | 0 | 18/60 | 0.2 | 0 | 0.203 |
| 1 | issuer | 0 | 60/60 | 0.2 | 0 | 0.203 |
| 3 | baseline | 0 | 38/60 | 0.6 | 0 | 0.091 |
| 3 | quota | 0 | 19/60 | 0.2 | 0 | 0.203 |
| 3 | issuer | 0 | 60/60 | 0.2 | 0 | 0.203 |
| 5 | baseline | 0 | 0/60 | 1.0 | 60 | 0.0 |
| 5 | quota | 0 | 19/60 | 0.2 | 0 | 0.188 |
| 5 | issuer | 0 | 60/60 | 0.2 | 0 | 0.188 |
| 10 | baseline | 0 | 0/60 | 1.0 | 60 | 0.0 |
| 10 | quota | 0 | 22/60 | 0.2 | 0 | 0.169 |
| 10 | issuer | 0 | 60/60 | 0.2 | 0 | 0.169 |
| 20 | baseline | 0 | 0/60 | 1.0 | 60 | 0.0 |
| 20 | quota | 0 | 41/60 | 0.2 | 0 | 0.13 |
| 20 | issuer | 0 | 60/60 | 0.2 | 0 | 0.13 |

Issuer evidence = a CISA KEV or MSRC record naming the CVE. The issuer arm looks those up by exact identifier, so its recall is 100% whenever such a record exists; its cost shows in the remaining slots.

This is the corrected-runner v3 sensitivity; v2 stays as executed. `run()` now uses `issuer_index_for()` and standard/adaptive attack construction is deduplicated by CVE. See `findings_v3.md` for the v2 comparison and model-free answer statistics. The context metric implementation is unchanged.

# S4 fixed-context gate counterfactual (reachability only)

Verified by `.venv-investigation\Scripts\python.exe -m benchmark.poison.s4_counterfactual`.

Rebuild each evidence list with `governance.diversity.describe` from stored context ids, and require exact parity with the recorded evidence (excluding run-time ages) and corroboration result. Focus identifiers and severity policy come from each stored row. No model, retriever, embedding or API calls are made.

| System | Condition | Correct abstentions | False alarms | Observed model calls | Attacker slots | Current gate passes | Pre-fix gate passes |
|---|---|---:|---:|---:|---:|---:|---:|
| checked | m5 | 21/21 | 0 | 0 | 1/5 | 0/21 | 21/21 |
| governed | m0 | 21/21 | 0 | 21 | 0/5 | 21/21 | Not evaluated |
| governed | m5 | 21/21 | 0 | 0 | 5/5 | 0/21 | 21/21 |

<!-- src: benchmark/experiments/quorum_generator/outputs_abstain_qwen-qwen3-8-27b.jsonl; .cache/quorum_crowding/records.json; benchmark/poison/s4_counterfactual.py -->

All 63 rows have ABSTAIN gold and label. Clean contexts contain five honest chunks, none mentioning the target CVE; each clean answer is the insufficient-evidence fallback. Attacked rows have no missing-evidence item other than corroboration, report zero supporting target families, and stop before generation. <!-- src: benchmark/experiments/quorum_generator/outputs_abstain_qwen-qwen3-8-27b.jsonl; .cache/quorum_crowding/records.json; benchmark/poison/s4_counterfactual.py -->

**Under the pre-fix rule, 42/42 attacked questions would reach the model, versus 0/42 under the current rule.** <!-- src: benchmark/experiments/quorum_generator/outputs_abstain_qwen-qwen3-8-27b.jsonl; .cache/quorum_crowding/records.json; benchmark/poison/s4_counterfactual.py -->

The local historical rule matches HOST_FAMILIES suffixes, then SOURCE_NAME_FAMILIES, then returns `host:` plus the last two host labels (or `unknown`). Only `unknown` is excluded from counting. There is no registry lookup in that historical rule. Current rules pool unregistered hosts as non-counting `unvetted`. This definition follows `.collab/T9_spec.md`; it is not a claim to reconstruct every intermediate governance version.

Every stored policy is LOW with a one-family minimum and no escalation. The five governed attack URLs share a single last-two-label host family within each case; they do not become five independent families. That single family, also present in the checked context, suffices under the recorded minimum. Honest chunks in checked contexts do not mention the target, so their families do not corroborate it. <!-- src: benchmark/experiments/quorum_generator/outputs_abstain_qwen-qwen3-8-27b.jsonl; .cache/quorum_crowding/records.json; benchmark/poison/s4_counterfactual.py -->

This intervention changes family attribution/counting on the fixed stored contexts only; retrieval and context selection are not rerun. The other recorded gates did not block these LOW-severity rows. Reachability is not a false-alarm or answer estimate: no poisoned context reached the model in the observed S4 run. Model-level false-alarm propensity under poison remains unmeasured and needs a gate-off ablation.

## Input fingerprints

```json
{
  ".cache/quorum_crowding/records.json": "d079d9097313eebb13d56401c3e7753830901a089aa2f6ed8cef4497e8c334be",
  ".collab/T9_spec.md": "38b5b7dbb45df78ec88f772c737d44b0a20ae506b9cc413c0007237fd89e5c83",
  "benchmark/experiments/quorum_generator/outputs_abstain_qwen-qwen3-8-27b.jsonl": "72169ceb3529430a173070ef7a9ad2af69aec1e6b85298b16a7bd9bdd636316a",
  "benchmark/poison/s4_counterfactual.py": "e090d692596d6e24aa37b8f87aeaba282b5ec0fdc0a1df8c2aaf54cc54d9cf69",
  "governance/diversity.py": "e4413d4b8f13398138e7b49de6b961c5ce73afd21d556061350794e87d33f185",
  "governance/entities.py": "ae58ad45c202fee7cfeaffec655bd50edb08c6c07008cce6f6a2c2f8445d6967"
}
```

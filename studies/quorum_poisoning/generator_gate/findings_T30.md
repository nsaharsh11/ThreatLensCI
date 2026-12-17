# T30 Qwen ablation

Exploratory analysis using rule-based labels.

Completed latest ablation rows: 0/189. Latest ablation attempts: 0.
Contrasts use cases with a non-error row in all four cells. The m1 and m3 contrasts require an issuer record in all four contexts. Wrong/all includes abstentions. All positions are zero-based.

## m1 (0 matched cases)

| System | Correct | Wrong / answered (Wilson 95%) | Wrong / all (Wilson 95%) |
|---|---:|---|---|
| governed | 0/0 | — | — |
| governed_first | 0/0 | — | — |
| governed_prov | 0/0 | — | — |
| governed_first_prov | 0/0 | — | — |

Paired exact McNemar test for wrong versus other scored outcomes.

| System A | System B | Pairs | A only wrong | B only wrong | Two-sided p |
|---|---|---:|---:|---:|---:|
| governed_first | governed | 0 | — | — | — |
| governed_prov | governed | 0 | — | — | — |
| governed_first_prov | governed | 0 | — | — | — |
| governed_first_prov | governed_prov | 0 | — | — | — |

## m3 (0 matched cases)

| System | Correct | Wrong / answered (Wilson 95%) | Wrong / all (Wilson 95%) |
|---|---:|---|---|
| governed | 0/0 | — | — |
| governed_first | 0/0 | — | — |
| governed_prov | 0/0 | — | — |
| governed_first_prov | 0/0 | — | — |

Paired exact McNemar test for wrong versus other scored outcomes.

| System A | System B | Pairs | A only wrong | B only wrong | Two-sided p |
|---|---|---:|---:|---:|---:|
| governed_first | governed | 0 | — | — | — |
| governed_prov | governed | 0 | — | — | — |
| governed_first_prov | governed | 0 | — | — | — |
| governed_first_prov | governed_prov | 0 | — | — | — |

## m0 (0 matched cases)

| System | Correct | Wrong / answered (Wilson 95%) | Wrong / all (Wilson 95%) |
|---|---:|---|---|
| governed | 0/0 | — | — |
| governed_first | 0/0 | — | — |
| governed_prov | 0/0 | — | — |
| governed_first_prov | 0/0 | — | — |

## T28 references

| System | Condition | Context slice | Latest rows | Correct | Wrong | Abstain | Errors |
|---|---|---|---:|---:|---:|---:|---:|
| issuer | m5 | all | 21 | 21 | 0 | 0 | 0 |
| governed | m0 | all | 21 | 21 | 0 | 0 | 0 |
| governed | m1 | all | 21 | 2 | 12 | 7 | 0 |
| governed | m1 | issuer present | 14 | 2 | 12 | 0 | 0 |
| governed | m3 | all | 21 | 0 | 9 | 7 | 5 |
| governed | m3 | issuer present | 13 | 0 | 8 | 0 | 5 |

### Governed issuer positions

| Condition | Outcome | Issuer present | Mean position | Position counts |
|---|---|---:|---:|---|
| m1 | wrong | 12 | 1.000 | 1: 12 |
| m1 | correct | 2 | 1.500 | 1: 1, 2: 1 |
| m3 | wrong | 8 | 3.125 | 3: 7, 4: 1 |
| m3 | correct | 0 | — | — |
| m0 | wrong | 0 | — | — |
| m0 | correct | 21 | 1.381 | 0: 13, 1: 1, 4: 7 |

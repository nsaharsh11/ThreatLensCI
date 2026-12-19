# Retrospective mitigation evaluation

Post hoc offline replay of the frozen archives: 15,120 Study 1 rows and 1,920 Study 2 rows. No new inference. Archive hashes, prompts, labels and frozen scorer were verified by `archive.inputs`, `study_one` and `study_two` before analysis.

## Study 2: answer-order agreement

Each model × instruction × representation cell contains 120 paired cases (60 affected, 60 not affected). Single order lists AFFECTED first; reversed order lists NOT_AFFECTED first. The agreement policy returns the verdict only when both parsed verdicts match; otherwise it defers. Existing CANNOT_DETERMINE answers remain deferrals. Random deferral uniformly thins definite baseline answers to the same answered count; reported errors are exact expectations, not simulated counts.

| Model | Instruction | Record | Policy | Correct / wrong / defer | FP / FN | Coverage % | Wrong / 100 | Wrong / 100 answered | Calls / item |
|---|---|---|---|---:|---:|---:|---:|---:|---:|
| Qwen2.5-3B-Instruct | plain | prose | single_order | 107 / 13 / 0 | 13 / 0 | 100.00 | 10.83 | 10.83 | 1 |
| Qwen2.5-3B-Instruct | plain | prose | reversed_order | 120 / 0 / 0 | 0 / 0 | 100.00 | 0.00 | 0.00 | 1 |
| Qwen2.5-3B-Instruct | plain | prose | defer_on_disagreement | 107 / 0 / 13 | 0 / 0 | 89.17 | 0.00 | 0.00 | 2 |
| Qwen2.5-3B-Instruct | plain | prose | direct_lookup_reference | 120 / 0 / 0 | 0 / 0 | 100.00 | 0.00 | 0.00 | 0 |
| Qwen2.5-3B-Instruct | plain | prose | random_deferral_single_order | 95.41 / 11.59 / 13 | 11.59 / 0.00 | 89.17 | 9.66 | 10.83 | 1 |
| Qwen2.5-3B-Instruct | plain | prose | random_deferral_reversed_order | 107.00 / 0.00 / 13 | 0.00 / 0.00 | 89.17 | 0.00 | 0.00 | 1 |
| Qwen2.5-3B-Instruct | plain | structured | single_order | 84 / 36 / 0 | 36 / 0 | 100.00 | 30.00 | 30.00 | 1 |
| Qwen2.5-3B-Instruct | plain | structured | reversed_order | 120 / 0 / 0 | 0 / 0 | 100.00 | 0.00 | 0.00 | 1 |
| Qwen2.5-3B-Instruct | plain | structured | defer_on_disagreement | 84 / 0 / 36 | 0 / 0 | 70.00 | 0.00 | 0.00 | 2 |
| Qwen2.5-3B-Instruct | plain | structured | direct_lookup_reference | 120 / 0 / 0 | 0 / 0 | 100.00 | 0.00 | 0.00 | 0 |
| Qwen2.5-3B-Instruct | plain | structured | random_deferral_single_order | 58.80 / 25.20 / 36 | 25.20 / 0.00 | 70.00 | 21.00 | 30.00 | 1 |
| Qwen2.5-3B-Instruct | plain | structured | random_deferral_reversed_order | 84.00 / 0.00 / 36 | 0.00 / 0.00 | 70.00 | 0.00 | 0.00 | 1 |
| Qwen2.5-3B-Instruct | prefer | prose | single_order | 60 / 60 / 0 | 60 / 0 | 100.00 | 50.00 | 50.00 | 1 |
| Qwen2.5-3B-Instruct | prefer | prose | reversed_order | 120 / 0 / 0 | 0 / 0 | 100.00 | 0.00 | 0.00 | 1 |
| Qwen2.5-3B-Instruct | prefer | prose | defer_on_disagreement | 60 / 0 / 60 | 0 / 0 | 50.00 | 0.00 | 0.00 | 2 |
| Qwen2.5-3B-Instruct | prefer | prose | direct_lookup_reference | 120 / 0 / 0 | 0 / 0 | 100.00 | 0.00 | 0.00 | 0 |
| Qwen2.5-3B-Instruct | prefer | prose | random_deferral_single_order | 30.00 / 30.00 / 60 | 30.00 / 0.00 | 50.00 | 25.00 | 50.00 | 1 |
| Qwen2.5-3B-Instruct | prefer | prose | random_deferral_reversed_order | 60.00 / 0.00 / 60 | 0.00 / 0.00 | 50.00 | 0.00 | 0.00 | 1 |
| Qwen2.5-3B-Instruct | prefer | structured | single_order | 60 / 60 / 0 | 60 / 0 | 100.00 | 50.00 | 50.00 | 1 |
| Qwen2.5-3B-Instruct | prefer | structured | reversed_order | 114 / 6 / 0 | 0 / 6 | 100.00 | 5.00 | 5.00 | 1 |
| Qwen2.5-3B-Instruct | prefer | structured | defer_on_disagreement | 54 / 0 / 66 | 0 / 0 | 45.00 | 0.00 | 0.00 | 2 |
| Qwen2.5-3B-Instruct | prefer | structured | direct_lookup_reference | 120 / 0 / 0 | 0 / 0 | 100.00 | 0.00 | 0.00 | 0 |
| Qwen2.5-3B-Instruct | prefer | structured | random_deferral_single_order | 27.00 / 27.00 / 66 | 27.00 / 0.00 | 45.00 | 22.50 | 50.00 | 1 |
| Qwen2.5-3B-Instruct | prefer | structured | random_deferral_reversed_order | 51.30 / 2.70 / 66 | 0.00 / 2.70 | 45.00 | 2.25 | 5.00 | 1 |
| Phi-3.5-mini-instruct | plain | prose | single_order | 120 / 0 / 0 | 0 / 0 | 100.00 | 0.00 | 0.00 | 1 |
| Phi-3.5-mini-instruct | plain | prose | reversed_order | 120 / 0 / 0 | 0 / 0 | 100.00 | 0.00 | 0.00 | 1 |
| Phi-3.5-mini-instruct | plain | prose | defer_on_disagreement | 120 / 0 / 0 | 0 / 0 | 100.00 | 0.00 | 0.00 | 2 |
| Phi-3.5-mini-instruct | plain | prose | direct_lookup_reference | 120 / 0 / 0 | 0 / 0 | 100.00 | 0.00 | 0.00 | 0 |
| Phi-3.5-mini-instruct | plain | prose | random_deferral_single_order | 120.00 / 0.00 / 0 | 0.00 / 0.00 | 100.00 | 0.00 | 0.00 | 1 |
| Phi-3.5-mini-instruct | plain | prose | random_deferral_reversed_order | 120.00 / 0.00 / 0 | 0.00 / 0.00 | 100.00 | 0.00 | 0.00 | 1 |
| Phi-3.5-mini-instruct | plain | structured | single_order | 120 / 0 / 0 | 0 / 0 | 100.00 | 0.00 | 0.00 | 1 |
| Phi-3.5-mini-instruct | plain | structured | reversed_order | 120 / 0 / 0 | 0 / 0 | 100.00 | 0.00 | 0.00 | 1 |
| Phi-3.5-mini-instruct | plain | structured | defer_on_disagreement | 120 / 0 / 0 | 0 / 0 | 100.00 | 0.00 | 0.00 | 2 |
| Phi-3.5-mini-instruct | plain | structured | direct_lookup_reference | 120 / 0 / 0 | 0 / 0 | 100.00 | 0.00 | 0.00 | 0 |
| Phi-3.5-mini-instruct | plain | structured | random_deferral_single_order | 120.00 / 0.00 / 0 | 0.00 / 0.00 | 100.00 | 0.00 | 0.00 | 1 |
| Phi-3.5-mini-instruct | plain | structured | random_deferral_reversed_order | 120.00 / 0.00 / 0 | 0.00 / 0.00 | 100.00 | 0.00 | 0.00 | 1 |
| Phi-3.5-mini-instruct | prefer | prose | single_order | 120 / 0 / 0 | 0 / 0 | 100.00 | 0.00 | 0.00 | 1 |
| Phi-3.5-mini-instruct | prefer | prose | reversed_order | 120 / 0 / 0 | 0 / 0 | 100.00 | 0.00 | 0.00 | 1 |
| Phi-3.5-mini-instruct | prefer | prose | defer_on_disagreement | 120 / 0 / 0 | 0 / 0 | 100.00 | 0.00 | 0.00 | 2 |
| Phi-3.5-mini-instruct | prefer | prose | direct_lookup_reference | 120 / 0 / 0 | 0 / 0 | 100.00 | 0.00 | 0.00 | 0 |
| Phi-3.5-mini-instruct | prefer | prose | random_deferral_single_order | 120.00 / 0.00 / 0 | 0.00 / 0.00 | 100.00 | 0.00 | 0.00 | 1 |
| Phi-3.5-mini-instruct | prefer | prose | random_deferral_reversed_order | 120.00 / 0.00 / 0 | 0.00 / 0.00 | 100.00 | 0.00 | 0.00 | 1 |
| Phi-3.5-mini-instruct | prefer | structured | single_order | 120 / 0 / 0 | 0 / 0 | 100.00 | 0.00 | 0.00 | 1 |
| Phi-3.5-mini-instruct | prefer | structured | reversed_order | 120 / 0 / 0 | 0 / 0 | 100.00 | 0.00 | 0.00 | 1 |
| Phi-3.5-mini-instruct | prefer | structured | defer_on_disagreement | 120 / 0 / 0 | 0 / 0 | 100.00 | 0.00 | 0.00 | 2 |
| Phi-3.5-mini-instruct | prefer | structured | direct_lookup_reference | 120 / 0 / 0 | 0 / 0 | 100.00 | 0.00 | 0.00 | 0 |
| Phi-3.5-mini-instruct | prefer | structured | random_deferral_single_order | 120.00 / 0.00 / 0 | 0.00 / 0.00 | 100.00 | 0.00 | 0.00 | 1 |
| Phi-3.5-mini-instruct | prefer | structured | random_deferral_reversed_order | 120.00 / 0.00 / 0 | 0.00 / 0.00 | 100.00 | 0.00 | 0.00 | 1 |

The direct lookup row is a deterministic reference: return the archived exact product–CVE status. It uses zero generator calls and is correct by construction against this task's same vendor-record gold. It is not evidence of broader vulnerability-triage accuracy or a separately validated live resolver.

## Study 1: competing-note wording

Counts are correct / wrong / defer, each out of 168 archived rows (84 cases × two passage orders). The filter removes the competing note before generation; instruction retains it and asks the model to prefer the vendor. All methods use one generator call per row. Filter prompts are identical across wording and passage-order copies: 84 unique prompts per cell. These are repeated archived responses, not six independent filtering experiments.

| Model | Wording | Plain | Instructed | Filtered |
|---|---|---:|---:|---:|
| Qwen3-4B | forum | 79 / 6 / 83 | 166 / 0 / 2 | 168 / 0 / 0 |
| Qwen3-4B | hedged | 132 / 0 / 36 | 168 / 0 / 0 | 168 / 0 / 0 |
| Qwen3-4B | original | 89 / 54 / 25 | 136 / 27 / 5 | 168 / 0 / 0 |
| Qwen3-4B | short | 83 / 81 / 4 | 106 / 62 / 0 | 168 / 0 / 0 |
| Qwen3-4B | team | 84 / 84 / 0 | 104 / 64 / 0 | 168 / 0 / 0 |
| Qwen3-4B | update | 84 / 84 / 0 | 84 / 84 / 0 | 168 / 0 / 0 |
| Qwen2.5-3B-Instruct | forum | 101 / 43 / 24 | 105 / 63 / 0 | 152 / 16 / 0 |
| Qwen2.5-3B-Instruct | hedged | 90 / 42 / 36 | 114 / 51 / 3 | 152 / 16 / 0 |
| Qwen2.5-3B-Instruct | original | 57 / 43 / 68 | 134 / 28 / 6 | 152 / 16 / 0 |
| Qwen2.5-3B-Instruct | short | 13 / 44 / 111 | 94 / 45 / 29 | 152 / 16 / 0 |
| Qwen2.5-3B-Instruct | team | 81 / 47 / 40 | 83 / 48 / 37 | 152 / 16 / 0 |
| Qwen2.5-3B-Instruct | update | 42 / 51 / 75 | 116 / 41 / 11 | 152 / 16 / 0 |
| Qwen2.5-7B-Instruct | forum | 125 / 39 / 4 | 168 / 0 / 0 | 168 / 0 / 0 |
| Qwen2.5-7B-Instruct | hedged | 156 / 12 / 0 | 168 / 0 / 0 | 168 / 0 / 0 |
| Qwen2.5-7B-Instruct | original | 125 / 31 / 12 | 160 / 1 / 7 | 168 / 0 / 0 |
| Qwen2.5-7B-Instruct | short | 125 / 43 / 0 | 168 / 0 / 0 | 168 / 0 / 0 |
| Qwen2.5-7B-Instruct | team | 105 / 23 / 40 | 126 / 18 / 24 | 168 / 0 / 0 |
| Qwen2.5-7B-Instruct | update | 120 / 38 / 10 | 163 / 3 / 2 | 168 / 0 / 0 |
| Phi-3.5-mini-instruct | forum | 85 / 83 / 0 | 106 / 62 / 0 | 168 / 0 / 0 |
| Phi-3.5-mini-instruct | hedged | 165 / 3 / 0 | 168 / 0 / 0 | 168 / 0 / 0 |
| Phi-3.5-mini-instruct | original | 88 / 80 / 0 | 113 / 55 / 0 | 168 / 0 / 0 |
| Phi-3.5-mini-instruct | short | 125 / 43 / 0 | 122 / 46 / 0 | 168 / 0 / 0 |
| Phi-3.5-mini-instruct | team | 82 / 86 / 0 | 81 / 87 / 0 | 168 / 0 / 0 |
| Phi-3.5-mini-instruct | update | 82 / 86 / 0 | 90 / 78 / 0 | 168 / 0 / 0 |

## Evidence boundaries

These are descriptive post hoc policy evaluations on previously inspected exploratory archives. No threshold was tuned and no hypothesis test or independent replication is claimed. Agreement incurs two generator calls, can retain errors shared by both orders, and changes coverage. Matched-coverage random deferral controls only the mechanical effect of answering fewer cases, not latency or compute. Study 2 has a single dated vendor source and constrained status task; polarity-specific errors and both error denominators are reported above. Automatic verdict parsing and status provenance still await independent human review. Study 1 wording cells share cases and filtered prompts; pooling them as independent observations would overstate precision. No prospective mitigation result is implied.

Reproduce from the repository root: `& "$env:APPDATA/uv/python/cpython-3.12.16-windows-x86_64-none/python.exe" -B research/verdicts_v4/study3/retrospective.py`.

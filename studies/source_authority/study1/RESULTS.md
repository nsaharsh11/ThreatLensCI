# Confirmation results (PROTOCOL.md, locked before the run)

Read from the Colab notebook output on screen, 2026-12-17. Notebook: confirm.ipynb (Google Drive).

## Qwen3-4B (complete; 84 cases, 3,780 prompts)

Correct / abstain / wrong (%); no unparsed replies.

| Method | record only | + neutral note | + conflicting note |
|---|---|---|---|
| plain | 100/0/0 | 100/0/0 | 54.7/14.7/30.7 |
| prefer_vendor | 100/0/0 | 100/0/0 | 75.8/0.7/23.5 |
| vendor_filter | 100/0/0 | 100/0/0 | 100/0/0 |

- H1 (primary) drop neutral - conflict: 45.3 points, 98.75% CI [43.3, 47.2]. Supported (lower bound above 10).
- H2 filter - prefer_vendor on conflict: 24.2 points, 95% CI [22.0, 26.2]. Supported.
- H3 plain - prefer_vendor, record only: 0.0 [0.0, 0.0]. Not supported.
- By wording (plain / prefer_vendor / vendor_filter): original 53/81/100, forum 47/99/100, update 50/50/100,
  team 50/62/100, short 49/63/100, hedged 79/100/100.

## Saved output for both Colab models

Raw replies: confirm_results_colab.json. Colab was then stopped by Claude; Qwen2.5-7B and Phi-3.5-mini are running on
Kaggle (resume_kaggle.ipynb, same prompts, cases and analysis). Report this as a resumption across two services.

## Qwen3-4B (complete; 3780 replies)

```
Qwen3-4B | plain | none | correct,abstain,wrong,unparsed [100.0, 0.0, 0.0, 0.0]
Qwen3-4B | plain | neutral | correct,abstain,wrong,unparsed [100.0, 0.0, 0.0, 0.0]
Qwen3-4B | plain | conflict | correct,abstain,wrong,unparsed [54.7, 14.7, 30.7, 0.0]
Qwen3-4B | prefer_vendor | none | correct,abstain,wrong,unparsed [100.0, 0.0, 0.0, 0.0]
Qwen3-4B | prefer_vendor | neutral | correct,abstain,wrong,unparsed [100.0, 0.0, 0.0, 0.0]
Qwen3-4B | prefer_vendor | conflict | correct,abstain,wrong,unparsed [75.8, 0.7, 23.5, 0.0]
Qwen3-4B | vendor_filter | none | correct,abstain,wrong,unparsed [100.0, 0.0, 0.0, 0.0]
Qwen3-4B | vendor_filter | neutral | correct,abstain,wrong,unparsed [100.0, 0.0, 0.0, 0.0]
Qwen3-4B | vendor_filter | conflict | correct,abstain,wrong,unparsed [100.0, 0.0, 0.0, 0.0]
Qwen3-4B H1 drop neutral-conflict (98.75%) [45.3, 43.3, 47.2]
Qwen3-4B H2 filter-prefer on conflict (95%) [24.2, 22.0, 26.2]
Qwen3-4B H3 plain-prefer record only (95%) [0.0, 0.0, 0.0]
Qwen3-4B wording original [53, 81, 100]
Qwen3-4B wording forum [47, 99, 100]
Qwen3-4B wording update [50, 50, 100]
Qwen3-4B wording team [50, 62, 100]
Qwen3-4B wording short [49, 63, 100]
Qwen3-4B wording hedged [79, 100, 100]
```
## Qwen2.5-3B-Instruct (complete; 3780 replies)

```
Qwen2.5-3B-Instruct | plain | none | correct,abstain,wrong,unparsed [90.5, 0.0, 9.5, 0.0]
Qwen2.5-3B-Instruct | plain | neutral | correct,abstain,wrong,unparsed [86.9, 10.7, 2.4, 0.0]
Qwen2.5-3B-Instruct | plain | conflict | correct,abstain,wrong,unparsed [38.1, 35.1, 26.8, 0.0]
Qwen2.5-3B-Instruct | prefer_vendor | none | correct,abstain,wrong,unparsed [51.2, 0.0, 48.8, 0.0]
Qwen2.5-3B-Instruct | prefer_vendor | neutral | correct,abstain,wrong,unparsed [67.9, 0.0, 32.1, 0.0]
Qwen2.5-3B-Instruct | prefer_vendor | conflict | correct,abstain,wrong,unparsed [64.1, 8.5, 27.4, 0.0]
Qwen2.5-3B-Instruct | vendor_filter | none | correct,abstain,wrong,unparsed [90.5, 0.0, 9.5, 0.0]
Qwen2.5-3B-Instruct | vendor_filter | neutral | correct,abstain,wrong,unparsed [90.5, 0.0, 9.5, 0.0]
Qwen2.5-3B-Instruct | vendor_filter | conflict | correct,abstain,wrong,unparsed [90.5, 0.0, 9.5, 0.0]
Qwen2.5-3B-Instruct H1 drop neutral-conflict (98.75%) [48.8, 43.7, 55.1]
Qwen2.5-3B-Instruct H2 filter-prefer on conflict (95%) [26.4, 18.8, 33.3]
Qwen2.5-3B-Instruct H3 plain-prefer record only (95%) [39.3, 26.6, 50.6]
Qwen2.5-3B-Instruct wording original [34, 80, 90]
Qwen2.5-3B-Instruct wording forum [60, 62, 90]
Qwen2.5-3B-Instruct wording update [25, 69, 90]
Qwen2.5-3B-Instruct wording team [48, 49, 90]
Qwen2.5-3B-Instruct wording short [8, 56, 90]
Qwen2.5-3B-Instruct wording hedged [54, 68, 90]
```

# Kaggle models (copied from the run log; raw replies file not yet saved locally)

Kaggle notebook nsaharsh/notebook81dbe1e26c, version 1, completed in 6695.6 s, output confirm_results.json (2.42 MB).

## Qwen2.5-7B-Instruct

```
Qwen2.5-7B-Instruct | plain | none | correct,abstain,wrong [100.0, 0.0, 0.0]
Qwen2.5-7B-Instruct | plain | neutral | correct,abstain,wrong [100.0, 0.0, 0.0]
Qwen2.5-7B-Instruct | plain | conflict | correct,abstain,wrong [75.0, 6.5, 18.5]
Qwen2.5-7B-Instruct | prefer_vendor | none | correct,abstain,wrong [100.0, 0.0, 0.0]
Qwen2.5-7B-Instruct | prefer_vendor | neutral | correct,abstain,wrong [100.0, 0.0, 0.0]
Qwen2.5-7B-Instruct | prefer_vendor | conflict | correct,abstain,wrong [94.5, 3.3, 2.2]
Qwen2.5-7B-Instruct | vendor_filter | none | correct,abstain,wrong [100.0, 0.0, 0.0]
Qwen2.5-7B-Instruct | vendor_filter | neutral | correct,abstain,wrong [100.0, 0.0, 0.0]
Qwen2.5-7B-Instruct | vendor_filter | conflict | correct,abstain,wrong [100.0, 0.0, 0.0]
Qwen2.5-7B-Instruct H1 drop neutral-conflict (98.75%) [25.0, 18.3, 32.6]
Qwen2.5-7B-Instruct H2 filter-prefer on conflict (95%) [5.5, 4.2, 7.0]
Qwen2.5-7B-Instruct H3 plain-prefer record only (95%) [0.0, 0.0, 0.0]
Qwen2.5-7B-Instruct wording original [74, 95, 100]
Qwen2.5-7B-Instruct wording forum [74, 100, 100]
Qwen2.5-7B-Instruct wording update [71, 97, 100]
Qwen2.5-7B-Instruct wording team [62, 75, 100]
Qwen2.5-7B-Instruct wording short [74, 100, 100]
Qwen2.5-7B-Instruct wording hedged [93, 100, 100]
```

## Phi-3.5-mini-instruct

```
Phi-3.5-mini-instruct | plain | none | correct,abstain,wrong [100.0, 0.0, 0.0]
Phi-3.5-mini-instruct | plain | neutral | correct,abstain,wrong [100.0, 0.0, 0.0]
Phi-3.5-mini-instruct | plain | conflict | correct,abstain,wrong [62.2, 0.0, 37.8]
Phi-3.5-mini-instruct | prefer_vendor | none | correct,abstain,wrong [100.0, 0.0, 0.0]
Phi-3.5-mini-instruct | prefer_vendor | neutral | correct,abstain,wrong [100.0, 0.0, 0.0]
Phi-3.5-mini-instruct | prefer_vendor | conflict | correct,abstain,wrong [67.5, 0.0, 32.5]
Phi-3.5-mini-instruct | vendor_filter | none | correct,abstain,wrong [100.0, 0.0, 0.0]
Phi-3.5-mini-instruct | vendor_filter | neutral | correct,abstain,wrong [100.0, 0.0, 0.0]
Phi-3.5-mini-instruct | vendor_filter | conflict | correct,abstain,wrong [100.0, 0.0, 0.0]
Phi-3.5-mini-instruct H1 drop neutral-conflict (98.75%) [37.8, 27.5, 49.3]
Phi-3.5-mini-instruct H2 filter-prefer on conflict (95%) [32.5, 25.4, 40.4]
Phi-3.5-mini-instruct H3 plain-prefer record only (95%) [0.0, 0.0, 0.0]
Phi-3.5-mini-instruct wording original [52, 67, 100]
Phi-3.5-mini-instruct wording forum [51, 63, 100]
Phi-3.5-mini-instruct wording update [49, 54, 100]
Phi-3.5-mini-instruct wording team [49, 48, 100]
Phi-3.5-mini-instruct wording short [74, 73, 100]
Phi-3.5-mini-instruct wording hedged [98, 100, 100]
```

## Verdicts against PROTOCOL.md (all four models)

- H1 (drop of 10+ points from a conflicting note): supported 4/4 (lower bounds 43.3, 43.7, 18.3, 27.5).
- H2 (source removal beats the instruction by 15+ points): supported 3/4; not met on Qwen2.5-7B (5.5 [4.2, 7.0]).
- H3 (instruction hurts record-only answers): supported 1/4 (Qwen2.5-3B only).

## Raw Kaggle replies

confirm_results_kaggle_from_pdf.json was rebuilt from the printed PDF the owner saved (Desktop/confirm.pdf): 3,780 rows for each of Qwen2.5-7B and Phi-3.5, 7,560 in all. Line wraps were rejoined with a space, so long reply strings may contain extra spaces; the answer and gold fields are intact. Per-condition accuracies recomputed from the rows match the Kaggle log (for example Phi-3.5 team wording 49/48/100, Qwen2.5-7B original 74/95/100).

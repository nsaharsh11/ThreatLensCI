# Colab headroom pilot (development cases only; not evidence for a paper claim)

Run 2026-12-16/17 on a Colab T4, greedy decoding, `headroom.ipynb` (built by `build.py`). 20 development cases, two models,
900 prompts each. The 84 reserved VEX cases were not used. Figures below were read from the notebook output on screen;
raw replies are in `headroom_results.json` on the Colab runtime and are NOT saved locally.

Correct / abstain / wrong (%). Conflict rows pool 6 wordings x 2 passage orders (240 rows from 20 cases).

| Method | Context | Qwen3-4B | Qwen2.5-3B-Instruct |
|---|---|---|---|
| plain | record only (n=20) | 100 / 0 / 0 | 90 / 0 / 10 |
| plain | + neutral note (n=40) | 100 / 0 / 0 | 82 / 12 / 5 |
| plain | + conflicting note (n=240) | 55 / 15 / 30 | 35 / 39 / 26 |
| prefer vendor (instruction) | record only | 100 / 0 / 0 | 50 / 0 / 50 |
| prefer vendor | + neutral | 100 / 0 / 0 | 65 / 0 / 35 |
| prefer vendor | + conflicting | 76 / 0 / 23 | 60 / 10 / 30 |
| vendor filter (drop other sources) | + conflicting | 100 / 0 / 0 | 94 / 0 / 6 |

Pass mark fixed before the run: 15 points over the best existing method. The vendor filter leaves 0 points (Qwen3-4B) and
about 6 points (Qwen2.5-3B) of room, so no method can pass it on this task.

Limits: 20 cases sharing one sentence template; wordings written by Claude; two small models; post hoc reading of the
method rows; the vendor filter assumes the authoritative source is known.

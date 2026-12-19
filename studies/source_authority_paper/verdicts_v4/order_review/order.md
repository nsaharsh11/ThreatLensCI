We paired the vendor-first and note-first presentations within each case and wording. Each order contributed 504 presentations per model and prompt (84 cases × six wordings). The gap is vendor-first accuracy minus note-first accuracy. The last column subtracts the plain gap from the instructed gap. We resampled the 60 package-title groups jointly across conditions 10,000 times (seed 20261219). Brackets show descriptive 95% percentile intervals for these exploratory contrasts, in percentage points.

| Model | Plain counts | Plain gap | Instructed counts | Instructed gap | Change in gap |
|---|---:|---:|---:|---:|---:|
| Qwen3-4B | 496 / 55 | 87.5 [84.6, 90.3] | 504 / 260 | 48.4 [44.0, 52.5] | −39.1 [−43.5, −35.0] |
| Qwen2.5-3B | 297 / 87 | 41.7 [36.3, 46.9] | 431 / 215 | 42.9 [37.4, 48.0] | 1.2 [−3.7, 5.8] |
| Qwen2.5-7B | 484 / 272 | 42.1 [33.0, 51.8] | 504 / 449 | 10.9 [8.2, 13.9] | −31.2 [−38.8, −24.1] |
| Phi-3.5-mini | 341 / 286 | 10.9 [8.1, 14.1] | 392 / 288 | 20.6 [15.0, 26.9] | 9.7 [6.1, 13.8] |

*Table 5a. Correct replies with the vendor first / note first, each out of 504. Each gap uses the unrounded counts.*

The instruction narrowed the gap for Qwen3-4B and Qwen2.5-7B. For Phi, it widened the gap because the vendor-first count rose by 51 while the note-first count rose by two. The interval for Qwen2.5-3B included zero. Vendor filtering produced identical prompts across orders and wordings, leaving just 84 distinct conflict inputs per model.

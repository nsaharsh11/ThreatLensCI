# Exploratory follow-up results

Colab completed both pinned models on a Tesla T4, with 960 responses each and 1,920 total. A read-only verification cell checked the export lock, replayed all raw rows and the summary from the checkpoint, and verified exact equality with the exported rows and summary. The archived run ZIP has SHA-256 `82d1f68f344b16524c07d5846064811c5bd9c95fd39a183651f04b0cfe9cc4a3`. The user downloaded the ZIP from Colab. A verified copy and extracted outputs are archived in `results/fresh_run/`. The archive checksum matches the Colab output, and local replay reproduced all 1,920 response rows and the full analysis summary. [Colab notebook](https://colab.research.google.com/drive/11rkpuakusrE09E3fTcktdrgqI1sxt0YF)

The cohort contained 120 fresh cases from 90 source-title package groups. Each status had 60 cases. The study is exploratory, with 72.7% simulated power under the conservative scenario. Exact source provenance was machine-verified. The two blinded human-review packets remain pending.

| Contrast | Change, percentage points | 95% source-group interval | Decision |
|---|---:|---:|---|
| Qwen, original prose and original order, instruction minus plain | +39.2 | [30.1, 48.7] | H1 threshold met |
| Qwen, change in the instruction effect when label order is reversed, averaged over presentations | −30.8 | [−38.8, −23.3] | H2 supported |
| Qwen, instruction effect on structured records, averaged over orders | +11.2 | [7.4, 15.4] | H3 supported |
| Qwen, change in instruction effect on structured versus prose records | −8.3 | [−12.4, −4.5] | Descriptive presentation interaction |
| Phi, original prose and original order, instruction minus plain | 0.0 | [0.0, 0.0] | H4 unsupported |

For Qwen in the original presentation and label order, 13 of 120 plain responses and 60 of 120 instruction responses gave a wrong definite verdict while quoting the contradictory vendor status. All 60 negative cases failed under the instruction. All 60 positive cases remained correct in both arms. Phi answered all 120 cases correctly in each of its two original-order prose arms. The Qwen failure therefore reproduced on fresh records and was sensitive to answer-label order. The Phi result bounds the scope of the observed failure to the tested settings.

The centered bootstrap p-value was 1/10,001 for the H1 contrast. The Holm-adjusted values were 0.00030 for H2 and H3, and 1.0 for H4. The reported intervals are per-contrast percentile intervals. The estimates apply to sampled Red Hat records and these exact prompt and model revisions.

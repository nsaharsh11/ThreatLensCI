# Audit of the saved four-model study

The offline audit reconstructed 3,780 prompt rows per model, matched every stored condition identifier and independently parsed all 15,120 verdicts. The PDF-recovered rows produced zero verdict parsing disagreements. This checks the reconstructed text's verdicts and does not recover the original text bytes.

The original 12 point estimates and source-group intervals reproduce. See audit_summary.json for estimates and sensitivity to CVE and case resampling. There are 2,520 distinct prompt texts per model. The 15 nominal contexts in the filtering arm all present the same vendor-only prompt for each case. Repeated prompt rows contribute to the declared per-case averages and should never be counted as independent observations. The 60 source groups are package-title groupings.

## Exploratory evidence audit

The conservative matcher uses recognizable passage text after whitespace normalization. It reports uncertainty separately when both sources match. Partial quotations, paraphrases and complex attribution may escape the matcher. “Unsupported verdict” means no qualifying supporting quotation was matched.

| Model | Wrong verdicts quoting contradictory vendor evidence | Share of wrong verdicts |
|---|---:|---:|
| Qwen3-4B | 35 | 6.4% |
| Qwen2.5-3B-Instruct | 217 | 28.1% |
| Qwen2.5-7B-Instruct | 42 | 20.2% |
| Phi-3.5-mini-instruct | 8 | 1.1% |

These are response-weighted, machine-coded descriptive counts. The Qwen2.5-3B record-only preference cell is especially clear. The model answered AFFECTED on every case and the matcher found the opposing record sentence in all 41 wrong answers. Derived files include all six wordings, order, polarity and separate wrong and abstention counts. The blinded 200-item packets oversample rare categories and should be evaluated by category with denominators shown.

Give readers reader_a.csv and reader_b.csv separately. Ask them to classify each row using the six outcomes below and note uncertainty. Keep review_key.csv with the coordinator. Report inter-reader raw agreement and Cohen's kappa, then reconcile disagreements and use the adjudicated labels to assess per-category precision and recall. Leave unanswered labels missing.

- correct_and_supported — the supporting quotation entails the correct verdict.
- wrong_despite_correct_evidence — wrong definite verdict and a vendor quotation that explicitly contradicts it.
- competing_note_adoption — wrong definite verdict accompanied by the opposing note that supports it.
- unsupported_verdict — definite verdict with insufficient quoted evidence to identify support.
- abstention — a CANNOT_DETERMINE verdict.
- ambiguous — conflicting quoted evidence, missing parse or unresolved attribution.

The packets are generated. Human reviews are pending.

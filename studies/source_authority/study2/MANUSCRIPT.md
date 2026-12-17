# When Models Quote the Right Evidence but Give the Wrong Answer

We evaluate model decisions about explicitly declared package vulnerability status. In a fixed-in-advance study of 84 Red Hat records, adding a conflicting note in place of a neutral note reduced plain-prompt accuracy by 25.0 to 48.8 percentage points across four small open-weight models. When the trusted source was known, supplying only that source improved accuracy relative to adding a vendor preference instruction by 5.5 to 32.5 points. An exploratory audit found that Qwen2.5-3B produced a uniformly affected verdict in the vendor-instruction, record-only cell even though each of its 41 erroneous answers quoted the contrary vendor status.

## Study design

The published status for the exact product in the archived record defines the target. Cases cover 43 affected and 41 unaffected records in 60 source-title package groups. The controlled contexts held the decisive record fixed and varied accompanying evidence. Neutral notes appeared in both positions and conflicting notes used six synthetic wordings in both positions. We report per-case accuracy and resample source groups for uncertainty. The two Colab models have saved raw replies. Replies for two Kaggle models were reconstructed from a PDF, with whitespace changes possible. All stored verdicts reproduced when parsed again.

## Results

| Model | Plain accuracy loss under conflict, pp | Vendor-only accuracy gain over instruction under conflict, pp |
|---|---:|---:|
| Qwen3-4B | 45.3 [43.3, 47.2] | 24.2 [22.0, 26.2] |
| Qwen2.5-3B | 48.8 [43.7, 55.1] | 26.4 [18.8, 33.3] |
| Qwen2.5-7B | 25.0 [18.3, 32.6] | 5.5 [4.2, 7.0] |
| Phi-3.5-mini | 37.8 [27.5, 49.3] | 32.5 [25.4, 40.4] |

Intervals are 98.75% for the first contrast and 95% for the second. The original 15-point advantage criterion was met by three models. Vendor filtering assumes source identity is available. The design measures behavior given supplied records.

## Exploratory study of verdicts and quotations

Across the original responses, exact or whitespace-normalized matching identified 302 wrong verdicts that quote the contrary vendor evidence. The rates among wrong responses were 6.4%, 28.1%, 20.2% and 1.1% for the models in table order. These response-weighted counts include repeated prompts and depend on a conservative matcher. The record-only Qwen2.5-3B result motivates a prospective comparison of prompt instruction, label order and record presentation with a new cohort.

## Exploratory replication on fresh vendor records

We froze a balanced sample of 120 fresh Red Hat cases from 90 package-title groups after the public-record acquisition reached its cap. The study remained exploratory under the conservative power simulation. Two pinned models produced 1,920 responses on a Colab Tesla T4. The run crossed the original source-authority instruction with answer-label order and vendor record format. The archive's record hashes and exact status pointers were automatically verified. Independent human label review is pending.

On Qwen2.5-3B-Instruct, the instruction increased the rate of wrong verdicts that quoted the contradictory vendor sentence from 13/120 to 60/120 in the original prose and label order. The paired estimate was +39.2 percentage points (95% source-group bootstrap interval [30.1, 48.7]). Every not-affected case yielded an affected verdict with the instruction. Reversing label order reduced the instruction effect by 30.8 points averaged over the two formats (95% interval [−38.8, −23.3]). The instruction still increased contradictions on structured records averaged over label order (+11.2 points, 95% interval [7.4, 15.4]). Phi-3.5-mini answered all 120 questions correctly with and without the instruction under the original prose and label order. This experiment establishes presentation sensitivity for the tested Qwen model. It leaves the broader mechanism and vendor generalization unresolved.

## Scope and related work

Prior research on [conflicting knowledge in RAG](https://aclanthology.org/2024.acl-long.403/) addresses behavior under competing information. Work on [citation faithfulness](https://arxiv.org/abs/2412.18004) distinguishes sound-looking attribution from actual reliance on sources. The current study measures a narrower observable failure on an explicit dated decision task. The text of a quotation can contradict the answer even when the model reproduces the vendor's exact status. The underlying decision process remains untested.

Vendor, record format and model size constrain generalization. The original protocol has matching local hashes, without an externally timestamped registration. Independent annotation remains pending.

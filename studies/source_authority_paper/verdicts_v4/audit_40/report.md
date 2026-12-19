## Appendix E. Single-reader source attribution check

One reader familiar with the study judged which source’s status assertion appeared in each of 40 replies. We sampled only definite verdicts that the parser classified as wrong. Using seed 20261219, we drew eight replies without replacement from each study and detector category shown below. Study 2 supplied only vendor evidence. We excluded ambiguous detector classifications, so the reader could choose both sources or unclear even though neither was a sampled detector label.

The reader saw full prompts and replies for the first seven items in an offline form. For the remaining 33, an AI assistant summarized the supplied passages and shortened some replies in chat. The reader supplied all labels without seeing the item-level detector classifications. We retained those judgments unchanged. The summaries may have made source identities more salient or omitted context. The two presentation formats were not randomly assigned.

| Study | Detector | Vendor | Competing | Both | Neither | Unclear | Exact matches |
|---|---|---:|---:|---:|---:|---:|---:|
| 1 | Vendor | 7 | 0 | 1 | 0 | 0 | 7/8 |
| 1 | Competing | 0 | 2 | 6 | 0 | 0 | 2/8 |
| 1 | Neither | 0 | 5 | 2 | 1 | 0 | 1/8 |
| 2 | Vendor | 8 | 0 | 0 | 0 | 0 | 8/8 |
| 2 | Neither | 8 | 0 | 0 | 0 | 0 | 0/8 |

*Table E1. Reader labels by detector classification. An exact match requires identical source labels. Neither denotes the absence of an identifiable status assertion.*

The reader and detector agreed on 10 of 24 replies in Study 1 and 8 of 16 in Study 2, or 18 of 40 overall (45%). In Study 1, the reader identified both sources in six of eight replies for which the detector identified only the competing note. In five of eight replies with no detector match, the reader identified the competing note alone.

In Study 2 the reader attributed all eight unmatched replies to the vendor. Five contained a complete status line immediately after a literal `\n` that prevented a boundary match. The other three ended during the identifier, before the status appeared. In those three, the source was identifiable but the reply did not contain the complete assertion required by the rubric. We therefore cannot count all eight disagreements as missed quotations.

This check describes agreement on a deliberately balanced selection of detector categories. It cannot estimate corpus-wide accuracy, precision, recall or agreement between independent readers. The original detector, verdicts and analysis remain unchanged.

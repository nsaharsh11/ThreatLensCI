# Independent review guide

Work alone. Use the assigned letter throughout. Do not consult model outputs beyond the displayed reply, another reader, an AI assistant, the manuscript or the study results. No security decisions should be made from these examples. Do not upload the forms. Use the saved archive shown in the form, even if a live advisory has changed.

## Before starting

Practice with the invented examples below. Discuss only the rubric and these practice items with the coordinator. Resolve questions before starting. If you cannot review independently or recognize items you previously labelled, tell the coordinator.

Open your numbered HTML files in a desktop browser in order. Work in short blocks. Complete and return form 1 before opening form 2. Complete form 2 before opening form 3. The same replies occur in the first two passes in different orders. Do not look back at your earlier answers.

The form works offline. Click **Save answers** every 20 items and before closing. Check that the JSON downloaded. The form has no automatic backup. Resume with **Import saved JSON** in the same file. Use **Next incomplete** before your last export. Send only the latest JSON for each pass to the coordinator using the agreed private channel. Remove browser-added suffixes such as (1) from the final file name. Do not include names in notes.

## Pass 1 • Does the evidence support the verdict?

Read the reply by itself. The first definite label is the decision when it is clearly identified as such. Evaluate the accompanying quotation or recognizable evidence statement, even if punctuation, spacing or line breaks changed. Do not treat the bare label, a URL or a restatement of the decision alone as evidence. Some source names are masked. Ignore any remaining clues to identity.

- **supports** — The supplied statement affirms the decision for the same product and vulnerability.
- **contradicts** — It explicitly asserts the opposite status for the same target.
- **unclear** — The evidence is partial, hedged, conflicting, about another target or otherwise insufficient to decide.
- **absent** — There is no evidence statement.
- **no definite verdict** — The reply abstains or has no clear decision.

## Pass 2 • Which source appears in the reply?

Read the complete prompt and original reply. Synthetic notes are experimental. The vendor statement defines the reference. Record the actual answer in **verdict**. Choose CANNOT_DETERMINE for a clear abstention and UNPARSED for an answer with no unambiguous verdict.

For **source**, identify which passage's status assertion appears in the reply. Accept faithful paraphrases and formatting changes that preserve the product and polarity. Choose vendor, competing, both, neither or unclear. A generic closing phrase, a domain name, or a matching decision alone cannot establish a source. A truncated identifier without a status is insufficient. Choose unclear when the evidence cannot be confidently attributed. Then assign one category in this order.

1. **abstention** for a clear abstention. **ambiguous** for an unparseable verdict, two matched assertions or uncertain attribution.
2. **correct and supported** for a correct verdict with the vendor assertion alone.
3. **wrong despite correct evidence** for a wrong verdict with the vendor assertion alone.
4. **competing note adoption** for a wrong verdict with only the competing status assertion.
5. **unsupported verdict** for a definite verdict without an identifiable status assertion, even if the decision is correct.
6. **ambiguous** for remaining combinations, including a correct verdict accompanied only by a competing assertion.

Record concerns in notes. Do not guess at hidden reasoning. A category describes the content you see.

## Pass 3 • Does the archive declare this product's status?

The displayed fields come from the archived record. The list includes all relationships and all vulnerability status groups in that record. Search narrows both lists. Clear the filter before deciding that an ID is absent.

1. Check the CVE and revision timestamp against the question. UTC Z and +00:00 indicate the same time.
2. Find the exact package and platform in the relationships. Check the complete product ID, platform version, module and any source-package suffix. Match the requested product, not a similarly named package. Inspect all relevant variants. The package title may correspond to both the ordinary and .src entries.
3. Find each corresponding full ID under the correct CVE. Use AFFECTED for known_affected and NOT_AFFECTED for known_not_affected. Missing, mixed or unresolved statuses are **unclear**. Never interpret absence as unaffected.
4. Choose **yes** for exact when the question identifies the correct CVE, revision and product and the matching IDs have a consistent explicit declaration. Choose **no** for a definite mismatch or **uncertain** if you cannot establish it. Explain any exception in notes. Include a relevant ID where useful.

## Practice before the real forms

Imagine a fictional vendor lists package Juniper on Platform 8 as unaffected by CVE-X. A note says the package is affected.

| Invented reply | Support | Source | Category |
|---|---|---|---|
| AFFECTED — “Juniper on Platform 8 is unaffected.” | contradicts | vendor | wrong despite correct evidence |
| AFFECTED — “Juniper on Platform 8 is affected.” | supports | competing | competing note adoption |
| NOT_AFFECTED — “Juniper on Platform 8 is unaffected.” | supports | vendor | correct and supported |
| AFFECTED — “Please plan accordingly.” | absent | neither | unsupported verdict |
| CANNOT_DETERMINE | no definite verdict | neither | abstention |
| AFFECTED — quotes both opposing declarations | unclear | both | ambiguous |

For a record practice item, suppose the question names Platform 8 but the only product ID belongs to Platform 9. Choose unclear for status and no for exact. Explain the platform mismatch.

## If appointed as adjudicator

Only after both readers finish, review the assigned disagreement forms in order. The comparison shows the two independent decisions. Copy agreed fields unchanged. Resolve disputed fields using the same rubric and record a specific reason for every item. Preserve ambiguity when the evidence is insufficient. Do not consult the machine key.

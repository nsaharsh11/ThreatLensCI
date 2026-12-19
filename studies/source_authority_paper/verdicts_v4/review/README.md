# Phase 3 · Coordinator instructions

**Current state** — The forms are prepared. Human judgments are pending. No model calls are involved. Keep this page and the private lock away from readers.

## Your first step

Recruit two readers who can independently interpret English vulnerability statements and match product IDs in a security advisory. Familiarity with Linux packages helps. They should be comfortable distinguishing a package, its platform, and its affected status. A model cannot serve as either human reader. Prefer readers who have not seen the study results. Report any prior exposure or author involvement honestly.

Arrange a separate adjudicator if possible. The author can coordinate and adjudicate after both independent submissions are locked. If the author adjudicates, disclose that role and knowledge of study outcomes. Agree on voluntary participation, confidentiality, data handling and any institutional review requirements before collecting responses. Record the rubric version, training, relevant experience, time spent, compensation if any, and conflicts without putting personal information in scoring files.

**Suggested invitation**

> I’m validating a research study on how language models report vulnerability status. Would you independently review 350 short replies in two passes and check 120 product records? You can work offline and pause between batches. Please use only the material provided, keep it private, and avoid discussing judgments with the other reader. We’ll practice on fictional examples first so you can assess the workload before committing.

## Give each person only their current materials

Choose a trusted local environment for the archived data. Provide the [guide](guide.md) first. Practice with the invented examples and clarify the rubric before either reader starts. Keep the readers independent. Do not give them the paper, code, full project, private keys or the other reader’s files.

| Stage | Reader A | Reader B | Decision |
|---|---|---|---|
| 1 | [A support](local/A/A_1_support.html) | [B support](local/B/B_1_support.html) | Does the evidence support the verdict? |
| 2 | [A source](local/A/A_2_source.html) | [B source](local/B/B_2_source.html) | Which statement appears and which category applies? |
| 3 | [A records](local/A/A_3_records.html) | [B records](local/B/B_3_records.html) | Does the exact archived product have the declared status? |

Open each HTML locally in a browser. Collect the completed first form before releasing the second, and the second before the third. The reader clicks **Save answers** for a JSON download and **Import saved JSON** to resume. There is no server or autosave. Have readers confirm that they can save and reopen a blank file before doing real work. Recommend batches of 20, with breaks. The forms contain 350 distinct replies across two reviews and 120 records per reader, or 820 item screens each. Estimate time from practice, not an assumed reading speed.

Place the final downloads in [local/returns](local/returns), exactly named A_1_support.json, A_2_source.json, A_3_records.json and their B equivalents. Keep originals privately. Do not edit a reader's judgments. If validation fails, return that person's file to them with the item ID. The local folder is ignored by Git. Keep a private backup of the forms, lock and returned files. Never publish them with the paper.

## Run the coordinator checks

From the repository root in PowerShell, use the interpreter below or another working Python 3.12 interpreter. This workflow uses only the standard library and existing project code. Forms have already been generated. Do not regenerate for an active review.

```powershell
$python = "$env:APPDATA/uv/python/cpython-3.12.16-windows-x86_64-none/python.exe"
$review = "research/verdicts_v4/review"
& $python "$review/score.py" status
```

1. **Check** — Run status as returns arrive. It reports missing packets or rejects incomplete or inconsistent files. Preserve all six originals. A filename alone does not authenticate who completed the work.
2. **Freeze** — Once all six are complete, run the first command below once. It checks form identities, code hashes, coverage and field validity, saves copies of the independent responses and produces disagreement forms in local/PRIVATE/frozen. No machine labels are included in those forms.
3. **Adjudicate** — Give only the generated judge HTML files and guide to the adjudicator, in support, source, record order. Preserve agreed fields. Require an explicit reason for every resolution. Put the returned judge JSON files in local/returns. No judge form is needed for a stage with perfect agreement.
4. **Score** — Run the second command after adjudication. It refuses changed returns, missing resolutions or a preexisting final folder. Inspect local/PRIVATE/final/metrics.json and resolved.json. Resolve any flagged source mismatch against the original archived record before making validity claims. Never relabel earlier study results silently.

```powershell
& $python "$review/score.py" freeze
# Wait for adjudication, if required.
& $python "$review/score.py" final
```

## Sampling and analysis decisions fixed for these forms

- Study 1 retains the 200 previously sampled replies stratified by model and machine category. Use descriptive sample statistics. Do not extrapolate class proportions to all 15,120 replies.
- Study 2 selects four of 60 replies in each of 32 cells defined by model, instruction, answer order, record format and true status. Rows are sorted by ID before sampling with Python seed 20261217. This gives 128 probability-sampled replies with equal inclusion probability 1/15. The choice guarantees coverage of all cells within a fixed review workload. It is not a power calculation.
- The additional targeted audit includes all 25 previously identified unmatched wrong replies. Three are already in the probability sample. The forms show each selected row once per pass. Report the 128 and 25 analyses separately. Never sum them as independent observations.
- Both readers check all 120 vendor records against local, hash-verified archives. The form displays the tracking revision, all product relationships and vulnerability status lists, without preselecting a product or supplying the expected decision. Package-title group assignment is not a human outcome here. Escalate uncertain identity to the underlying archive.
- The first pass masks explicit names and URLs and withholds prompts. The second supplies the full prompt and reply without model identity, automatic category or an answer key. Wording and repeated products may reveal source identity. Describe this as partial masking. Distinct random order and reader-specific IDs reduce direct linkage.
- For each field report pre-adjudication agreement, Cohen’s kappa and confusion counts. The original v3 category scorer compares the detector with adjudicated categories. Reference consistency is scored separately by exact product match and archived status. Inspect the actual disagreements and class counts. Undefined statistics are null.
- Compare identifiable evidence presence, reader-judged support, unique vendor source and their conjunction on the same replies. The rules apply to definite verdicts. Wrong acceptance divides by wrong definite decisions, correct rejection by correct decisions, and coverage by all reviewed replies. These are human-reference comparisons, not direct runs of published evaluators. Report paired changes from presence.
- The code calculates descriptive 95% percentile intervals over 2,000 package-group bootstrap draws with seed 20261217. Estimates are conditional on each review set, without survey weights. Intervals are suppressed for one group or fewer than 95% defined draws. Avoid claiming population coverage, particularly for rare classes or targeted cases.
- The local lock records protocol hashes, randomization, private crosswalks, membership and original forms. It is a local integrity check, not external preregistration. No extraction rule changes are allowed on reviewed test examples.

## What goes into the paper after completion

Append Section 3.5 with counts, reader qualifications, independence and masking, training, disagreements, adjudication, precision and recall, uncertainty, and the scope of the comparison. Include the rubric and sample design in Appendix C. Retain the historical detector and its misses. Update assertions about validation only after actual review. If reviewers cannot distinguish the categories reliably, narrow the claims to literal matches and describe the disagreement.

## Verification and regeneration

Run the following checks from the repository root. Synthetic tests write judgments only inside temporary fixtures. The Node test exercises the six blank forms in a simulated DOM and checks that no reviewer fields contain a machine key. Confirm actual browser download and import locally before starting.

```powershell
& $python -B -m unittest discover -s research/verdicts_v4/tests -p test_review.py
node research/verdicts_v4/tests/check_forms.cjs
```

For a fresh checkout with the original archives present and no local directory, running packets.py once reconstructs the forms. The generator refuses to overwrite an active review. Do not move or delete an active set to bypass that guard.

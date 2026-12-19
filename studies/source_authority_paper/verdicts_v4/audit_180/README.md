# Focused independent detector audit

This packet contains 180 real stored replies, not human ratings. No validation result exists until both independent readers complete their forms and disagreements are adjudicated.

The offline builder verifies the existing archive hashes. It draws 155 replies by cycling study/model/machine-category strata across the complete 15,120-row Study 1 archive and 1,920-row Study 2 archive, then adds all 25 known unmatched Study 2 wrong replies as a separate targeted stratum. The targeted stratum includes 18 escaped-boundary misses and seven incomplete CVE identifiers. Seed: 20261218. SAMPLING.json records the allocations. The sample enriches rare categories; pooled precision or recall describes this audit sample, not population detector performance. Report per-stratum confusion matrices and avoid claiming a population recall estimate.

Give each of two independent readers only their own `local/A/` or `local/B/` folder. Keep `local/PRIVATE/` and SAMPLING.json with the coordinator. These files contain model/category information and must not be sent to readers. The HTML forms mask model and source names in pass 1, then show the full original prompt and reply in pass 2. Read the included guide, practice on its invented examples, complete pass 1 before opening pass 2, work independently, and return only exported JSON files. No model labels or manuscript results appear in the forms. Source wording can still reveal identity; blinding is to model identity, condition labels, machine categories, and the study hypothesis rather than complete source anonymity.

Use the same Python interpreter for these commands:

```
python -B research/verdicts_v4/audit_180/audit.py build
python -B research/verdicts_v4/audit_180/audit.py status
python -B research/verdicts_v4/audit_180/audit.py freeze
python -B research/verdicts_v4/audit_180/audit.py final
```

Build refuses to overwrite active forms. Status reports missing returns. Freeze requires complete validated returns from both readers and creates adjudicator forms for disagreements. An independent adjudicator resolves those fields and gives a reason; agreed fields cannot be changed. Final requires all adjudications and writes private resolved labels and metrics. Reader agreement includes raw agreement and Cohen's kappa; report undefined values as undefined. Category confusion matrices and audit-sample precision/recall use the adjudicated reference. Source matching accepts faithful paraphrase but generic closings do not establish status support. This deliberately tests semantic validity separately from the machine's literal match rule.

The scoring implementation is reused from `../review/` and its hashes are frozen in the packet key. It reports Study 1 and Study 2 strata separately; targeted cases must remain separate. No annotations are generated automatically. Existing larger review packets remain unchanged. Do not run both review sets with the same reader and describe the reviews as independent.

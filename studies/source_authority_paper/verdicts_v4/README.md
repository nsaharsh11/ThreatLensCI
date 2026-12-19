# Offline verification for the vulnerability QA paper

The checks reconstruct both studies' prompts from [Appendix A](../../paper/verdicts_tmlr/TMLR_MASTER.md), compare archived replies with the source exports and verify the reported contrasts. No network, credentials or generation are involved. The Study 1 notebook is read as JSON and its case list is decoded as a literal. The frozen scoring functions from v3 run on stored text only.

- [Corrections](corrections.diff) records the targeted manuscript edits against the author's text, retaining concurrent introduction edits.
- [Final report](reports/verified/table_checks.md), [aggregates](reports/verified/evidence.json) and [input digests](reports/verified/inputs.json) correspond to the checked manuscript. The earlier phase2 directory records the first pass before the final introduction correction.
- The report excludes raw responses, readers' identities, keys and source documents.

## Run from the repository root in PowerShell

Use a working Python 3.12 interpreter. The full check requires markdown-it-py for Markdown structure. It can use the pure-Python package already present in the project environment. The verification run used Python 3.12.16 because the investigation environment's base interpreter was missing.

```
$python = "$env:APPDATA/uv/python/cpython-3.12.16-windows-x86_64-none/python.exe"
& $python -B -m unittest discover -s research/verdicts_v4/tests
& $python -B research/verdicts_v4/reproduce.py --out research/verdicts_v4/reports/new-check
```

Choose an empty output directory on every run. To include the full archive replay in the test suite, set `$env:VERDICTS_ARCHIVE_TEST = '1'` before running unittest. The replay takes a few seconds on the current machine.

## Interpreting failures

A digest failure means a local input differs from the recorded bytes. Check provenance and line endings before considering any change to a pin. A prompt mismatch points to the archived case or a changed literal template. A contrast or table discrepancy requires checking the denominator, comparison direction, rounding and condition labels. Preserve unexpected findings and investigate them before revising claims.

The checker covers the two current studies. When adding a study, extend the expected heading, caption and table lists separately. Keep the historical fixtures fixed. Markdown rendering checks document structure, not final LaTeX typesetting or semantic correctness. Human annotation and any new inference are outside this package.

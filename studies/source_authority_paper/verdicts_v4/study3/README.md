# Source-authority extension

The local protocol and code distinguish the four-case hosted pilot from a larger design exercised only on artificial responses. The original manuscript and earlier result archives remain unchanged.

## Offline reproduction

From the repository root on this machine, use the working Python 3.12.16 interpreter. The tests and scoring scripts below make no inference calls.

```powershell
$python = "$env:APPDATA/uv/python/cpython-3.12.16-windows-x86_64-none/python.exe"
$dir = "research/verdicts_v4/study3"
& $python -B -m unittest discover -s $dir
& $python -B "$dir/runner.py" verify
& $python -B "$dir/pilot.py"
& $python -B "$dir/archived_control.py"
& $python -B "$dir/retrospective.py"
& $python -B "$dir/power.py"
```

The power simulation uses NumPy. Pilot replay needs the private local JSONL archives in run/. They are ignored by Git. Keep the local records and reply archives separate from public release materials. Back them up privately with the protocol, case files and lock. Use the hashes in run/summary.json for verification. Never run acquisition or hosted inference as part of a replay.

The integration script writes EXTENSION.md and TMLR_EXTENDED.md next to the master and rebuilds run/summary.json. Review any manual changes to these generated files before regenerating. The original publication text, wording, images and study findings stay in TMLR_MASTER.md. The additions sit before the discussion. All statements about human review remain pending.

## Evidence boundaries

- The original archive inventory was entirely affected after exclusions. The bounded public draw produced four balanced fresh cases. Exact exposures and acquisition limits are in ACQUISITION_REPORT.json. No publisher corpus was sent to a model. The model inputs were templated public status statements and synthetic notes.
- The new analysis of 84 original cases contrasts plain prompts with authority prompts, separately under neutral and conflicting evidence. The Groq pilot uses a neutral vendor-mention prefix instead. Differences across studies cannot be attributed to a particular model or manipulation.
- The full factorial generator and analyzer support 30 primary and 16 alternate-prefix presentations per case per model. No hosted alternate-prefix panel or second vendor study was run. The six historical wordings vary the note, not the prefix.
- Planning scenarios simulate groups of two identical cases, three fixed models, shared group-level correct/incorrect changes, and independent changes across the two evidence contexts. The probability of a negative change is assumed to be 0.10 on conflict and 0.05 on neutral notes. The mean neutral change is zero. Each simulated model shares the first model's flip with probability 0.25 or 0.75 at the group level, otherwise draws independently. The decision requires a lower percentile bound above five points and a positive absolute conflict gain. Each scenario uses 800 trials and 500 bootstrap draws. These are hypothetical operating characteristics, not achieved power or a guarantee about a future cohort. No sample-size or significance claim is made for the pilot.
- The two Groq services are in the same family and can change over time. The local lock records requested model IDs, not immutable provider weights. Visible output replay reproduces scoring, not necessarily generation. The authorization covered this run only. Do not reuse exposed tokens.

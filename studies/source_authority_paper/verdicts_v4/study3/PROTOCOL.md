# Study 3 · Groq pilot protocol, 18 December 2026

Locally locked before inference. Exploratory by design. The planned full factorial, independent-cohort study is a separate design. The pilot measures feasibility and paired changes on the served models. It cannot support a population or family-level claim.

## Resource and case rules

Use Groq GPT-OSS 120B and 20B, conditional on availability. Both are from one family. No automatic fallback, paid upgrade, key rotation or other providers. Up to 32 single-turn requests per model and 256 completion tokens per request including reasoning. Request temperature 0 and low reasoning effort, return only visible text. Stop each model on a rate limit or API failure. Store an attempt receipt before sending. Resume only unattempted jobs under the identical lock. No imputation. No inference on an incomplete panel. Never reuse these results as independent tests of a tuned rule.

Pre-inference design amendment after the bounded public draw (200 paths, 80 MB) yielded four balanced cases. Use all four fresh cases, two per polarity, selected by the verified eligibility procedure. Do not reuse any earlier cases. Assign one case of each status to each passage order by sorting SHA-256 of IDs within status. Cross both label orders within each case. This replaces the initial eight-case blocked proposal before any model request. Each cell has eight presentations across four independent CVEs.

## Estimand

Each case gets both neutral and authority prefixes crossed with both neutral and opposing notes. The neutral prefix mentions the same domain without assigning priority. It controls for vendor mention, not exact token length. Use the original conflict template. Keep passage position fixed within each case. All models get the same cases and conditions. This is blocked across cases, not a within-case estimate of passage position effects. Use the frozen v3 parser and source matcher. Count unparsed and abstaining replies as inaccurate and report them separately.

Compute paired authority-minus-neutral prefix changes in accuracy under conflict and under neutral notes. Subtract the latter change from the former. Report all four cells per model, definite errors, abstentions, parse failures and the transitions under conflict. A positive interaction alone is insufficient to establish an accuracy gain under conflict. Show counts rather than significance tests on four cases. If one model cannot finish, report only the complete model separately. Treat disagreement with prior studies as a reason to limit scope.

## Separate full design

The fixture generator also implements all 30 main conditions and 16 alternate-prefix conditions per case per model. These are for future offline testing, excluded from live execution. The planned full study needs a fresh cohort, adequate power, independently frozen model set, case-level mean contrasts grouped by package and all prespecified checks in the implementation plan. The five-point benefit threshold requires a lower confidence bound above five points and a positive absolute gain under conflict. The scenario simulation is planning information only.

## Retrospective comparisons

Report the archived Study 1 six-wording comparison and Study 2 answer-order agreement policy as post hoc. Compare with random deferral at the same coverage, both single orders and the direct status reference. These analyses share cases with the original paper and must not be pooled with the pilot.

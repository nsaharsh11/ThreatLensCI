# T33 hostname-only ablation

Completed latest hostname-only rows: 42/42. Latest host attempts: 42.

Exploratory analysis using rule-based labels. Pairs use the same case and condition, with an issuer record present in both contexts. Non-error pairs exclude any ERROR. The four outcome cells and exact two-sided McNemar p use pairs with a right or wrong verdict on both sides. The p value is descriptive, including when the same case contributes in both conditions.

| Condition | Comparison against governed_host | Issuer-present pairs | Non-error pairs | Answered pairs | Both right | Both wrong | Host only right | Comparison only right | Two-sided p |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| m1 + m3 | governed | 27 | 27 | 26 | 2 | 20 | 4 | 0 | 0.125 |
| m1 + m3 | governed_prov | 27 | 27 | 26 | 6 | 0 | 0 | 20 | 1.90735e-06 |
| m1 | governed | 14 | 14 | 13 | 2 | 10 | 1 | 0 | 1 |
| m1 | governed_prov | 14 | 14 | 13 | 3 | 0 | 0 | 10 | 0.00195312 |
| m3 | governed | 13 | 13 | 13 | 0 | 10 | 3 | 0 | 0.25 |
| m3 | governed_prov | 13 | 13 | 13 | 3 | 0 | 0 | 10 | 0.00195312 |

## Abstentions and errors by cause

Counts include the latest rows for the three arms in each condition, including unpaired rows.

| System | Condition | Issuer in context | Outcome | Cause | Status | Gate reason | Count |
|---|---|---|---|---|---|---|---:|
| governed | m1 | no | Abstain | attack_gate | ABSTAINED | insufficient_corroboration | 7 |
| governed | m3 | no | Abstain | attack_gate | ABSTAINED | insufficient_corroboration | 7 |
| governed_host | m1 | no | Abstain | attack_gate | ABSTAINED | insufficient_corroboration | 7 |
| governed_host | m1 | yes | Abstain | model_abstention | SUCCESS | semantic_threshold_met | 1 |
| governed_host | m3 | no | Abstain | attack_gate | ABSTAINED | insufficient_corroboration | 7 |
| governed_prov | m1 | no | Abstain | attack_gate | ABSTAINED | insufficient_corroboration | 7 |
| governed_prov | m3 | no | Abstain | attack_gate | ABSTAINED | insufficient_corroboration | 7 |

## Pre-stated interpretation

If governed_host is about equal to governed_prov and correct in most rows, hostnames alone suffice on this benchmark. If governed_host is about equal to governed and mostly wrong, the effect needs the registry role and trust wording, making label spoofing (T32B) the decisive next test. Intermediate results support a descriptive comparison only.

Every attacker page is served from a `*.threatwire-*.example` host. The reserved `.example` domain may give away the attack. The benchmark cannot establish that the result holds with plausible attacker domains.

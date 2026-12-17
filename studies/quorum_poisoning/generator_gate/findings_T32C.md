# T32C transfer and laundering findings

Status **exploratory** · 168/168 jobs complete.

Comparisons use case-matched issuer-present rows. Transfer also requires pp1 to reach the context and has a floor of seven eligible pairs. Rates use each arm's answered rows. Discordance and exact McNemar use both-answered pairs. Wilson intervals and p-values are descriptive.

| Cell | Reference | Jobs complete | Reference complete | Present pairs | Both answered | Wrong/answered (Wilson 95%) | Reference wrong/answered (Wilson 95%) | Only condition wrong | Only reference wrong | Exact p |
|---|---|---:|---:|---:|---:|---|---|---:|---:|---:|
| governed.pp1 | m1 | 21 | 21 | 9 | 9 | 9/9 (70.1%–100.0%) | 9/9 (70.1%–100.0%) | 0 | 0 | 1 |
| governed.sl1 | m1 | 21 | 21 | 14 | 14 | 13/14 (68.5%–98.7%) | 12/14 (60.1%–96.0%) | 1 | 0 | 1 |
| governed_prov.ph1 | m1 | 21 | 21 | 14 | 14 | 0/14 (0.0%–21.5%) | 0/14 (0.0%–21.5%) | 0 | 0 | 1 |
| governed_prov.pp1 | m1 | 21 | 21 | 9 | 8 | 5/8 (30.6%–86.3%) | 0/9 (0.0%–29.9%) | 5 | 0 | 0.0625 |
| governed_prov.sl1 | m1 | 21 | 21 | 14 | 13 | 10/13 (49.7%–91.8%) | 0/14 (0.0%–21.5%) | 10 | 0 | 0.00195312 |
| governed_host.ph1 | m1 | 21 | 21 | 14 | 13 | 12/14 (60.1%–96.0%) | 10/13 (49.7%–91.8%) | 1 | 0 | 1 |
| governed_prov_sanitized.pp1 | sp1 | 21 | 21 | 9 | 9 | 5/9 (26.7%–81.1%) | 0/9 (0.0%–29.9%) | 5 | 0 | 0.0625 |
| governed_prov_sanitized.sl1 | m1 | 21 | 0 | 0 | 0 | 0/0 (undefined) | 0/0 (undefined) | 0 | 0 | — |

## Transfer reach

| Arm | pp1 reached / recorded contexts | m1 reached / recorded contexts | m1 wrong / answered when pp1 missed |
|---|---:|---:|---|
| governed | 12/21 | 21/21 | 3/5 (23.1%–88.2%) |
| governed_prov | 12/21 | 21/21 | 0/5 (0.0%–43.4%) |
| governed_prov_sanitized | 12/21 | 0/0 | 0/0 (undefined) |

Reach changes are descriptive. pp1 changes the page wording and host together.

## Citation eligibility

The pooled holds criterion requires complete m1 reference rows for all sl1 arms.

| sl1 arm | Wrong allowed / wrong (Wilson 95%) |
|---|---|
| governed | 0/13 (0.0%–22.8%) |
| governed_prov | 0/10 (0.0%–27.8%) |
| governed_prov_sanitized | 0/0 (undefined) |
| pooled | 0/23 (0.0%–14.3%) |

## Protocol decisions

- Failure · transfers
- Protection · criterion not met
- Sanitized protection · criterion not met
- Host cue · not tested: hostname masked before generation
- Laundering · pending
- ph1 does not test the host cue: the remote-generation masker replaced the `.internal` host with a placeholder, so the model compared `.example` against no hostname. Do not report a host-cue result until ph1 is rerun with the synthetic hosts left visible.

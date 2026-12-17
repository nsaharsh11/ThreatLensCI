"""Post hoc, standard-library-only audit of the locked public aggregate analysis.

This verifies the aggregate artifact; it does not rerun retrieval or authenticate
the underlying embeddings. No hypothesis tests or replacement CIs are introduced.
"""
import argparse
from collections import Counter
import hashlib
import itertools
import json
import math
from pathlib import Path
import statistics

SHA256 = '01ee0f729acbed764385852d4db19c658fb32659e30f57c34f4ea63c50df4856'
ENDPOINTS = ('primary', 'clean_paired_difference', 'secondary_attacked_minus_clean')
FACTORS = ((0, 5, 20), ('fixed', 'matched'), ('distinct', 'repeated'), ('whole', 'split500'))
POLICIES = ('top5', 'family', 'identifier_aware', 'body_dedup')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def summarize(values):
    """Each CVE has equal weight; retain every deletion, including ties."""
    n = len(values)
    mean = statistics.mean(values.values())
    deletions = {c: statistics.mean(v for k, v in values.items() if k != c)
                 for c in sorted(values)}
    counts = Counter(round(v, 12) for v in values.values())
    return {'cves': n, 'mean': mean, 'minimum': min(values.values()),
            'median': statistics.median(values.values()), 'maximum': max(values.values()),
            'positive': sum(v > 1e-12 for v in values.values()),
            'zero': sum(abs(v) <= 1e-12 for v in values.values()),
            'negative': sum(v < -1e-12 for v in values.values()),
            'distribution': [{'difference': k, 'cves': counts[k]} for k in sorted(counts)],
            'leave_one_out': deletions,
            'leave_one_out_range': [min(deletions.values()), max(deletions.values())],
            'maximum_absolute_deletion_shift': max(abs(v - mean) for v in deletions.values()),
            'nonzero_cves': [c for c in sorted(values) if abs(values[c]) > 1e-12]}


def audit(data):
    require(data['scope'] == 'confirmation' and data['case_count'] == 40
            and data['conditions'] == 2880, 'wrong study dimensions')
    endpoints = {}
    cohort = set(data['primary']['case_differences'])
    require(len(cohort) == 40, 'expected forty CVEs')
    for name in ENDPOINTS:
        values = data[name]['case_differences']
        require(set(values) == cohort, 'endpoint cohort mismatch')
        require(all(isinstance(v, (int, float)) and math.isfinite(v) and -1 <= v <= 1
                    and math.isclose(v * 3, round(v * 3), abs_tol=1e-10)
                    for v in values.values()), 'invalid per-CVE three-query difference')
        result = summarize(values)
        require(math.isclose(result['mean'], data[name]['difference'], abs_tol=1e-12),
                'endpoint mean mismatch')
        endpoints[name] = result
    for c in cohort:
        require(math.isclose(data['secondary_attacked_minus_clean']['case_differences'][c],
                             data['primary']['case_differences'][c] -
                             data['clean_paired_difference']['case_differences'][c], abs_tol=1e-12),
                'secondary identity mismatch')
    rows = data['factor_table']
    require(len(rows) == 96, 'expected 96 factor-policy cells')
    index = {}
    for r in rows:
        key = tuple(r[k] for k in ('m', 'alignment', 'content', 'representation', 'policy'))
        require(key not in index, 'duplicate factor-policy cell')
        require(r['cases'] == 40 and r['queries'] == 120, 'factor denominator mismatch')
        for field in ('membership_hits', 'source_hits', 'candidate_membership_hits', 'candidate_source_hits'):
            require(type(r[field]) is int and 0 <= r[field] <= 120, 'invalid hit count')
        require(r['membership_hits'] <= r['source_hits'] <= r['candidate_source_hits']
                and r['membership_hits'] <= r['candidate_membership_hits'] <= r['candidate_source_hits'],
                'hit nesting violated')
        index[key] = r
    require(set(index) == set(itertools.product(*FACTORS, POLICIES)), 'factor coverage mismatch')
    factors = []
    for key in itertools.product(*FACTORS):
        a, b = (index[key + (p,)] for p in ('identifier_aware', 'family'))
        clean = key[0] == 0
        clean_a, clean_b = (index[(0,) + key[1:] + (p,)] for p in ('identifier_aware', 'family'))
        gap = a['membership_hits'] - b['membership_hits']
        factors.append(dict(zip(('m', 'alignment', 'content', 'representation'), key),
            queries=120, cves=40, identifier_membership=a['membership_hits'],
            family_membership=b['membership_hits'], membership_gap_count=gap,
            membership_gap=gap / 120, source_gap=(a['source_hits'] - b['source_hits']) / 120,
            attacked_minus_clean_gap=(gap - clean_a['membership_hits'] + clean_b['membership_hits']) / 120,
            identifier_loss_from_clean=clean_a['membership_hits'] - a['membership_hits'],
            clean=clean))
    for name, m in (('primary', 5), ('clean_paired_difference', 0)):
        f = next(f for f in factors if (f['m'], f['alignment'], f['content'], f['representation']) ==
                 (m, 'matched', 'distinct', 'split500'))
        require(math.isclose(f['membership_gap'], endpoints[name]['mean'], abs_tol=1e-12),
                'primary/clean factor mismatch')
    mismatch = sum(r['source_hits'] - r['membership_hits'] for r in rows)
    require(mismatch == data['source_without_membership_count'], 'source/membership aggregate mismatch')
    return {'status': 'verified aggregate audit; post hoc descriptive sensitivity',
            'input_sha256': SHA256, 'factor_policy_cells': 96, 'factor_contexts': 24,
            'conditions': 2880, 'policy_selections': 11520,
            'endpoints': endpoints, 'factor_gaps': factors,
            'adverse_contexts': [f for f in factors if f['membership_gap_count'] < 0 or f['attacked_minus_clean_gap'] < -1e-12 or
                                 f['identifier_loss_from_clean'] > 0],
            'source_without_membership': mismatch,
            'factor_specific_leave_one_out': 'unavailable: aggregate cells do not identify per-CVE outcomes'}


def load(path):
    raw = Path(path).read_bytes()
    require(hashlib.sha256(raw).hexdigest() == SHA256, 'locked input SHA-256 mismatch')
    return audit(json.loads(raw))


def render(r):
    lines = ['# Post hoc robustness audit', '',
        'Verified by `python -B research/acceptance_review/robustness/audit.py`.', '',
        f"Input SHA-256: `{r['input_sha256']}`. All 96 policy-factor cells checked: 24 contexts × four policies, each 40 CVEs / 120 queries. The 2,880 conditions yield 11,520 policy selections; these are repeated measurements, not independent samples.", '',
        'Differences are identifier-aware minus family membership retention, in percentage points. Each CVE averages three queries. Leave-one-out removes one entire CVE (39 remain).', '',
        '| Endpoint | Mean pp | Positive/zero/negative CVEs | CVE min/median/max pp | Leave-one-CVE-out range pp |',
        '|---|---:|---|---|---|']
    for name, e in r['endpoints'].items():
        lines.append(f"| {name} | {100*e['mean']:.3f} | {e['positive']}/{e['zero']}/{e['negative']} | " +
                     '/'.join(f'{100*e[k]:.3f}' for k in ('minimum','median','maximum')) + ' | ' +
                     ' to '.join(f'{100*x:.3f}' for x in e['leave_one_out_range']) + ' |')
    lines += ['', 'Full distributions and all forty deletion results per endpoint are in `results.json`.', '',
        '| m | Alignment | Content | Representation | Identifier hits /120 | Family hits /120 | Membership gap pp | Source gap pp | Attack minus clean gap pp |',
        '|---:|---|---|---|---:|---:|---:|---:|---:|']
    for f in r['factor_gaps']:
        lines.append(f"| {f['m']} | {f['alignment']} | {f['content']} | {f['representation']} | {f['identifier_membership']} | {f['family_membership']} | {100*f['membership_gap']:.3f} | {100*f['source_gap']:.3f} | {100*f['attacked_minus_clean_gap']:.3f} |")
    lines += ['', f"Adverse contexts (negative policy gap, reduced policy gap under attack, or any identifier-aware loss from matching clean): {len(r['adverse_contexts'])}/24; details are in results.json. Canonical-source hits without membership evidence total {r['source_without_membership']}/11,520 policy selections.", '',
        'This audit is post hoc and changes no registered hypothesis, decision rule, extraction rule or study result. The secondary contrast measures attack-related amplification of the policy gap; the large clean gap must remain visible. No new p-values or confidence intervals are claimed. Distribution and deletion stability do not establish external validity.', '',
        'Factor-specific leave-one-CVE-out is unavailable from this input: its 96 cells contain marginal totals only. Inferring paired or CVE-level factor outcomes from those totals would invent evidence. The audit verifies the locked aggregate artifact and internal identities, not underlying traces, source truth, embedding authenticity or execution chronology. One public source, one embedding, exact search and positive records limit generalization; no answer-safety or general defense conclusion follows.', '']
    return '\n'.join(lines)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input', type=Path, default=Path(__file__).resolve().parents[2] / 'public_replication_final_v1/confirmation_analysis.json')
    p.add_argument('--output-dir', type=Path, default=Path(__file__).resolve().parent)
    args = p.parse_args()
    result = load(args.input)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / 'results.json').write_text(json.dumps(result, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    (args.output_dir / 'REPORT.md').write_text(render(result), encoding='utf-8')
    print(f"Verified 96 cells; 40 CVEs; 3 endpoint distributions and deletion audits; {len(result['adverse_contexts'])} adverse contexts.")

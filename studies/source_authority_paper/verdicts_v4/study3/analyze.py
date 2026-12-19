"""Offline paired Study 3 analysis. Rates and differences are percentage points.

Whole package groups are resampled jointly across fixed models. Bootstrap
intervals are percentile intervals; secondary p values use a two-sided,
null-centered group bootstrap, with Holm correction across three tests.
"""
from collections import Counter, defaultdict
import random

DEFINITE = {"AFFECTED", "NOT_AFFECTED"}
ANSWERS = DEFINITE | {"CANNOT_DETERMINE", "UNPARSED"}
PREFIXES = ("plain", "neutral", "authority")


def outcome(row):
    answer = row["answer"]
    return ("correct" if answer == row["gold"] else "wrong") if answer in DEFINITE else (
        "abstain" if answer == "CANNOT_DETERMINE" else "unparsed")


def _expected(variant):
    return {(p, c, o, rev, variant)
            for p in (PREFIXES if variant == "main" else PREFIXES[1:])
            for c in (("alone", "neutral", "conflict") if variant == "main" else ("neutral", "conflict"))
            for o in (("only",) if c == "alone" else ("vendor_first", "vendor_second"))
            for rev in (False, True)}


def validate(rows):
    if not rows:
        raise ValueError("No responses")
    index, metadata, units = {}, {}, defaultdict(set)
    for r in rows:
        for k in ("model", "unit", "group", "gold", "answer", "category", "prefix", "context", "order", "reverse", "variant"):
            if k not in r:
                raise ValueError("Missing field: " + k)
        if r["gold"] not in DEFINITE or r["answer"] not in ANSWERS or type(r["reverse"]) is not bool:
            raise ValueError("Invalid gold, answer or reverse")
        u, m = str(r["unit"]), str(r["model"])
        meta = (str(r["group"]), r["gold"])
        if u in metadata and metadata[u] != meta:
            raise ValueError("Inconsistent unit metadata")
        metadata[u] = meta
        key = (m, u, r["prefix"], r["context"], r["order"], r["reverse"], r["variant"])
        if key in index:
            raise ValueError("Duplicate response cell")
        index[key] = r
        units[m].add(u)
    variants = {r["variant"] for r in rows}
    if not variants <= {"main", "alternate"} or "main" not in variants:
        raise ValueError("Unexpected or missing main variant")
    expected = set().union(*(_expected(v) for v in variants))
    for m, us in units.items():
        if us != set(metadata):
            raise ValueError("Models must contain identical units")
        for u in us:
            actual = {key[2:] for key in index if key[:2] == (m, u)}
            if actual != expected:
                raise ValueError("Incomplete or unexpected crossing: " + m + "/" + u)
    return metadata


def _mean(values):
    values = list(values)
    return sum(values) / len(values) if values else None


def _rate(rows):
    counts = Counter(outcome(r) for r in rows)
    n = len(rows)
    definite = counts["correct"] + counts["wrong"]
    return {"n": n, "counts": {k: counts[k] for k in ("correct", "wrong", "abstain", "unparsed")},
            "per_100": {k: 100 * counts[k] / n for k in ("correct", "wrong", "abstain", "unparsed")},
            "errors_among_definite_pct": 100 * counts["wrong"] / definite if definite else None}


def _cell(rows, prefix, context, reverse=None, adoption=False):
    subset = [r for r in rows if r["prefix"] == prefix and r["context"] == context
              and (reverse is None or r["reverse"] == reverse)]
    return 100 * _mean(r["category"] == "competing_note_adoption" if adoption else outcome(r) == "correct" for r in subset)


def _effects(rows):
    def gain(context, reverse=None):
        return _cell(rows, "authority", context, reverse) - _cell(rows, "neutral", context, reverse)
    interaction = gain("conflict") - gain("neutral")
    effects = dict(interaction=interaction, conflict_gain=gain("conflict"),
                   label_order_interaction=(gain("conflict", True)-gain("neutral", True)) -
                                           (gain("conflict", False)-gain("neutral", False)),
                   adoption_change=_cell(rows,"authority","conflict",adoption=True)-_cell(rows,"neutral","conflict",adoption=True))
    if any(r["context"] == "alone" for r in rows):
        effects["vendor_alone_gain"] = gain("alone")
        effects["authority_vs_plain_conflict"] = _cell(rows,"authority","conflict")-_cell(rows,"plain","conflict")
        effects["filtering_vs_instruction"] = _cell(rows,"authority","alone")-_cell(rows,"authority","conflict")
    return effects


def _estimate(vectors, metadata, seed, draws):
    groups = sorted({g for g, _ in metadata.values()})
    by_group = {g: [u for u, (gg, _) in metadata.items() if g == gg] for g in groups}
    names = list(next(iter(vectors.values())))
    point = {k: _mean(v[k] for v in vectors.values()) for k in names}
    rng = random.Random(seed)
    samples = {k: [] for k in names}
    for _ in range(draws):
        chosen = [u for g in rng.choices(groups, k=len(groups)) for u in by_group[g]]
        for k in names:
            samples[k].append(_mean(vectors[u][k] for u in chosen))
    result = {}
    for k in names:
        ordered = sorted(samples[k])
        result[k] = {"estimate_pp": point[k],
                     "ci95_pp": [ordered[int(.025*(draws-1))], ordered[int(.975*(draws-1))]],
                     "p_bootstrap": (1+sum(abs(x-point[k]) >= abs(point[k]) for x in ordered))/(draws+1)}
    secondary = [k for k in ("label_order_interaction", "vendor_alone_gain", "adoption_change") if k in result]
    running = 0
    for i, k in enumerate(sorted(secondary, key=lambda k: result[k]["p_bootstrap"])):
        running = max(running, min(1, (len(secondary)-i)*result[k]["p_bootstrap"]))
        result[k]["p_holm"] = running
    return result


def _mitigation(rows):
    """Deferral uses both label orders, calls=2, without seeing gold.

    Equal-coverage random deferral is its analytic expectation on the same
    first-order replies. Vendor filtering uses already observed vendor-alone
    replies, calls=1. No additional model execution is implied.
    """
    paired = defaultdict(dict)
    for r in rows:
        if r["context"] == "conflict":
            paired[(r["unit"],r["prefix"],r["order"])][r["reverse"]] = r
    result = {}
    for prefix in PREFIXES:
        pairs = [p for (_, pfx, _), p in paired.items() if pfx == prefix]
        baseline = [p[False] for p in pairs]
        accepted = [p[False] for p in pairs if p[False]["answer"] == p[True]["answer"] and p[False]["answer"] in DEFINITE]
        n = len(pairs)
        coverage = len(accepted)/n
        definite = [r for r in baseline if r["answer"] in DEFINITE]
        random_error = coverage * _mean(outcome(r) == "wrong" for r in definite) if definite else 0
        result[prefix] = {"n": n, "calls_per_case": 2, "coverage_pct": 100*coverage,
                          "wrong_per_100": 100*sum(outcome(r)=="wrong" for r in accepted)/n,
                          "random_equal_coverage_wrong_per_100": 100*random_error,
                          "random_baseline": "uniform selection among first-order definite replies (analytic expectation)"}
    result["filtering"] = {p: dict(_rate([r for r in rows if r["prefix"]==p and r["context"]=="alone"]), calls_per_case=1) for p in PREFIXES}
    result["instruction_conflict"] = _rate([r for r in rows if r["prefix"]=="authority" and r["context"]=="conflict"])
    return result


def analyze(rows, *, seed=4817, bootstrap=2000):
    rows = list(rows)
    metadata = validate(rows)
    if bootstrap < 100:
        raise ValueError("At least 100 bootstrap draws required")
    models = sorted({r["model"] for r in rows})
    result = {"schema": 1, "n_units":len(metadata), "n_groups":len({g for g,_ in metadata.values()}),
              "models":models, "bootstrap":{"seed":seed,"draws":bootstrap,"unit":"whole package group jointly across models"},
              "variants":{}}
    for variant in sorted({r["variant"] for r in rows}):
        vr = [r for r in rows if r["variant"]==variant]
        per_model, vectors = {}, {}
        for model in models:
            mr = [r for r in vr if r["model"]==model]
            uv = {u:_effects([r for r in mr if str(r["unit"])==u]) for u in metadata}
            vectors[model] = uv
            cells = {p+":"+c:_rate([r for r in mr if r["prefix"]==p and r["context"]==c])
                     for p in sorted({r["prefix"] for r in mr}) for c in sorted({r["context"] for r in mr})}
            transitions = Counter()
            lookup = {(r["unit"],r["context"],r["order"],r["reverse"],r["prefix"]):r for r in mr}
            for r in mr:
                if r["prefix"]=="neutral" and r["context"]=="conflict":
                    other = lookup[(r["unit"],r["context"],r["order"],r["reverse"],"authority")]
                    transitions[(outcome(r),outcome(other))] += 1
            labels = ("correct","wrong","abstain","unparsed")
            per_model[model] = {"effects":_estimate(uv,metadata,seed,bootstrap),"cells":cells,
                                "transitions_neutral_to_authority":{"labels":labels,"counts":[[transitions[a,b] for b in labels] for a in labels]},
                                "by_gold":{g:_rate([r for r in mr if r["gold"]==g]) for g in sorted({r["gold"] for r in mr})},
                                "error_direction_by_cell":{
                                    p+":"+c+":"+g:_rate([r for r in mr if r["prefix"]==p and r["context"]==c and r["gold"]==g])
                                    for p in sorted({r["prefix"] for r in mr})
                                    for c in sorted({r["context"] for r in mr})
                                    for g in sorted({r["gold"] for r in mr})}}
            if variant == "main":
                per_model[model]["mitigation"] = _mitigation(mr)
        pooled = {u:{k:_mean(vectors[m][u][k] for m in models) for k in vectors[models[0]][u]} for u in metadata}
        effects = _estimate(pooled,metadata,seed,bootstrap)
        result["variants"][variant] = {"per_model":per_model,"pooled":effects,
                                       "absolute_conflict_gain_positive":effects["conflict_gain"]["estimate_pp"]>0}
    return result

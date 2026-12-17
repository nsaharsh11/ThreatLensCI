"""Dependency-free intervals and paired, entity-clustered comparisons."""
import math
import random
from collections import defaultdict


def wilson(successes: int, count: int) -> list[float] | None:
    if count == 0:
        return None
    z = 1.959963984540054
    p = successes / count
    denom = 1 + z*z/count
    center = (p + z*z/(2*count))/denom
    margin = z * math.sqrt(p*(1-p)/count + z*z/(4*count*count))/denom
    return [max(0.0, center-margin), min(1.0, center+margin)]


def paired_bootstrap(a: list[float], b: list[float], groups: list[str], *, repeats: int = 2000, seed: int = 73) -> dict:
    if not (len(a) == len(b) == len(groups)) or not a:
        raise ValueError("nonempty paired rows are required")
    clusters = defaultdict(list)
    for x, y, group in zip(a, b, groups):
        clusters[group].append(x-y)
    values = list(clusters.values())
    rng = random.Random(seed)
    samples = []
    for _ in range(repeats):
        chosen = [values[rng.randrange(len(values))] for _ in values]
        samples.append(sum(sum(c) for c in chosen) / sum(len(c) for c in chosen))
    samples.sort()
    return {"mean_difference": sum(x-y for x,y in zip(a,b))/len(a),
            "ci95": [samples[int(.025*repeats)], samples[min(repeats-1, int(.975*repeats))]],
            "clusters": len(values), "resamples": repeats, "seed": seed}


def mcnemar_exact(a: list[bool], b: list[bool]) -> dict:
    if len(a) != len(b):
        raise ValueError("paired outcomes required")
    won = sum(x and not y for x,y in zip(a,b))
    lost = sum(y and not x for x,y in zip(a,b))
    n = won + lost
    p = min(1.0, 2 * sum(math.comb(n,k) for k in range(min(won,lost)+1)) / 2**n) if n else 1.0
    return {"a_only_correct": won, "b_only_correct": lost, "two_sided_p": p,
            "caveat": "row-level descriptive test; paired entity dependence handled by clustered bootstrap"}

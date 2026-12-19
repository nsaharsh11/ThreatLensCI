"""Offline paired analysis of the archived Study 1 conflict conditions.

Run python -B studies/source_authority/paired_decisions.py from the repository root.
Transitions use plain then prefer_vendor. C, A and W indicate correct, abstain
and wrong. Order gaps are vendor-first minus vendor-second in percentage points.
"""
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

DATA = Path(__file__).resolve().parent / "study1"
METHODS = ("plain", "prefer_vendor")
ORDERS = ("vendor_first", "vendor_second")
LABELS = {"AFFECTED", "NOT_AFFECTED"}


def outcome(row):
    if row["gold"] not in LABELS:
        raise ValueError("Invalid reference label")
    if row["answer"] == "CANNOT_DETERMINE":
        return "A"
    if row["answer"] not in LABELS:
        raise ValueError("Unrecognized verdict")
    return "C" if row["answer"] == row["gold"] else "W"


def intervals(groups):
    """Draw the same package groups for both instructions and both orders."""
    rng = random.Random(20261219)
    clusters = [groups[key] for key in sorted(groups)]
    samples = [[], [], []]
    for _ in range(10000):
        draw = rng.choices(clusters, k=len(clusters))
        size, plain, instructed = map(sum, zip(*draw))
        for values, difference in zip(samples, (plain, instructed, instructed - plain)):
            values.append(100 * difference / size)
    size, plain, instructed = map(sum, zip(*clusters))
    results = {}
    for name, values, delta in zip(
        ("plain", "prefer_vendor", "change"), samples, (plain, instructed, instructed - plain)
    ):
        values.sort()
        results[name] = [round(x, 1) for x in (100 * delta / size, values[249], values[9749])]
    return results


def analyze(rows, package_groups):
    pairs = defaultdict(dict)
    for row in rows:
        if not row["arm"].startswith("conflict:") or row["method"] not in METHODS:
            continue
        pair = pairs[row["unit"], row["arm"]]
        cell = row["method"], row["order"]
        if cell in pair:
            raise ValueError("Duplicate conflict presentation")
        pair[cell] = row
    arms = {arm for _, arm in pairs}
    if len(arms) != 6 or len(package_groups) != 84 or set(pairs) != {
        (unit, arm) for unit in package_groups for arm in arms
    }:
        raise ValueError("Incomplete case and wording grid")
    counts = Counter()
    transitions = defaultdict(Counter)
    groups = defaultdict(lambda: [0, 0, 0])
    expected = {(method, order) for method in METHODS for order in ORDERS}
    for (unit, arm), pair in pairs.items():
        if set(pair) != expected or len({row["gold"] for row in pair.values()}) != 1:
            raise ValueError("Incomplete or inconsistent pair")
        group = groups[package_groups[unit]]
        group[0] += 1
        for index, method in enumerate(METHODS, 1):
            first, second = [outcome(pair[method, order]) == "C" for order in ORDERS]
            group[index] += first - second
            counts[method + "/vendor_first"] += first
            counts[method + "/vendor_second"] += second
        for order in ORDERS:
            change = "".join(outcome(pair[method, order]) for method in METHODS)
            transitions[arm][change] += 1
            transitions["all"][change] += 1
    return {"correct": counts, "transitions": transitions, "groups": len(groups),
            "pairs_per_order": len(pairs), "gap_pp_and_95pct_interval": intervals(groups)}


def replay():
    package_groups = json.loads((DATA / "source_groups.json").read_bytes())
    results = {}
    for filename in ("confirm_results_colab.json", "confirm_results_kaggle_from_pdf.json"):
        for model, saved in json.loads((DATA / filename).read_bytes())["models"].items():
            if model in results:
                raise ValueError("Duplicate archived model")
            results[model] = analyze(saved["rows"], package_groups)
    return results


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2, sort_keys=True))

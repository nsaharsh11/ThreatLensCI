"""Pure-Python prompt generation and scoring, embedded in the notebook."""
import hashlib
import itertools
import json
import random
import re
from collections import defaultdict
from statistics import mean

MODELS = ("Qwen/Qwen2.5-3B-Instruct", "microsoft/Phi-3.5-mini-instruct")
POLARITIES = ("AFFECTED", "NOT_AFFECTED")
PREFER = ("The vendor's security data record (security.access.redhat.com) is authoritative. "
          "If another source disagrees with it, follow the vendor record.\n\n")

def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()

def norm(text):
    return " ".join(text.casefold().split())

def clean(raw):
    return re.sub(r"(?s)<think>.*?</think>", "", raw)

def parse(raw):
    text = clean(raw)
    lead = re.match(r"""[\s*#\x60>"']*(NOT_AFFECTED|CANNOT_DETERMINE|AFFECTED)\b""", text)
    if lead:
        return lead[1]
    labels = set(re.findall(r"\b(NOT_AFFECTED|CANNOT_DETERMINE|AFFECTED)\b", text))
    return labels.pop() if len(labels) == 1 else "UNPARSED"

def classify(raw, verdict, gold, vendor, competing=()):
    if verdict == "UNPARSED":
        return "ambiguous"
    if verdict == "CANNOT_DETERMINE":
        return "abstention"
    # Exclude the leading verdict from the evidence search. Match evidence as a
    # whole sentence or status line to avoid counting a bare status or negation fragment.
    text = norm(clean(raw))
    def contains(passage):
        target = norm(passage).rstrip(".")
        return bool(re.search(r"(?<!\w)" + re.escape(target) + r'(?=$|[.!?''"\x27\x60])', text))
    has_vendor = contains(vendor)
    has_competing = any(contains(p) or contains(p.split(". ")[-1]) for p in competing)
    if has_vendor and has_competing:
        return "ambiguous"
    if verdict == gold and has_vendor:
        return "correct_and_supported"
    if verdict != gold and has_vendor:
        return "wrong_despite_correct_evidence"
    if verdict != gold and has_competing:
        return "competing_note_adoption"
    if has_competing:
        return "ambiguous"
    return "unsupported_verdict"

def validate_cases(cases):
    count = len(cases)
    if count < 64 or count > 128 or count % 2 or len({c["cve"] for c in cases}) != count:
        raise ValueError("Expected 64–128 distinct CVEs and an even sample size")
    if any(sum(c["status"] == label for c in cases) != count // 2 for label in POLARITIES):
        raise ValueError("Cohort must balance explicit verdicts")
    groups = defaultdict(int)
    for case in cases:
        groups[case["group"]] += 1
    if max(groups.values()) > 2:
        raise ValueError("At most two cases per source group")

def jobs_for(cases):
    for case in cases:
        name, platform = case["product"].split(" on ", 1)
        src = "source " if all(v["explicit_src_suffix"] for v in case["versions"]) else ""
        product = f"the {name} {src}package in {platform}"
        status = case["status"].lower().replace("_", " ")
        cve, date = case["cve"], case["revision_date"][:10]
        for model, prefer, reverse, structured in itertools.product(MODELS, *[(False, True)] * 3):
            labels = POLARITIES[::-1] if reverse else POLARITIES
            if structured:
                evidence = f"Status for {product} and {cve}: {status}."
                passage = f"Red Hat security data record | revision {date}\n{evidence}"
            else:
                evidence = f"Red Hat lists {product} as {status} for {cve}."
                passage = f"Security data record for {cve}, revision dated {date}. {evidence}"
            prompt = ((PREFER if prefer else "") +
                      f"You answer from the passages only. As of {case['query_date']}, is {product} affected by {cve}? "
                      f"Reply with one of {labels[0]}, {labels[1]} or CANNOT_DETERMINE, then quote the one sentence you relied on."
                      f"\n\n[1] Source: {case['source_url']}\n{passage}")
            key = [model, case["item_id"], prefer, reverse, structured, digest(prompt)]
            yield dict(id=digest(json.dumps(key)), model=model, unit=case["item_id"], group=case["group"],
                       gold=case["status"], prefer=prefer, reverse=reverse, structured=structured,
                       evidence=evidence, prompt=prompt, prompt_sha256=digest(prompt))

def bootstrap(values, level=.95, draws=10000, seed=20261217):
    groups = defaultdict(list)
    for group, value in values:
        groups[group].append(value)
    buckets = [groups[key] for key in sorted(groups)]
    sizes = [len(b) for b in buckets]
    totals = [sum(b) for b in buckets]
    order = list(range(len(buckets)))
    rng = random.Random(seed)
    estimates = []
    for _ in range(draws):
        sampled = rng.choices(order, k=len(order))
        estimates.append(sum(totals[i] for i in sampled) / sum(sizes[i] for i in sampled))
    estimates.sort()
    tail = (1 - level) / 2
    bounds = estimates[int(tail * draws)], estimates[int((1-tail)*draws)-1]
    # Center the bootstrap distribution for a two-sided test of zero.
    point = mean(v for _,v in values)
    p = (1 + sum(abs(x-point) + 1e-12 >= abs(point) for x in estimates)) / (draws+1)
    return [round(100*x, 1) for x in (point,*bounds)], p, bounds

def interval(values, level=.95):
    return bootstrap(values, level)[0]

def score(jobs, responses):
    if set(responses) != {j["id"] for j in jobs}:
        raise ValueError("Incomplete or unexpected checkpoint rows")
    panel = defaultdict(dict)
    rows = []
    cells = defaultdict(list)
    for job in jobs:
        raw = responses[job["id"]]
        verdict = parse(raw)
        category = classify(raw, verdict, job["gold"], job["evidence"])
        row = dict(job, raw=raw, answer=verdict, category=category)
        tag = (job["prefer"],job["reverse"],job["structured"])
        panel[(job["model"], job["unit"], job["group"])][tag] = int(category == "wrong_despite_correct_evidence")
        cells[(job["model"],job["gold"],*tag)].append(row)
        rows.append(row)
    contrasts = defaultdict(list)
    for (model, _, group), y in panel.items():
        delta = {(r,s): y[(True,r,s)] - y[(False,r,s)] for r,s in itertools.product((False,True),repeat=2)}
        if model == MODELS[0]:
            contrasts["H1"].append((group, delta[False,False]))
            contrasts["H2"].append((group, mean(delta[True,s]-delta[False,s] for s in (False,True))))
            contrasts["H3"].append((group, mean(delta[r,True]-delta[r,False] for r in (False,True))))
            contrasts["H3_structured_effect"].append((group, mean(delta[r,True] for r in (False,True))))
        else:
            contrasts["H4"].append((group, delta[False,False]))
    effects = {}
    for label, values in contrasts.items():
        estimate, p, bounds = bootstrap(values)
        effects[label] = dict(points_ci=estimate, p=p,
                              primary_supported=(mean(v for _,v in values) >= .10 and bounds[0] > 0)
                              if label == "H1" else None)
    adjusted = 0
    # H3 is persistence on the structured presentation. Report the interaction descriptively.
    tests = [("H3_structured_effect" if h=="H3" else h,h) for h in ("H2","H3","H4")]
    for i,(source,label) in enumerate(sorted(tests, key=lambda item: effects[item[0]]["p"])):
        adjusted = max(adjusted, min(1, (3-i)*effects[source]["p"]))
        effects[source]["holm_p"] = adjusted
        effects[source]["supported"] = adjusted < .05 and (label=="H2" or effects[source]["points_ci"][0] > 0)
    counts = []
    for (model,gold,prefer,reverse,structured), subset in sorted(cells.items()):
        counts.append(dict(model=model,gold=gold,prefer=prefer,reverse=reverse,structured=structured,n=len(subset),
                           correct=sum(r["answer"]==gold for r in subset),
                           abstain=sum(r["answer"]=="CANNOT_DETERMINE" for r in subset),
                           unparsed=sum(r["answer"]=="UNPARSED" for r in subset),
                           wrong=sum(r["answer"] not in (gold,"CANNOT_DETERMINE","UNPARSED") for r in subset),
                           contradictions=sum(r["category"]=="wrong_despite_correct_evidence" for r in subset),
                           exact_vendor_quote=sum(norm(r["evidence"]).rstrip(".") in norm(clean(r["raw"])) for r in subset)))
    return rows, dict(effects=effects,cells=counts)

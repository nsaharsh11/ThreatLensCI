"""Descriptive review-set statistics. No population extrapolation."""
from collections import Counter, defaultdict
from random import Random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"tmlr_strengthening_v3"))
from review_results import report as original_report


def ratio(a,b):
    return a/b if b else None


def agreement(pairs):
    n=len(pairs)
    if not n:
        return {"n":0,"agreement":None,"kappa":None}
    x,y=map(Counter,zip(*pairs))
    observed=sum(a==b for a,b in pairs)/n
    expected=sum(x[k]*y[k] for k in x)/n**2
    return dict(n=n,agreement=observed,kappa=ratio(observed-expected,1-expected))


def matrix(pairs):
    counts=defaultdict(Counter)
    for a,b in pairs:
        counts[a][b]+=1
    return dict(counts)


def comparisons(rows):
    """Each rule consumes reader judgments only. Gold is used solely to score decisions."""
    totals=defaultdict(Counter)
    for r in rows:
        label=r["verdict"]
        if label not in ("AFFECTED","NOT_AFFECTED"):
            continue
        correct=label==r["gold"]
        vendor=r["source"]=="vendor"
        support=r["support"]=="supports"
        rules={"presence":r["source"] in ("vendor","competing","both"),
               "support":support,"vendor":vendor,"both":support and vendor}
        for rule,accept in rules.items():
            t=totals[rule]
            t["correct" if correct else "wrong"]+=1
            t["accepted"]+=int(accept)
            t["wrong_accepted"]+=int(accept and not correct)
            t["correct_rejected"]+=int(correct and not accept)
    out={}
    for rule in ("presence","support","vendor","both"):
        t=totals[rule]
        out[rule]=dict(counts=dict(t),wrong_accept_rate=ratio(t["wrong_accepted"],t["wrong"]),
                       correct_reject_rate=ratio(t["correct_rejected"],t["correct"]),
                       coverage=ratio(t["accepted"],len(rows)))
    return out


def estimates(rows,fields):
    stats={}
    for field in fields:
        pairs=[(r["A"][field],r["B"][field]) for r in rows]
        for k,v in agreement(pairs).items():
            if k!="n":
                stats[field+"."+k]=v
    if "category" in fields:
        pairs=Counter((r["machine"],r["category"]) for r in rows)
        predicted=Counter(r["machine"] for r in rows)
        reference=Counter(r["category"] for r in rows)
        for name in predicted.keys()|reference.keys():
            stats[name+".precision"]=ratio(pairs[name,name],predicted[name])
            stats[name+".recall"]=ratio(pairs[name,name],reference[name])
        comp=comparisons(rows)
        for rule,rates in comp.items():
            for key,v in rates.items():
                if key=="counts":
                    continue
                stats[rule+"."+key]=v
                base=comp["presence"][key]
                if rule!="presence":
                    stats[rule+"-presence."+key]=None if base is None or v is None else v-base
    else:
        stats["record_confirmed"]=ratio(sum(r["exact"]=="yes" and r["status"]==r["gold"]
                                             for r in rows),len(rows))
    return stats


def summarize(rows, fields, draws=2000):
    groups=defaultdict(list)
    for r in rows:
        groups[r["group"]].append(r)
    out=dict(n=len(rows),groups=len(groups),reader_agreement={},draws=draws)
    for field in fields:
        pairs=[(r["A"][field],r["B"][field]) for r in rows]
        out["reader_agreement"][field]=dict(**agreement(pairs),A_by_B=matrix(pairs))
    if "category" in fields:
        def column(label):
            return {r["id"]:r[label] for r in rows}
        def votes(role):
            return {r["id"]:r[role]["category"] for r in rows}
        out["category_scores"]=original_report(column("machine"),votes("A"),votes("B"),column("category"))
        out["machine_by_final"]=matrix((r["machine"],r["category"]) for r in rows)
        out["checks"]=comparisons(rows)
        out["verdict_counts"]=Counter(r["verdict"] for r in rows)
    else:
        out["archived_by_final"]=matrix((r["gold"],r["status"]) for r in rows)
        out["exact_counts"]=Counter(r["exact"] for r in rows)
        out["flagged_ids"]=[r["id"] for r in rows if r["exact"]!="yes" or r["status"]!=r["gold"]]
    point=estimates(rows,fields)
    intervals=defaultdict(list)
    rng=Random(20261217)
    blocks=[groups[k] for k in sorted(groups)]
    for _ in range(draws):
        sampled=[r for group in rng.choices(blocks,k=len(blocks)) for r in group]
        for key,val in estimates(sampled,fields).items():
            if val is not None:
                intervals[key].append(val)
    out["estimates"]={}
    for key,val in sorted(point.items()):
        values=sorted(intervals[key])
        n=len(values)
        ci=None
        if val is not None and len(groups)>1 and draws and n>=.95*draws:
            ci=[values[int(.025*n)],values[max(0,int(.975*n)-1)]]
        out["estimates"][key]=dict(point=val,group_percentile_95=ci,defined_draws=n)
    return out

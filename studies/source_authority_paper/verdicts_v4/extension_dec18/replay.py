"""Offline replay. Refuse incomplete panels or changed prompts."""
from extension import D,models,study,design,panel,read,lock
import json
from collections import Counter,defaultdict

def outcome(row):
    a=row["answer"]
    if a==row["gold"]: return "correct"
    if a in study.POLARITIES: return "wrong"
    if a=="CANNOT_DETERMINE": return "abstain"
    return "unparsed"

def summarize(rows,baseline):
    pairs=defaultdict(dict)
    for r in rows:
        assert r["prefix"] not in pairs[r["unit"],r["reverse"]]
        pairs[r["unit"],r["reverse"]][r["prefix"]]=r
    assert all(set(p)=={baseline,"authority"} for p in pairs.values())
    res={"cases":len({r["unit"] for r in rows}),"groups":len({r["group"] for r in rows})}
    for k in [baseline,"authority"]:
        vals=[p[k] for p in pairs.values()]
        res[k]=dict(Counter(map(outcome,vals)),matched_wrong=sum(r["category"]=="wrong_despite_correct_evidence" for r in vals))
    res["transitions"]=dict(Counter(outcome(p[baseline])+" to "+outcome(p["authority"]) for p in pairs.values()))
    for outcome_name in ("correct","wrong"):
        changes=[(p[baseline]["group"],int(outcome(p["authority"])==outcome_name)-int(outcome(p[baseline])==outcome_name)) for p in pairs.values()]
        res[outcome_name+"_change_pp"]=study.interval(changes)
    return res

def replay():
    assert lock()==json.loads((D/"final_lock.json").read_bytes())
    result={}
    for m in models:
        expected={j["id"]:j for j in panel(m)}
        records=[r for r in read(m) if r["event"]=="result"]
        if len(records)!=80 or set(expected)!={r["id"] for r in records}:
            raise ValueError(f"{m}: incomplete or duplicate results ({len(records)})")
        assert all(r["model"]==m for r in records)
        rows=[design.score(expected[r["id"]],r["raw"]) for r in records]
        result[m]={"tokens":sum(r["usage"]["total_tokens"] for r in records),"finish":dict(Counter(r["finish"] for r in records))}
        if m in models[:2]:
            for reverse in (False,True):
                result[m][str(reverse)]=summarize([r for r in rows if r["reverse"]==reverse],"plain")
        else:
            result[m]["conflict"]=summarize(rows,"neutral")
    archive=design.V3/"results/fresh_run/responses.jsonl"
    old=[json.loads(l) for l in archive.read_bytes().splitlines()]
    assert len(old)==1920
    prompts={j["prompt"] for j in panel(models[0])}
    assert prompts=={j["prompt"] for j in panel(models[1])}
    for m in study.MODELS:
        matched=[dict(r,prefix="authority" if r["prefer"] else "plain") for r in old if r["model"]==m and r["prompt"] in prompts]
        assert len(matched)==len({r["prompt"] for r in matched})==80
        assert all(study.parse(r["raw"])==r["answer"] and study.classify(r["raw"],r["answer"],r["gold"],r["evidence"])==r["category"] for r in matched)
        result[m]={str(b):summarize([r for r in matched if r["reverse"]==b],"plain") for b in (False,True)}
    return result

if __name__=="__main__":
    result=replay()
    (D/"results.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n",encoding="utf8")
    for m,cells in result.items():
        for k,v in cells.items():
            if k not in ("finish","tokens"): print(m,k,v)



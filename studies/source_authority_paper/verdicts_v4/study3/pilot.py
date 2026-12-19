"""Strict pilot replay, reporting complete independent model panels only."""
from collections import Counter,defaultdict
from design import MODELS, score
from runner import verify, RUN
import json


def outcome(row):
    if row["answer"]=="CANNOT_DETERMINE":
        return "abstain"
    if row["answer"]=="UNPARSED":
        return "unparsed"
    return "correct" if row["gold"]==row["answer"] else "wrong"


def analyze(panel):
    cells=defaultdict(dict)
    for row in panel:
        key=(row["prefix"],row["context"])
        unit=(row["unit"],row["reverse"])
        if unit in cells[key]:
            raise ValueError("Duplicate cell")
        cells[key][unit]=outcome(row)
    sets={frozenset(c) for c in cells.values()}
    if len(cells)!=4 or len(sets)!=1 or len(next(iter(sets)))!=8:
        raise ValueError("Incomplete model")
    counts={p+"_"+t:dict(Counter(values.values())) for (p,t),values in cells.items()}
    def gain(t):
        return 100*sum(int(cells["authority",t][u]=="correct")-int(cells["neutral",t][u]=="correct")
                       for u in next(iter(sets)))/8
    transitions=Counter(cells["neutral","conflict"][u]+" to "+cells["authority","conflict"][u] for u in next(iter(sets)))
    return dict(counts=counts, transitions=dict(transitions),conflict_gain=gain("conflict"),
                neutral_gain=gain("neutral"),interaction=gain("conflict")-gain("neutral"))


def replay():
    jobs=verify()
    report={}
    for m in MODELS:
        modeljobs={j["id"]:j for j in jobs if j["model"]==m}
        path=RUN/(m.split("/")[-1]+".jsonl")
        events=[json.loads(l) for l in path.read_bytes().splitlines()] if path.exists() else []
        attempts=set()
        rows={}
        tokens=0
        finishes=Counter()
        for event in events:
            uid=event["id"]
            if uid not in modeljobs:
                raise ValueError("Unexpected ID")
            if event["event"]=="attempt":
                if uid in attempts:
                    raise ValueError("Repeated request")
                attempts.add(uid)
            if event["event"]=="result":
                if uid not in attempts or uid in rows or event["model"]!=m:
                    raise ValueError("Result mismatch")
                rows[uid]=score(modeljobs[uid],event["raw"])
                tokens+=event["usage"]["total_tokens"]
                finishes[event["finish"]]+=1
        report[m]=dict(requests=len(attempts),responses=len(rows),tokens=tokens,finish=finishes)
        if set(rows)==set(modeljobs):
            report[m]["analysis"]=analyze(list(rows.values()))
    return report


if __name__=="__main__":
    print(json.dumps(replay(),indent=2))

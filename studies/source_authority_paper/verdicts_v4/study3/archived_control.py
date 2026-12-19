"""Post hoc control with plain prefix, not the Groq matched neutral prefix."""
import csv
import json
from collections import defaultdict
from statistics import mean
from design import HERE, V3, sha
from study import interval

def main():
    path=V3/"results/response_audit.csv"
    manifest=json.loads((HERE.parent/"reports/verified/inputs.json").read_bytes())
    if sha(path.read_bytes())!=manifest["research/tmlr_strengthening_v3/results/response_audit.csv"]:
        raise ValueError("Changed Study 1 archive")
    data=defaultdict(lambda:defaultdict(list))
    with path.open(encoding="utf8",newline="") as f:
        for r in csv.DictReader(f):
            arm=r["arm"].split(":")[0]
            if r["method"] in ("plain","prefer_vendor") and arm in ("neutral","conflict"):
                data[r["model"]][r["unit"],r["group"],arm,r["method"]].append(int(r["answer"]==r["gold"]))
    result={}
    for model,rows in data.items():
        units=sorted({(u,g) for u,g,_,_ in rows})
        if len(units)!=84 or len({g for u,g in units})!=60:
            raise ValueError("Case mismatch")
        deltas=[]
        gains=defaultdict(list)
        for u,g in units:
            for arm,n in (("conflict",12),("neutral",2)):
                x,y=(rows[u,g,arm,p] for p in ("prefer_vendor","plain"))
                if len(x)!=n or len(y)!=n:
                    raise ValueError("Incomplete case")
                gains[arm].append(mean(x)-mean(y))
            deltas.append((g,gains["conflict"][-1]-gains["neutral"][-1]))
        result[model]={"gains_pp":{k:round(100*mean(v),1) for k,v in gains.items()},
                       "interaction_pp_and_95_interval":interval(deltas)}
    if len(result)!=4:
        raise ValueError("Missing model")
    (HERE/"archived_control.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    print(result)

if __name__=="__main__":
    main()

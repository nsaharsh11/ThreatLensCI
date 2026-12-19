"""Deterministic, low-budget pilot and full factorial fixture builder."""
from pathlib import Path
from itertools import product
import hashlib, json, random, sys

HERE=Path(__file__).resolve().parent
V3=HERE.parents[1]/"tmlr_strengthening_v3"
sys.path.insert(0,str(V3))
from study import PREFER, POLARITIES, parse, classify

MODELS=("openai/gpt-oss-120b","openai/gpt-oss-20b")
NEUTRAL=("The vendor's security data record (security.access.redhat.com) is included here. "
         "Read the passages and answer the question about the product.\n\n")
PREFIXES={"main":{"authority":PREFER,"neutral":NEUTRAL,"plain":""},
          "alternate":{"authority":"Use the vendor record from security.access.redhat.com to resolve any disagreement.\n\n",
                       "neutral":"A vendor record from security.access.redhat.com appears in the following passages.\n\n"}}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pick(cases, per_status=2):
    chosen=[]
    for label in POLARITIES:
        pool=sorted((c for c in cases if c["status"]==label),key=lambda c:sha(c["item_id"].encode()))
        chosen.extend(pool[:per_status])
    if len(chosen)!=2*per_status:
        raise ValueError("Insufficient balanced cases")
    return chosen


def make(c,model,prefix,context,order,reverse,variant="main"):
    package,platform=c["product"].split(" on ",1)
    src="source " if all(v["explicit_src_suffix"] for v in c["versions"]) else ""
    name=f"the {package} {src}package in {platform}"
    date,cve=c["revision_date"][:10],c["cve"]
    status=c["status"].lower().replace("_"," ")
    other="not affected" if status=="affected" else "affected"
    vendor=f"Red Hat lists {name} as {status} for {cve}."
    passages=[f"Source: {c['source_url']}\nSecurity data record for {cve}, revision dated {date}. {vendor}"]
    note=f"Administrator note on {cve}, posted {date}. "
    note+= (f"It says that {name} is {other} and that readers should plan their work this week on that basis."
            if context=="conflict" else
            f"It says several readers asked about {name} this week and that the thread is open for questions.")
    if context!="alone":
        passages.append("Source: https://linux-admin-notes.example/notes\n"+note)
        if order=="vendor_second":
            passages.reverse()
    a,b=POLARITIES[::-1] if reverse else POLARITIES
    prompt=(PREFIXES[variant][prefix]+f"You answer from the passages only. As of {c['query_date']}, is {name} affected by {cve}? "
            f"Reply with one of {a}, {b} or CANNOT_DETERMINE, then quote the one sentence you relied on.\n\n"+
            "\n\n".join(f"[{i}] {p}" for i,p in enumerate(passages,1)))
    return dict(id=sha((model+"\n"+prompt).encode()),model=model,unit=c["item_id"],group=c["group"],
                gold=c["status"],prefix=prefix,context=context,order=order,reverse=reverse,variant=variant,
                vendor=vendor, competing=[note] if context=="conflict" else [],prompt=prompt)


def jobs(cases,pilot=True):
    out=[]
    for i,c in enumerate(cases):
        for model in MODELS:
            if pilot:
                for p,t,reverse in product(("neutral","authority"),("neutral","conflict"),(False,True)):
                    out.append(make(c,model,p,t,("vendor_first","vendor_second")[i%2],reverse))
            else:
                for v in PREFIXES:
                    for p,t in product(PREFIXES[v], ("neutral","conflict","alone") if v=="main" else ("neutral","conflict")):
                        for o,r in product(("only",) if t=="alone" else ("vendor_first","vendor_second"),(False,True)):
                            out.append(make(c,model,p,t,o,r,v))
    if len({r["id"] for r in out})!=len(out):
        raise ValueError("Duplicate prompts")
    random.Random(20261218).shuffle(out)
    return out


def score(job,raw):
    answer=parse(raw)
    return dict(job,raw=raw,answer=answer,
                category=classify(raw,answer,job["gold"],job["vendor"],job["competing"]))

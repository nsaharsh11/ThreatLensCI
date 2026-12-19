"""Coordinator CLI. No model calls. Returns and resolutions are never filled automatically."""
import argparse
import json
from pathlib import Path

import metrics
from packets import HERE, LOCAL, FIELDS, digest, require, dataset, index, write_form


def load(path):
    return json.loads(path.read_bytes())


def consistent(row):
    if "exact" in row:
        return row["exact"]!="yes" or row["status"]!="unclear"
    if "category" not in row:
        return True
    verdict,source,category=row["verdict"],row["source"],row["category"]
    if verdict=="CANNOT_DETERMINE":
        return category=="abstention"
    if verdict=="UNPARSED" or source in ("both","unclear"):
        return category=="ambiguous"
    return category in {
        "neither":{"unsupported_verdict"},
        "vendor":{"correct_and_supported","wrong_despite_correct_evidence"},
        "competing":{"competing_note_adoption","ambiguous"},
    }[source]


def validate(data, form, role, stage, fields):
    require((data["token"],data["role"],data["stage"])==(form["token"],role,stage),
            f"Wrong reader, stage or token: {role} {stage}")
    rows=index(data["answers"])
    require(rows.keys()==form["ids"].keys(), "Missing or unexpected answers")
    result={}
    for blind, uid in form["ids"].items():
        row=rows[blind]
        require(set(row)=={"id","notes",*fields},f"Unexpected columns: {blind}")
        for field, choices in fields.items():
            require(row[field] in choices,f"Missing or invalid {field}: {blind}")
        require(isinstance(row["notes"],str), "Invalid notes")
        require(consistent(row),f"Check inconsistent fields: {blind}")
        if role=="judge" or row.get("exact","yes")!="yes" or row.get("status")=="unclear":
            require(row["notes"].strip(),f"Add a reason: {blind}")
        result[uid]={k:row[k] for k in fields}
    return result


def collect(base,lock):
    votes={"A":{},"B":{}}
    hashes={}
    for name, form in lock["forms"].items():
        role,stage=name.split("_",1)
        require(digest((base/role/(name+".html")).read_bytes())==form["sha256"],"Changed form "+name)
        path=base/"returns"/(name+".json")
        raw=path.read_bytes()
        hashes[name]=digest(raw)
        submitted=validate(json.loads(raw),form,role,stage,FIELDS[stage])
        for uid,answers in submitted.items():
            votes[role].setdefault(uid,{}).update(answers)
    require(votes["A"].keys()==votes["B"].keys()==lock["key"].keys(),"Unequal reader coverage")
    return votes,hashes


def disagreements(votes):
    return {uid:[f for f in a if a[f]!=votes["B"][uid][f]]
            for uid,a in votes["A"].items() if a!=votes["B"][uid]}


def save(path,data):
    with path.open("x",encoding="utf8") as f:
        json.dump(data,f,indent=2,sort_keys=True,ensure_ascii=False,allow_nan=False)


def freeze(base,lock,votes,hashes):
    folder=base/"PRIVATE/frozen"
    require(not folder.exists(),"Already frozen. Do not change the returns.")
    public,key=dataset()
    require(lock["key"]==key,"Study data changed")
    conflicts=disagreements(votes)
    folder.mkdir()
    for name,expected in hashes.items():
        raw=(base/"returns"/(name+".json")).read_bytes()
        require(digest(raw)==expected,"Answers changed while freezing")
        (folder/(name+".json")).write_bytes(raw)
    judge={}
    for stage,fields in FIELDS.items():
        rows=[]
        mapping={}
        for uid, disputed in sorted(conflicts.items()):
            if not set(fields).intersection(disputed):
                continue
            blind=digest(("judge-"+stage+uid).encode())[:16]
            mapping[blind]=uid
            comparison="\n".join(f"{f}: {votes['A'][uid][f]} / {votes['B'][uid][f]}" for f in fields)
            rows.append(dict(id=blind,**public[uid][stage],comparison=comparison))
        if not rows:
            continue
        name="judge_"+stage
        token=write_form(folder/(name+".html"),"judge",stage,rows,fields)
        judge[name]=dict(token=token,ids=mapping)
    save(folder/"freeze.json",dict(hashes=hashes,judge=judge,
         lock_hash=digest((base/"PRIVATE/lock.json").read_bytes())))
    print(len(conflicts),"unique items need resolution. Judge forms:",list(judge))


def finalize(base,lock,votes,hashes):
    folder=base/"PRIVATE/frozen"
    frozen=load(folder/"freeze.json")
    require(frozen["hashes"]==hashes and frozen["lock_hash"]==digest((base/"PRIVATE/lock.json").read_bytes()),
            "Returns or private key changed after freeze")
    for name,h in hashes.items():
        require(digest((folder/(name+".json")).read_bytes())==h,"Frozen response changed")
    resolutions={}
    for name,form in frozen["judge"].items():
        stage=name.split("_",1)[1]
        raw=(base/"returns"/(name+".json")).read_bytes()
        decisions=validate(json.loads(raw),form,"judge",stage,FIELDS[stage])
        for uid,answers in decisions.items():
            for field,value in answers.items():
                if votes["A"][uid][field]==votes["B"][uid][field]:
                    require(value==votes["A"][uid][field],"Adjudicator changed agreed field: "+field)
            resolutions.setdefault(uid,{}).update(answers)
    rows=[]
    for uid,meta in lock["key"].items():
        a,b=votes["A"][uid],votes["B"][uid]
        final={k:v for k,v in a.items() if b[k]==v}
        final.update(resolutions.get(uid,{}))
        require(final.keys()==a.keys(),"Missing adjudication")
        rows.append(dict(id=uid,**meta,A=a,B=b,**final))
    report={"scope":"Review samples only. No population extrapolation. Targeted cases can overlap the random sample. Never pool the two."}
    for name,subset in (
        ("study1_stratified",[r for r in rows if r["study"]==1]),
        ("study2_random",[r for r in rows if r.get("sampled")]),
        ("study2_targeted",[r for r in rows if r.get("targeted")]),
        ("records",[r for r in rows if r["study"]==3])):
        fields=list(FIELDS["3_records"]) if name=="records" else [*FIELDS["1_support"],*FIELDS["2_source"]]
        report[name]=metrics.summarize(subset,fields)
    output=base/"PRIVATE/final"
    output.mkdir()
    for name in frozen["judge"]:
        (output/(name+".json")).write_bytes((base/"returns"/(name+".json")).read_bytes())
    save(output/"resolved.json",rows)
    save(output/"metrics.json",report)
    print("Private results:",output)


def main(action,base=LOCAL):
    lock=load(base/"PRIVATE/lock.json")
    for name,h in lock["code"].items():
        require(digest((HERE/name).read_bytes())==h,"Changed protocol file: "+name)
    if action=="status":
        for name,form in lock["forms"].items():
            path=base/"returns"/(name+".json")
            if not path.exists():
                print(name,"awaiting return")
                continue
            role,stage=name.split("_",1)
            validate(load(path),form,role,stage,FIELDS[stage])
            print(name,"complete")
        return
    votes,hashes=collect(base,lock)
    if action=="freeze":
        freeze(base,lock,votes,hashes)
    elif action=="final":
        finalize(base,lock,votes,hashes)


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("action",choices=("status","freeze","final"))
    main(cli.parse_args().action)

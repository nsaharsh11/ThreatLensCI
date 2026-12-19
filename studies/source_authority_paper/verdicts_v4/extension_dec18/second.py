"""Separate exploratory comparisons. Run freeze before explicit online run."""
import sys, json, random, time, urllib.request, concurrent.futures
from pathlib import Path
from datetime import datetime, timezone
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/"study3"))
import design, study
from runner import URL,NoRedirect
models=["openai/gpt-oss-20b","allam-2-7b","openai/gpt-oss-120b","qwen/qwen3.8-27b"]
source=design.V3/"results/cohort_candidate.json"
cases=json.loads(source.read_bytes())
study.validate_cases(cases)
assert len(cases)==120
def panel(m):
    rows=[]
    for i,c in enumerate(design.pick(cases,10 if m in models[:2] else 20)):
        if m in models[:2]:
            for j in study.jobs_for([c]):
                if j["structured"] or j["model"]!=study.MODELS[0]: continue
                rows.append(dict(j,model=m,id=study.digest(m+"\n"+j["prompt"]),vendor=j["evidence"],
                                 prefix="authority" if j["prefer"] else "plain",competing=[]))
        else:
            for p in ("neutral","authority"):
                rows.append(design.make(c,m,p,"conflict",("vendor_first","vendor_second")[i%2],bool((i//2)%2)))
    random.Random(20261219).shuffle(rows)
    assert len({j["id"] for j in rows})==len(rows)==80
    return rows
def lock():
    files=[Path(__file__),source,Path(design.__file__),Path(study.__file__),D.parent/"study3/runner.py"]
    return {**{f.name:design.sha(f.read_bytes()) for f in files},**{m:study.digest(json.dumps(panel(m),sort_keys=True)) for m in models}}
def path(m): return D/(m.split("/")[-1]+".jsonl")
def read(m): return [json.loads(l) for l in path(m).read_bytes().splitlines()] if path(m).exists() else []
def run(m,token):
    opener=urllib.request.build_opener(NoRedirect())
    prior=read(m)
    done={r["id"] for r in prior if r["event"]=="result"}
    if done|{r["id"] for r in prior if r.get("code")==403}!={r["id"] for r in prior if r["event"]=="attempt"}: raise ValueError("Unresolved attempt")
    with path(m).open("a",encoding="utf8") as f:
        def log(**r):
            f.write(json.dumps(dict(r,utc=datetime.now(timezone.utc).isoformat(),id=j["id"]))+"\n")
            f.flush()
        for j in panel(m):
            if j["id"] in done: continue
            body=dict(model=m,messages=[dict(role="user",content=j["prompt"])],temperature=0,max_completion_tokens=256)
            if m.startswith("openai/"): body.update(reasoning_effort="low",include_reasoning=False)
            if m.startswith("qwen/"): body.update(reasoning_effort="none")
            req=urllib.request.Request(URL,data=json.dumps(body).encode(),headers={"Authorization":"Bearer "+token,"Content-Type":"application/json","User-Agent":"VerdictResearch/1.0"})
            log(event="attempt")
            try:
                with opener.open(req,timeout=30) as res:
                    h=res.headers
                    data=json.load(res)
                assert data["model"]==m
                choice=data["choices"][0]
                left=int(h.get("x-ratelimit-remaining-requests",100))
                log(event="result",raw=choice["message"]["content"] or "",model=m,usage=data.get("usage"),finish=choice["finish_reason"],left=left)
                done.add(j["id"])
                if len(done)%10==0 or len(done)==1: print(m,len(done),left,flush=True)
                if left<5 or len(done)==80: break
            except Exception as e:
                code=getattr(e,"code",None)
                if code: print(m,e.read(300).decode(errors="replace").replace(token,"[redacted]"),flush=True)
                log(event="stop",code=code,kind=type(e).__name__)
                print(m,type(e).__name__,code,flush=True)
                break
            time.sleep(5)
if __name__=="__main__":
    frozen=D/"revised_lock.json"
    if sys.argv[1]=="freeze":
        with frozen.open("x") as f: json.dump(lock(),f,indent=2)
    assert lock()==json.loads(frozen.read_bytes())
    print("Verified 4 x 80 prompts",flush=True)
    if sys.argv[1]=="run":
        token=next(s.split("=",1)[1].strip().strip("'\x22") for s in (D.parents[2]/".env").read_text(encoding="utf-8-sig").splitlines() if s.startswith("LLM_API_KEY="))
        assert token.startswith("gsk_")
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            list(pool.map(lambda m:run(m,token),models))


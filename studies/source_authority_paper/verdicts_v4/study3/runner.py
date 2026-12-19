"""Groq-only bounded pilot. Default invocation does not contact any provider."""
import argparse, json, time, urllib.request, urllib.error, ssl, zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from design import HERE, MODELS, V3, pick, jobs, sha, score

RUN=HERE/"run"
URL="https://api.groq.com/openai/v1/chat/completions"


def hashes():
    return {p.name:sha(p.read_bytes()) for p in
            [HERE/"PROTOCOL.md", HERE/"runner.py", HERE/"design.py",V3/"study.py",HERE/"pilot.py"]}


def freeze():
    fresh=HERE/"new_cohort.json"
    candidates=json.loads(fresh.read_bytes()) if fresh.exists() else []
    reuse=False
    selected=pick(candidates)
    panel=jobs(selected)
    if len(panel)!=64 or len({c["cve"] for c in selected})!=4:
        raise ValueError("Bad selection")
    RUN.mkdir()
    casefile=RUN/"cases.json"
    casefile.write_bytes(json.dumps(selected,indent=2).encode())
    data=dict(reuse_study2=reuse,files=hashes(),cases=sha(casefile.read_bytes()),
              ids=[j["id"] for j in panel],created=datetime.now(timezone.utc).isoformat())
    (RUN/"lock.json").write_bytes(json.dumps(data,indent=2).encode())
    print("Frozen",len(panel),"requests at most. Reused Study 2:",reuse,sha((RUN/"lock.json").read_bytes()))


def verify():
    lock=json.loads((RUN/"lock.json").read_bytes())
    cases=(RUN/"cases.json").read_bytes()
    panel=jobs(json.loads(cases))
    if (lock["files"]!=hashes() or lock["cases"]!=sha(cases) or
        lock["ids"]!=[j["id"] for j in panel] or len(panel)!=64):
        raise ValueError("Lock changed")
    return panel


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None


def call(model, panel, token):
    opener=urllib.request.build_opener(NoRedirect(),urllib.request.HTTPSHandler(context=ssl.create_default_context()))
    last=0
    attempts=RUN/(model.split("/")[-1]+".jsonl")
    existing=[json.loads(l) for l in attempts.read_bytes().splitlines()] if attempts.exists() else []
    seen={r["id"] for r in existing if r["event"]=="attempt"}
    if seen!={r["id"] for r in existing if r["event"]=="result"}:
        print(model,"incomplete prior attempt; no automatic retry",flush=True)
        return
    with attempts.open("a",encoding="utf8") as out:
        def log(**data):
            out.write(json.dumps(data)+"\n")
            out.flush()
        for j in panel:
            if j["model"]!=model or j["id"] in seen:
                continue
            time.sleep(max(0,last+6.6-time.monotonic()))
            last=time.monotonic()
            body=dict(model=model,messages=[dict(role="user",content=j["prompt"])],
                      temperature=0,max_completion_tokens=256,reasoning_effort="low",include_reasoning=False)
            req=urllib.request.Request(URL,data=json.dumps(body).encode(),headers={
                "Authorization":"Bearer "+token,"Content-Type":"application/json","User-Agent":"VerdictResearch/1.0"})
            log(event="attempt",id=j["id"],utc=datetime.now(timezone.utc).isoformat())
            try:
                with opener.open(req,timeout=30) as res:
                    headers=res.headers
                    result=json.load(res)
                choice=result["choices"][0]
                text=choice["message"]["content"] or ""
                if result["model"]!=model:
                    raise ValueError("Unexpected model")
                log(event="result",id=j["id"],raw=text,finish=choice["finish_reason"],
                    model=model,usage=result.get("usage",{}),fingerprint=result.get("system_fingerprint"))
                seen.add(j["id"])
                if len(seen)%8==0 or len(seen)==1:
                    print(model,len(seen),"completed",flush=True)
                if int(headers.get("x-ratelimit-limit-requests","0"))>100:
                    print(model,"unexpected account limits; stopped",flush=True)
                    return
                if int(headers.get("x-ratelimit-remaining-requests","100"))<5:
                    print(model,"reserve reached",flush=True)
                    return
            except Exception as exc:
                log(event="stop",id=j["id"],code=getattr(exc,"code",None),kind=type(exc).__name__)
                print(model,"stopped",type(exc).__name__,getattr(exc,"code",None),flush=True)
                return


def run():
    panel=verify()
    config=(HERE.parents[2]/".env").read_text(encoding="utf-8-sig").splitlines()
    token=next(s.split("=",1)[1].strip().strip("'\"") for s in config if s.startswith("LLM_API_KEY="))
    if not token.startswith("gsk_"):
        raise ValueError("Expected local Groq credential")
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures=[pool.submit(call,m,panel,token) for m in MODELS]
        for f in futures:
            f.result()


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices=("freeze","run","verify"),nargs="?",default="verify")
    action=parser.parse_args().action
    if action=="freeze":
        freeze()
    elif action=="run":
        run()
    else:
        print("Locked jobs",len(verify()))

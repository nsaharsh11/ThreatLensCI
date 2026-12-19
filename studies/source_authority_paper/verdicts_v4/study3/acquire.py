"""Bounded official-host acquisition, preserving all previous evidence."""
import concurrent.futures as futures
import json
from pathlib import Path
import random
import re
import threading
import time
from urllib.request import urlopen
from hashlib import sha256
import cohort

BASE = "https://security.access.redhat.com/data/csaf/v2/vex/"
LIMIT = 80_000_000

def main():
    start = time.monotonic()
    report = json.loads((cohort.HERE/"COHORT_REPORT.json").read_bytes())
    excluded_cves, excluded_groups = set(report["excluded_cves"]), set(report["excluded_groups"])
    prior = {r["path"] for p in (cohort.ARCHIVE/"manifest.csv",cohort.ARCHIVE/"manifest2.csv",cohort.V3/"expansion/manifest.csv") for r in cohort.table(p)}
    queue = sorted({p for p in (cohort.ARCHIVE/"index.txt").read_text().splitlines() if re.fullmatch(r"(202[456])/cve-\1-\d+\.json",p) and p not in prior and Path(p).stem.upper() not in excluded_cves})
    random.Random(20261218).shuffle(queue)
    folder = cohort.HERE/"new_archive"
    folder.mkdir(exist_ok=False)
    extract = cohort.runpy.run_path(str(cohort.RECOVERY/"count_vex.py"))
    lock, stop = threading.Lock(), threading.Event()
    spent, manifest, candidates = 0, [], []
    def fetch(relative):
        nonlocal spent
        raw = bytearray()
        try:
            if stop.is_set() or time.monotonic()-start>=100:
                return None
            with urlopen(BASE+relative, timeout=min(8,max(.1,100-(time.monotonic()-start)))) as response:
                if response.url != BASE+relative:
                    raise ValueError("Unexpected redirect")
                while time.monotonic()-start<100:
                    with lock:
                        allowance=min(65536,LIMIT-spent)
                        spent+=allowance
                    if not allowance:
                        raise ValueError("byte_cap")
                    data=response.read(allowance)
                    with lock:
                        spent-=allowance-len(data)
                    raw.extend(data)
                    if not data:
                        break
                else:
                    raise ValueError("time_cap")
            doc=json.loads(raw)
            sha=sha256(raw).hexdigest()
            (folder/Path(relative).name).write_bytes(raw)
            return dict(path=relative,status="ok",bytes=len(raw),sha256=sha),doc,bytes(raw)
        except Exception as exc:
            return dict(path=relative,status=type(exc).__name__,bytes=len(raw),sha256=""),None,None
    with futures.ThreadPoolExecutor(max_workers=8) as pool:
        pending = {}
        index=0
        while index<len(queue[:200]) or pending:
            while index<len(queue[:200]) and len(pending)<8 and not stop.is_set() and time.monotonic()-start<100:
                relative=queue[index];index+=1
                pending[pool.submit(fetch,relative)]=relative
            if not pending:
                break
            done,_=futures.wait(pending,timeout=.5,return_when=futures.FIRST_COMPLETED)
            for task in done:
                pending.pop(task)
                result=task.result()
                if result is None:
                    continue
                row,doc,raw=result
                manifest.append(row)
                if doc is None:
                    continue
                cve=Path(row["path"]).stem.upper()
                group=extract["source_of"](doc)
                if not group or group in excluded_groups:
                    continue
                identifier,statuses,success=extract["pairs"](doc)
                if identifier!=cve or success!="ok":
                    continue
                stamp=doc["document"]["tracking"]["current_release_date"]
                if stamp[:10]>cohort.AS_OF:
                    continue
                for platform,package in sorted(statuses):
                    if package.lower()!=group:
                        continue
                    draft=dict(item_id=sha256(f"{cve}|{platform}|{package}".encode()).hexdigest()[:20],cve=cve,revision_date=stamp,source_sha256=row["sha256"],source_url=BASE+row["path"],product=f"{package} on Red Hat Enterprise Linux {platform}")
                    try:
                        record=cohort.audit_record(draft,raw)
                    except ValueError:
                        continue
                    if record["status"]==statuses[platform,package]:
                        candidates.append(dict(record,group=group,query_date=cohort.AS_OF))
                choices=cohort.balanced(candidates)
                if max(choices)>=8:
                    stop.set()
            if time.monotonic()-start>=100 or spent>=LIMIT:
                stop.set()
            if stop.is_set():
                index=len(queue[:200])
    choices=cohort.balanced(candidates)
    cases=list(choices[min(8,max(choices))])
    (cohort.HERE/"new_cohort.json").write_text(json.dumps(cases,indent=2)+"\n")
    result=dict(attempts=len(manifest),payload_bytes=spent,elapsed_seconds=round(time.monotonic()-start,3),max_balanced_cases=max(choices),selected_cases=len(cases),selected_by_status=dict(cohort.Counter(c["status"] for c in cases)),eligible_cves=len({c["cve"] for c in candidates}),eligible_groups=len({c["group"] for c in candidates}),candidates_by_status=dict(cohort.Counter(c["status"] for c in candidates)),manifest=manifest,bounds=dict(files=200,bytes=LIMIT,seconds=100),human_reviews=0)
    (cohort.HERE/"ACQUISITION_REPORT.json").write_text(json.dumps(result,indent=2)+"\n")
    print({k:v for k,v in result.items() if k!="manifest"})

if __name__=="__main__":
    main()

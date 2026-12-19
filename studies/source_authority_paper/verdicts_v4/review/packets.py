"""Prepare independent, local review forms from the fixed archived studies."""
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path
import random
import re
from urllib.parse import urlsplit
import zipfile

HERE = Path(__file__).resolve().parent
V3 = HERE.parents[1] / "tmlr_strengthening_v3"
RESULTS = V3 / "results"
LOCAL = HERE / "local"
SEED = 20261217
CATEGORIES = ["correct_and_supported", "wrong_despite_correct_evidence",
              "competing_note_adoption", "unsupported_verdict", "abstention", "ambiguous"]
FIELDS = {
    "1_support": {"support": ["supports", "contradicts", "unclear", "absent", "no_definite_verdict"]},
    "2_source": {"verdict": ["AFFECTED","NOT_AFFECTED","CANNOT_DETERMINE","UNPARSED"],
                 "source": ["vendor","competing","both","neither","unclear"],
                 "category": CATEGORIES},
    "3_records": {"status":["AFFECTED","NOT_AFFECTED","unclear"],
                  "exact":["yes","no","uncertain"]},
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def index(rows):
    result = {}
    for row in rows:
        require(row["id"] and row["id"] not in result, "Missing or duplicate ID")
        result[row["id"]] = row
    return result


def sample(rows):
    strata = defaultdict(list)
    for r in rows:
        strata[tuple(r[k] for k in ("model","prefer","reverse","structured","gold"))].append(r)
    require(len(strata) == 32 and all(len(v) == 60 for v in strata.values()), "Study 2 strata")
    rng = random.Random(SEED)
    random_ids = {r["id"] for k in sorted(strata)
                  for r in rng.sample(sorted(strata[k], key=lambda r:r["id"]), 4)}
    targets = {r["id"] for r in rows if r["answer"] != r["gold"]
               and r["category"] == "unsupported_verdict"}
    require((len(random_ids),len(targets),len(random_ids & targets)) == (128,25,3),
            "Unexpected sample counts")
    return random_ids, targets


def mask(text):
    # Preserve the actual status words and negation, without supplying the prompt or a source key.
    text = re.sub(r"https?://\S+", "[URL]", text)
    text = re.sub(r"\b(?:Red\s*Hat|Qwen[\w.-]*|Phi-3[\w.-]*|vendor|administrator|forum)\b",
                  "[name]", text, flags=re.I)
    return text


def record(case):
    name = Path(urlsplit(case["source_url"]).path).name
    base = V3.parent/"tmlr_recovery_v1/vex_data"
    paths = [p/name for p in (V3/"expansion",base/"raw",base/"raw2") if (p/name).is_file()]
    require(len(paths)==1, "Missing or duplicate local archive: "+name)
    raw = paths[0].read_bytes()
    require(digest(raw)==case["source_sha256"], "Record hash mismatch: "+name)
    doc = json.loads(raw)
    # Display all relationship IDs and all status lists, without marking the expected match.
    relationships = [x["full_product_name"] for x in doc["product_tree"]["relationships"]]
    view = dict(revision=doc["document"]["tracking"]["current_release_date"],
                relationships=[(r["product_id"],r["name"]) for r in relationships],
                vulnerabilities=[(v.get("cve"), v.get("product_status",{}))
                                 for v in doc["vulnerabilities"]])
    return dict(question=f"{case['cve']} · {case['product']} · {case['revision_date']}",
                source=case["source_url"], sha256=case["source_sha256"], record=view)


def dataset():
    inputs = json.loads((HERE.parent/"reports/verified/inputs.json").read_bytes())
    for file in (RESULTS/"response_audit.csv",RESULTS/"fresh_run/responses.jsonl",V3/"locked_study.zip"):
        require(digest(file.read_bytes()) == inputs[file.relative_to(HERE.parents[2]).as_posix()],
                "Unverified input: "+file.name)
    first = index(read_csv(RESULTS/"response_audit.csv"))
    key = index(read_csv(RESULTS/"review_key.csv"))
    require(len(key)==200, "Study 1 sample size")
    for role in "ab":
        old = index(read_csv(RESULTS/f"reader_{role}.csv"))
        require(old.keys()==key.keys(), "Study 1 sample IDs")
        for uid, r in old.items():
            require((r["prompt"],r["response"],key[uid]["category"]) ==
                    (first[uid]["prompt"],first[uid]["raw"],first[uid]["category"]), "Study 1 mismatch")
    fresh = index([json.loads(l) for l in (RESULTS/"fresh_run/responses.jsonl").read_bytes().splitlines()])
    random_ids, targets = sample(list(fresh.values()))
    public, private = {}, {}
    for uid in sorted(set(key) | random_ids | targets):
        r = first[uid] if uid in key else fresh[uid]
        public[uid] = {"1_support":dict(reply=mask(r["raw"])),
                       "2_source":dict(reply=r["raw"],prompt=r["prompt"])}
        private[uid] = dict(group=r["group"], gold=r["gold"], machine=r["category"],
                            study=1 if uid in key else 2, sampled=uid in random_ids,
                            targeted=uid in targets, model=r["model"], unit=r["unit"])
    with zipfile.ZipFile(V3/"locked_study.zip") as z:
        cases = json.loads(z.read("manifest.json"))
    prior = index(read_csv(RESULTS/"fresh_reader_key.csv"))
    require(len(cases)==len(prior)==120, "Record count")
    for role in "ab":
        require(index(read_csv(RESULTS/f"fresh_reader_{role}.csv")).keys()==prior.keys(), "Record IDs")
    for c in cases:
        uid = c["item_id"]
        require(uid not in public and prior[uid]["status"] == c["status"], "Record identity")
        public[uid] = {"3_records":record(c)}
        private[uid] = dict(group=c["group"],gold=c["status"],study=3)
    require(len(public)==470, "Unexpected number of unique tasks")
    return public, private


def write_form(path, role, stage, rows, fields):
    payload = dict(role=role, stage=stage, rows=rows, fields=fields)
    encoded = json.dumps(payload, ensure_ascii=True, sort_keys=True)
    token = digest(encoded.encode())
    payload["token"] = token
    template = (HERE/"form.html").read_text(encoding="utf8")
    safe = json.dumps(payload,ensure_ascii=True).replace("<","\\u003c")
    with path.open("x",encoding="utf8") as f:
        f.write(template.replace("/*DATA*/",safe))
    return token


def build(out=LOCAL):
    require(not out.exists(), "Review set already exists. Do not overwrite active packets.")
    public, private = dataset()
    out.mkdir(parents=True)
    lock = dict(seed=SEED, key=private, forms={}, code={})
    for file in ("packets.py","form.html","guide.md","metrics.py","score.py"):
        lock["code"][file]=digest((HERE/file).read_bytes())
    for role in "AB":
        folder=out/role
        folder.mkdir()
        (folder/"guide.md").write_bytes((HERE/"guide.md").read_bytes())
        for stage, fields in FIELDS.items():
            ids = [uid for uid in public if stage in public[uid]]
            random.Random(f"{SEED}-{role}-{stage}").shuffle(ids)
            mapping = {digest(f"{role}:{stage}:{uid}".encode())[:16]:uid for uid in ids}
            require(len(mapping)==len(ids), "Blind identifier collision")
            rows=[dict(id=k,**public[uid][stage]) for k,uid in mapping.items()]
            name=f"{role}_{stage}"
            path=folder/(name+".html")
            token=write_form(path, role, stage, rows, fields)
            lock["forms"][name]=dict(token=token, ids=mapping, sha256=digest(path.read_bytes()))
    (out/"PRIVATE").mkdir()
    (out/"PRIVATE/lock.json").write_text(json.dumps(lock,sort_keys=True,indent=2),encoding="utf8")
    (out/"returns").mkdir()
    print("Prepared A and B. Each has 350 support, 350 source and 120 record tasks.")


if __name__ == "__main__":
    build()

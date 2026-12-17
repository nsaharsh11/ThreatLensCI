"""Verify the selected fresh records and prepare two blinded reader packets."""
from collections import Counter
import csv
import json
import random
from pathlib import Path
from urllib.parse import urlparse
from cohort import HERE, ARCHIVE, SEED
from study import validate_cases
from verify_vex_independent import audit_record

RESULTS = HERE/"results"

def output(path, values):
    with path.open("w",encoding="utf-8",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(values[0]))
        writer.writeheader()
        writer.writerows(values)

def main():
    cases=json.loads((RESULTS/"cohort_candidate.json").read_bytes())
    capacity=json.loads((RESULTS/"cohort_capacity.json").read_bytes())
    validate_cases(cases)
    readers, key = [], []
    for case in cases:
        if case["cve"] in capacity["excluded_cves"] or case["group"] in capacity["excluded_groups"]:
            raise ValueError("Prior-case or prior-group overlap")
        file=Path(urlparse(case["source_url"]).path).name
        files=[d/file for d in (HERE/"expansion",ARCHIVE/"raw",ARCHIVE/"raw2") if (d/file).is_file()]
        if len(files)!=1:
            raise ValueError(f"Expected exactly one archived record: {file}")
        evidence=audit_record(case,files[0].read_bytes())
        if not all(case[k]==value for k,value in evidence.items()):
            raise ValueError(f"Manifest evidence mismatch: {file}")
        readers.append(dict(id=case["item_id"],cve=case["cve"],product=case["product"],
                            revision=case["revision_date"],source=case["source_url"],sha256=case["source_sha256"],
                            declared_status="",package_group="",exact_match="",notes=""))
        key.append(dict(id=case["item_id"],status=case["status"],group=case["group"],
                        status_pointers=" | ".join(row["status_pointer"] for row in case["versions"])))
    for i,label in enumerate(("a","b")):
        random.Random(SEED+i).shuffle(readers)
        output(RESULTS/f"fresh_reader_{label}.csv",readers)
    output(RESULTS/"fresh_reader_key.csv",key)
    print(dict(cases=len(cases),status=dict(Counter(c["status"] for c in cases)),
               groups=len({c["group"] for c in cases}),human_reviews=0))

if __name__=="__main__":
    main()


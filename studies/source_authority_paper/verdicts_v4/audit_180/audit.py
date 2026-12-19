"""Focused 180-reply two-reader audit. Offline; no annotations are generated."""
import argparse
import json
from collections import defaultdict, Counter
from pathlib import Path
import random
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'review'))
import packets
import score

BASE=HERE/'local'
FIELDS={k:v for k,v in packets.FIELDS.items() if k!='3_records'}

def dataset():
    # Existing loader verifies locked archive hashes before any sample is selected.
    checked, prior=original_dataset()
    first=packets.read_csv(packets.RESULTS/'response_audit.csv')
    fresh=[json.loads(l) for l in (packets.RESULTS/'fresh_run/responses.jsonl').read_bytes().splitlines()]
    rows={r['id']:(1,r) for r in first}
    rows.update({r['id']:(2,r) for r in fresh})
    targets={uid for uid,m in prior.items() if m.get('targeted')}
    assert len(targets)==25
    # Equal allocation by study/model/machine category, cycling nonempty strata.
    # Targeted formatting/truncation checks are excluded before drawing the 155.
    strata=defaultdict(list)
    for uid,(study,r) in rows.items():
        if uid not in targets:
            strata[(study,r['model'],r['category'])].append(uid)
    rng=random.Random(20261218)
    for k in sorted(strata):
        strata[k].sort(); rng.shuffle(strata[k])
    selected=set()
    while len(selected)<155:
        for k in sorted(strata):
            if strata[k] and len(selected)<155:
                selected.add(strata[k].pop())
    public={}; private={}
    for uid in sorted(selected|targets):
        study,r=rows[uid]
        public[uid]={'1_support':dict(reply=packets.mask(r['raw'])),
                     '2_source':dict(reply=r['raw'],prompt=r['prompt'])}
        private[uid]=dict(group=r['group'],gold=r['gold'],machine=r['category'],
                          study=study,sampled=study==2 and uid in selected,targeted=uid in targets,
                          model=r['model'],unit=r['unit'])
    assert len(public)==180 and not(selected & targets)
    return public,private

def configure():
    packets.dataset=dataset
    score.dataset=dataset
    packets.FIELDS=FIELDS
    score.FIELDS=FIELDS

# Retain the original verified loader before substituting the sample wrapper.
original_dataset=packets.dataset
def build():
    public,key=dataset()
    assert not BASE.exists(),'Do not overwrite active reader packets'
    BASE.mkdir(parents=True)
    lock=dict(seed=20261218,key=key,forms={},code={})
    for file in ('packets.py','form.html','guide.md','metrics.py','score.py'):
        lock['code'][file]=packets.digest((packets.HERE/file).read_bytes())
    lock['audit_code_sha256']=packets.digest(Path(__file__).read_bytes())
    for role in 'AB':
        folder=BASE/role; folder.mkdir()
        (folder/'guide.md').write_bytes((packets.HERE/'guide.md').read_bytes())
        for stage,fields in FIELDS.items():
            ids=sorted(public)
            random.Random(f'20261218-{role}-{stage}').shuffle(ids)
            mapping={packets.digest(f'{role}:{stage}:{uid}'.encode())[:16]:uid for uid in ids}
            name=f'{role}_{stage}'
            path=folder/(name+'.html')
            token=packets.write_form(path,role,stage,[dict(id=k,**public[uid][stage]) for k,uid in mapping.items()],fields)
            lock['forms'][name]=dict(token=token,ids=mapping,sha256=packets.digest(path.read_bytes()))
    (BASE/'PRIVATE').mkdir(); (BASE/'returns').mkdir()
    (BASE/'PRIVATE/lock.json').write_text(json.dumps(lock,indent=2,sort_keys=True),encoding='utf8')
    counts=Counter((m['study'],m['model'],m['machine'],'targeted' if m['targeted'] else 'stratified') for m in key.values())
    (HERE/'SAMPLING.json').write_text(json.dumps({'seed':20261218,'n':180,'stratified':155,'targeted':25,
        'strata':[dict(study=k[0],model=k[1],category=k[2],sample=k[3],n=v) for k,v in sorted(counts.items())]},indent=2),encoding='utf8')
    print('Prepared 180 real replies; two independent readers; two passes each; zero ratings.')

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('action',choices=['build','status','freeze','final'])
    action=cli.parse_args().action
    if action=='build': build()
    else:
        lock=json.loads((BASE/'PRIVATE/lock.json').read_bytes())
        assert lock['audit_code_sha256']==packets.digest(Path(__file__).read_bytes()),'Audit protocol changed'
        configure()
        score.main(action,BASE)


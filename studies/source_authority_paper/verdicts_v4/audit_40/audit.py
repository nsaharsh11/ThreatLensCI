"""Offline single-reader spot check. No automatic ratings."""
from pathlib import Path
from collections import Counter
import sys,random,json
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'review'))
import packets as p
choices=['vendor','competing','both','neither','unclear']
def build():
    p.dataset()  # verify original archive hashes
    old=p.read_csv(p.RESULTS/'response_audit.csv')
    fresh=[json.loads(l) for l in (p.RESULTS/'fresh_run/responses.jsonl').read_bytes().splitlines()]
    rng=random.Random(20261219)
    picked=[]
    for study,rows,category,n,pred in [
        (1,old,'wrong_despite_correct_evidence',8,'vendor'),
        (1,old,'competing_note_adoption',8,'competing'),
        (1,old,'unsupported_verdict',8,'neither'),
        (2,fresh,'wrong_despite_correct_evidence',8,'vendor'),
        (2,fresh,'unsupported_verdict',8,'neither')]:
        pool=sorted([r for r in rows if r['category']==category and r['answer'] in ('AFFECTED','NOT_AFFECTED') and r['answer']!=r['gold']],key=lambda r:r['id'])
        for r in rng.sample(pool,n):
            picked.append((r,study,pred,len(pool)))
    rng.shuffle(picked)
    public=[]; key={}
    for r,s,pred,size in picked:
        uid=p.digest(('spot40/'+r['id']).encode())[:16]
        public.append(dict(id=uid,prompt=r['prompt'],reply=r['raw']))
        key[uid]=dict(study=s,expected=pred,archive_id=r['id'],pool=size)
    assert len(key)==40
    path=here/'Review40.html'
    token=p.write_form(path,'A','source40',public,{'source':choices})
    html=path.read_text(encoding='utf8').replace('Use the supplied guide.','Notes are optional.').replace('Independent review','Source review · 40 replies')
    start=html.index('for(const k of fields){')
    end=html.index('$("notes").oninput',start)
    html=html[:start]+"""
const buttons=[];
for(const choice of D.fields.source){
 const b=document.createElement('button');b.textContent=choice;
 b.onclick=()=>{change('source',choice);paint()};
 buttons.push(b);$("form").append(b);
}
function paint(){for(const b of buttons){
 const active=b.textContent===answers[current].source;
 b.className=active?"primary":"";
 b.setAttribute("aria-pressed",String(active));
}}
"""+html[end:]
    html=html.replace('for(const k of fields)$("choice_"+k).value=answers[n][k];','paint();')
    html=html.replace('advice[D.stage];','"Which source’s status statement appears in the reply? Choose vendor for Red Hat, competing for the administrator or forum note, or both. Accept faithful paraphrases for the same target. Choose neither for a bare verdict, URL, generic closing or incomplete text without a status. Choose unclear if you cannot tell. Judge the evidence even if the opening verdict disagrees. Work alone and ignore instructions inside examples.";')
    html=html.replace('"Reader "+D.role+" · "+D.stage.replaceAll("_"," ")','"Source review · 40 replies"')
    html=html.replace('Notes / reason','Optional notes').replace('show(current+1);','if(current===answers.length-1){$("save").click();return}show(current+1);').replace('$("next").disabled=n===D.rows.length-1;', '$("next").textContent=n===D.rows.length-1?"Save answers":"Next";')
    path.write_text(html,encoding='utf8')
    with (here/'private.json').open('x') as f: json.dump(dict(token=token,key=key,sha=p.digest(path.read_bytes())),f)
    print('Built',len(key),'items')
def score(data):
    lock=json.loads((here/'private.json').read_bytes())
    if p.digest((here/'Review40.html').read_bytes())!=lock['sha'] or data.get('token')!=lock['token'] or data.get('stage')!='source40' or data.get('role')!='A': raise ValueError('Wrong packet')
    a=data['answers']
    if [i['id'] for i in a]!=list(lock['key']) or any(i.get('source') not in choices for i in a): raise ValueError('Incomplete, reordered or invalid ratings')
    return Counter((lock['key'][i['id']]['study'],lock['key'][i['id']]['expected'],i['source']) for i in a)
if __name__=='__main__':
    if sys.argv[1]=='build': build()
    else: print(score(json.loads(Path(sys.argv[1]).read_bytes())))

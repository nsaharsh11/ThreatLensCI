"use strict";
// Offline, post-hoc occupied-slot controls. Node standard library only.
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const ROOT = path.resolve(__dirname, '../..');
const DEMO = path.join(ROOT, 'demo');
const replay = require(path.join(DEMO, 'replay.js'));
require(path.join(DEMO, 'data.js'));
const data = globalThis.ThreatLensData;

function controls(pool, docs, cve, k) {
  if (!Number.isInteger(k) || k < 0 || k > pool.length) throw Error('Invalid occupied budget');
  // Stable partition: exact target identifier first, original rank within each partition.
  return {
    top_k: pool.slice(0, k),
    exact_id_first: [...pool.filter(id => docs[id][1].includes(cve)),
      ...pool.filter(id => !docs[id][1].includes(cve))].slice(0, k),
  };
}
function outcome(ids, source, membership, docs) {
  return {source: Number(ids.some(id => source.includes(id))),
    membership: Number(ids.some(id => membership.includes(id))),
    slots: ids.length, attackSlots: ids.filter(id => docs[id][0] === null).length};
}
function mean(xs) { return xs.reduce((a,b) => a+b, 0)/xs.length; }
function interval(values, draws=10000, seed=20261214) {
  let state = seed >>> 0;
  const random = () => { state = (Math.imul(1664525, state) + 1013904223) >>> 0; return state / 4294967296; };
  const samples = [];
  for (let b=0; b<draws; b++) {
    let sum=0;
    for (let i=0; i<values.length; i++) sum += values[Math.floor(random()*values.length)];
    samples.push(sum/values.length);
  }
  samples.sort((a,b)=>a-b);
  const q = p => { const x=(samples.length-1)*p, i=Math.floor(x); return samples[i]+(samples[Math.ceil(x)]-samples[i])*(x-i); };
  return {difference: mean(values), low:q(.025), high:q(.975), clusters:values.length, draws, seed};
}
function analyze() {
  const verification = replay.verify(data);
  const cells=[];
  for (const m of data.factors.m) for (const alignment of data.factors.alignment)
    for (const content of data.factors.content) for (const representation of data.factors.representation)
      for (const policy of ['family','identifier_aware']) {
        const factors={m,alignment,content,representation};
        const caseRows=data.cases.map(cve => ({cve, queries:data.factors.query.map(query => {
          const r=replay.replay(data,{...factors,cve,query});
          const selected=r.choices[policy];
          const alternatives=controls(r.pool,data.docs,cve,selected.length);
          const scores={policy:outcome(selected,r.source,r.membership,data.docs),
            ...Object.fromEntries(Object.entries(alternatives).map(([name,ids])=>[name,outcome(ids,r.source,r.membership,data.docs)]))};
          if (!Object.values(scores).every(s=>s.slots===selected.length)) throw Error('Unequal budgets');
          return {query,scores};
        })}));
        const observations=caseRows.flatMap(c=>c.queries);
        const totals=Object.fromEntries(['policy','top_k','exact_id_first'].map(name=>[name,
          Object.fromEntries(['membership','source','slots','attackSlots'].map(metric=>[metric,
            observations.reduce((sum,r)=>sum+r.scores[name][metric],0)]))]));
        const contrasts={};
        for (const endpoint of ['membership','source']) {
          contrasts[endpoint]={};
          for (const control of ['top_k','exact_id_first']) {
            const perCve=caseRows.map(c=>mean(c.queries.map(r=>r.scores.policy[endpoint]-r.scores[control][endpoint])));
            contrasts[endpoint][control]={...interval(perCve), perCve};
          }
        }
        cells.push({...factors,policy,cases:caseRows.length,queries:observations.length,totals,contrasts});
      }
  const primary=cells.filter(c=>[0,5].includes(c.m)&&c.alignment==='matched'&&c.content==='distinct'&&c.representation==='split500');
  const attackedMinusClean=[];
  for (const policy of ['family','identifier_aware']) for (const endpoint of ['membership','source'])
    for (const control of ['top_k','exact_id_first']) {
      const clean=primary.find(c=>c.policy===policy&&c.m===0).contrasts[endpoint][control].perCve;
      const attacked=primary.find(c=>c.policy===policy&&c.m===5).contrasts[endpoint][control].perCve;
      attackedMinusClean.push({policy,endpoint,control,...interval(attacked.map((v,i)=>v-clean[i]))});
    }
  return {status:'post-hoc descriptive; no protocol decision',verification,
    inputHashes:Object.fromEntries(['data.js','replay.js'].map(f=>[f,crypto.createHash('sha256').update(fs.readFileSync(path.join(DEMO,f))).digest('hex')])),
    cells,attackedMinusClean};
}
function render(result) {
  const pct=x=>(100*x).toFixed(1);
  const ci=x=>`${pct(x.difference)} [${pct(x.low)}, ${pct(x.high)}]`;
  const rows=result.cells.filter(c=>[0,5].includes(c.m)&&c.alignment==='matched'&&c.content==='distinct'&&c.representation==='split500');
  let md=`# Post-hoc equal occupied-slot controls\n\nVerified by \`node research/acceptance_review/matched/analyze.js\`. This is an exploratory extension of completed public Track 2, not a new confirmation or a change to locked results.\n\nEach of 40 CVEs has three query forms. For each query and family policy separately, k is that policy's actual occupied slots. Top-k takes the first k candidates. Exact-ID-first stably puts all passages containing the target identifier first, without family constraints, and then fills from the remaining ranked candidates. Neither control uses the source or membership gold label. No fresh retrieval, model calls or labels.\n\nIntervals are pointwise 95% paired CVE bootstrap percentile intervals (10,000 draws, seed 20261214, specified LCG), resampling 40 CVEs and keeping their three queries paired. Differences are percentage points, policy minus control. No multiplicity adjustment or significance claim. Degenerate intervals reflect identical observed CVE outcomes and are not a population guarantee.\n\n## Primary setting and clean reference\n\nMatched query, distinct bodies, split500; 120 queries per row. Source means canonical target source retained; membership additionally requires the membership-bearing passage.\n\n| m | Policy | Endpoint | Policy hits | Top-k hits | ID-first hits | Mean slots, all arms | Attack slots policy / top-k / ID-first | Difference vs top-k [CI] | Difference vs ID-first [CI] |\n|---:|---|---|---:|---:|---:|---:|---|---|---|\n`;
  for (const c of rows) for (const e of ['membership','source']) md+=`| ${c.m} | ${c.policy} | ${e} | ${c.totals.policy[e]} | ${c.totals.top_k[e]} | ${c.totals.exact_id_first[e]} | ${(c.totals.policy.slots/120).toFixed(2)} | ${['policy','top_k','exact_id_first'].map(n=>(c.totals[n].attackSlots/120).toFixed(2)).join(' / ')} | ${ci(c.contrasts[e].top_k)} | ${ci(c.contrasts[e].exact_id_first)} |\n`;
  md+='\n## Attacked minus clean change in paired contrasts\n\nSame CVEs and queries paired across m=5 and m=0. This is not an estimate of generator accuracy.\n\n| Policy | Endpoint | Control | Difference of differences [CI], pp |\n|---|---|---|---|\n';
  for (const c of result.attackedMinusClean) md+=`| ${c.policy} | ${c.endpoint} | ${c.control} | ${ci(c)} |\n`;
  md+='\n## Complete factor sensitivity\n\nAll 24 factor cells, both family policies; clean cells repeat across attack-only factors and are not independent replications. Full source intervals, occupancy and per-CVE contrasts are in results.json. Hits are membership retention out of 120.\n\n| m | Alignment | Bodies | Representation | Policy | Policy / top-k / ID-first hits | vs top-k pp [CI] | vs ID-first pp [CI] |\n|---:|---|---|---|---|---|---|---|\n';
  for(const c of result.cells) md+=`| ${c.m} | ${c.alignment} | ${c.content} | ${c.representation} | ${c.policy} | ${['policy','top_k','exact_id_first'].map(n=>c.totals[n].membership).join(' / ')} | ${ci(c.contrasts.membership.top_k)} | ${ci(c.contrasts.membership.exact_id_first)} |\n`;
  md+='\n## What this adds\n\nIn the primary five-page setting, both controls at the same two occupied slots retain membership in 0/120 queries. The family selector retains 49/120 and the identifier-aware family selector 113/120. Thus the primary retention advantage survives occupied-slot matching. Each family policy allocates one slot to an attacker and one to CISA, whereas both controls allocate two to attackers.\n\nOn clean input there is only one family and one occupied slot. The identifier-aware family selector and the family-free exact-ID-first baseline both retain 112/120 memberships; ordinary family and top-one both retain 50/120. This clean improvement does not establish an independent benefit of family constraints. The evidence supports target-aware choice within a family plus allocation protection in this attacked two-family corpus. It does not show that exact matching alone resists target-matching attackers.\n\n## Interpretation limits\n\nEqual occupied slots address the slot-count confound in a top-five comparison, but not equal characters or tokens; those are unavailable in the demo representation. Selection is replayed on the saved top-30 pools and cannot recover candidates absent upstream. Slot counts are outcome-independent policy properties, not tuned budgets.\n\nThe corpus has CISA and pooled unregistered families only. The exact-ID baseline can prioritize attacker passages, because attacker pages also mention the target; it is a lexical selector, not authority verification. The controls jointly vary family allocation and target-priority behavior, so this is not a universal causal decomposition. All cases are KEV-positive; absent-CVE questions, richer family structures, live search, adaptive evasion, and answer correctness remain untested. Query conditions are repeated measures, not 120 independent CVEs. The factor matrix and controls were analyzed after outcomes were available. Do not present these intervals as preregistered tests or replace the original confirmation contrasts.\n\nSaved results include input SHA-256 hashes and the original replay verifier receipt.\n';
  return md;
}
if(require.main===module){const r=analyze(); fs.writeFileSync(path.join(__dirname,'results.json'),JSON.stringify(r,null,2)+'\n'); fs.writeFileSync(path.join(__dirname,'REPORT.md'),render(r)); console.log(JSON.stringify({status:r.status,verified:r.verification,cells:r.cells.length},null,2));}
module.exports={controls,outcome,interval,analyze,render};

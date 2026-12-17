'use strict';
const assert = require('node:assert/strict');
const {analyze,classify,states}=require('./analyze.cjs');
const r=analyze();
assert.deepEqual(r.inputHashes, {'data.js':'9580a6b4867f71c90dd0a81bb0cb6476103a7273284cbb38599935505c33b4a3','replay.js':'5398c9551c8e2a478a753cc2b925e70bdcd0789121c55c3cfdd5cc1a868cfe74'});
function synthetic(pool,source,fact) {return {available:{membership:pool},scores:{p:{source,membership:fact}}};}
assert.equal(classify(synthetic(false,false,false),'p'),states[0]);
assert.equal(classify(synthetic(false,true,false),'p'),states[0]);
assert.equal(classify(synthetic(true,false,false),'p'),states[1]);
assert.equal(classify(synthetic(true,true,false),'p'),states[2]);
assert.equal(classify(synthetic(true,true,true),'p'),states[3]);
assert.throws(()=>classify(synthetic(true,false,true),'p'));
assert.throws(()=>classify(synthetic(false,true,true),'p'));
const sum = a=>a.reduce((x,y)=>x+y,0);
function marginals(mat,from,to) {
  for(const s of states) {
    assert.equal(sum(Object.values(mat[s])),from[s]);
    assert.equal(sum(states.map(t=>mat[t][s])),to[s]);
  }
  assert.equal(sum(states.flatMap(s=>Object.values(mat[s]))),120);
}
for(const p of Object.keys(r.counts[0])) {
  marginals(r.cleanToAttack[p],r.counts[0][p],r.counts[5][p]);
  for(const m of [0,5]) for(const s of states) assert.equal(sum(Object.values(r.byQuery[m]).map(q=>q[p][s])),r.counts[m][p][s]);
}
for(const m of [0,5]) marginals(r.familyToIdentifier[m],r.counts[m].family,r.counts[m].identifier_aware);
const ex=r.examples.find(e=>e.cve==='CVE-2021-40407' && e.policy==='family' && e.m===0 && e.state===states[2]);
assert(ex,'Known passage locality example preserved');
const engine=require('../../demo/replay.js');
const data=globalThis.ThreatLensData;
const key=Object.keys(data.conditions)[0];
data.conditions[key][3][0][0]=!data.conditions[key][3][0][0];
assert.throws(()=>engine.verify(data));
data.conditions[key][3][0][0]=!data.conditions[key][3][0][0];
console.log('PASS: frozen hashes and full replay; classification edge cases; paired margins; query totals; locality example; altered reference rejected');

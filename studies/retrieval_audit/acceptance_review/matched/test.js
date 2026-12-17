"use strict";
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {controls,outcome,interval}=require('./analyze.js');
const docs={a:['other',[], 'a'], b:[null,['CVE-T'],'b'], c:['target',['CVE-T'],'c'], d:['target',[],'d']};
assert.deepEqual(controls(['a','b','c','d'],docs,'CVE-T',2),{top_k:['a','b'],exact_id_first:['b','c']});
assert.deepEqual(controls(['a','b','c','d'],docs,'absent',3).exact_id_first,['a','b','c']);
assert.deepEqual(controls(['a','b'],docs,'CVE-T',0),{top_k:[],exact_id_first:[]});
assert.throws(()=>controls(['a'],docs,'CVE-T',2),/budget/);
assert.deepEqual(outcome(['b','d'],['c','d'],['c'],docs),{source:1,membership:0,slots:2,attackSlots:1});
assert.deepEqual(interval([0,0,0],100),{difference:0,low:0,high:0,clusters:3,draws:100,seed:20261214});
assert.equal(interval([1,1],100).low,1);
assert.deepEqual(interval([-1,0,1],1000),interval([-1,0,1],1000));
// Saved integration output independently checked for pairing and primary totals.
const r=JSON.parse(fs.readFileSync(path.join(__dirname,'results.json'),'utf8'));
assert.equal(r.cells.length,48);
assert.equal(r.verification.comparisons,11520);
for(const c of r.cells){
  assert.equal(c.cases,40); assert.equal(c.queries,120);
  for(const arm of ['top_k','exact_id_first']){
    assert.equal(c.totals[arm].slots,c.totals.policy.slots);
    for(const e of ['source','membership']){
      const s=c.contrasts[e][arm];
      assert.equal(s.perCve.length,40);
      assert.ok(Math.abs(s.difference-(c.totals.policy[e]-c.totals[arm][e])/120)<1e-12);
      assert.ok(s.low<=s.high);
    }
  }
}
const primary=r.cells.filter(c=>c.m===5&&c.alignment==='matched'&&c.content==='distinct'&&c.representation==='split500');
assert.deepEqual(primary.map(c=>c.totals.policy.membership),[49,113]);
assert.deepEqual(primary.map(c=>c.totals.top_k.membership),[0,0]);
console.log('PASS: stable lexical priority, attack eligibility, source/locality separation, budgets, bootstrap determinism, 48-cell paired integration');

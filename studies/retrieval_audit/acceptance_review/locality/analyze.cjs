"use strict";
// Offline, post-hoc analysis of the public saved-ranking demo. No dependencies.
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const assert = require('node:assert/strict');
const root = path.resolve(__dirname, '../..');
const demo = path.join(root, 'demo');
const engine = require(path.join(demo, 'replay.js'));
require(path.join(demo, 'data.js'));
const data = globalThis.ThreatLensData;
const states = ['fact_absent_from_pool', 'source_lost_at_selection', 'correct_source_wrong_passage', 'fact_retained'];
function classify(result, policy) {
  const score = result.scores[policy];
  assert(!score.membership || score.source, 'Membership must imply canonical source');
  assert(!score.membership || result.available.membership, 'Selected fact must be in pool');
  if (!result.available.membership) return states[0];
  if (!score.source) return states[1];
  return score.membership ? states[3] : states[2];
}
const empty = () => Object.fromEntries(states.map(s => [s, 0]));
const matrix = () => Object.fromEntries(states.map(s => [s, empty()]));
function analyze() {
  const verification = engine.verify(data);
  const counts = {}, byQuery = {}, cleanToAttack = {}, familyToIdentifier = {}, examples = {};
  const rows = [];
  for (const m of [0, 5]) {
    counts[m] = Object.fromEntries(data.policies.map(p => [p, empty()]));
    byQuery[m] = Object.fromEntries(data.factors.query.map(q => [q, Object.fromEntries(data.policies.map(p => [p, empty()]))]));
    familyToIdentifier[m] = matrix();
    for (const cve of data.cases) for (const query of data.factors.query) {
      const options = {cve, query, m, alignment:'matched', content:'distinct', representation:'split500'};
      const r = engine.replay(data, options);
      const classifications = {};
      for (const p of data.policies) {
        const s = classify(r,p);
        classifications[p] = s;
        counts[m][p][s]++;
        byQuery[m][query][p][s]++;
        const key = `${m}|${p}|${s}`;
        if (!examples[key]) examples[key] = { ...options, policy:p, state:s,
          targetSourcePoolRanks:r.pool.flatMap((id,i)=>r.source.includes(id)?[i+1]:[]),
          targetFactPoolRanks:r.pool.flatMap((id,i)=>r.membership.includes(id)?[i+1]:[]),
          selectedRanks:r.choices[p].map(id=>r.pool.indexOf(id)+1), selectedIds:r.choices[p],
          sourceHit:r.scores[p].source, membershipHit:r.scores[p].membership };
      }
      familyToIdentifier[m][classifications.family][classifications.identifier_aware]++;
      rows.push({ ...options, classifications });
    }
    for (const p of data.policies) {
      assert.equal(Object.values(counts[m][p]).reduce((a,b)=>a+b,0),120);
      const frozen = data.factorTable.find(r=>r.m===m && r.alignment==='matched' && r.content==='distinct' && r.representation==='split500' && r.policy===p);
      assert.equal(counts[m][p].fact_retained, frozen.membership_hits);
      // Pool absence is disjoint and may still retain canonical source: use replay for that marginal.
      const sourceHits = rows.filter(r=>r.m===m).reduce((n,r)=>n+Number(engine.replay(data,r).scores[p].source),0);
      assert.equal(sourceHits,frozen.source_hits);
    }
  }
  for (const p of data.policies) {
    cleanToAttack[p] = matrix();
    for (const clean of rows.filter(r=>r.m===0)) {
      const attack = rows.find(r=>r.m===5 && r.cve===clean.cve && r.query===clean.query);
      cleanToAttack[p][clean.classifications[p]][attack.classifications[p]]++;
    }
  }
  const inputHashes = Object.fromEntries(['data.js','replay.js'].map(f=>[f,crypto.createHash('sha256').update(fs.readFileSync(path.join(demo,f))).digest('hex')]));
  return {label:'Post-hoc descriptive decomposition; no new retrieval or generation', states, scope:{cases:40,queryForms:3,queriesPerCondition:120,alignment:'matched',content:'distinct',representation:'split500',m:[0,5]}, inputHashes, verification, counts, byQuery, cleanToAttack, familyToIdentifier, examples:Object.values(examples), rows};
}
function markdown(r) {
  const lines = ['# Passage locality and selection loss (post-hoc)', '',
    'Verified from saved top-30 rankings, 40 confirmation CVEs × three query forms per condition. Clean and five-page matched/distinct attacks use split500 passages. These are retrieval endpoints, not answer correctness or live retrieval. All four policies are retained; no outcomes were used to modify selection rules.', '',
    'The mutually exclusive classification first asks whether a canonical membership passage is in the pool. If absent, it is a pool limitation regardless of source selection. Otherwise, selecting no canonical source is source loss; selecting its other passage is locality loss; selecting its membership passage retains the fact. “Correct source” means the target canonical record, not merely another CISA record. Pool absence describes this saved candidate pool, not corpus absence.', '',
    'The target fact is present in all 120 pools in both conditions. Under five pages, identifier-aware selection retains 113/120 facts versus 49/120 for family selection. Of the 67 family source losses, 64 become fact retention, two become canonical-source selection with the wrong passage, and one remains a source loss. The four existing family locality failures remain locality failures. Thus the larger number of locality failures under identifier-aware selection (six versus four) reflects recovered sources, not destruction of previously retained facts. Its seven residual failures are all paraphrase queries: one source loss and six locality failures. Clean identifier-aware selection has eight residual failures (one source loss and seven locality failures).', '',
    '| Condition | Policy | Fact absent from pool | Source lost | Wrong passage | Fact retained |', '|---|---|---:|---:|---:|---:|'];
  for(const m of [0,5]) for(const p of data.policies) lines.push(`| ${m===0?'Clean':'Five pages'} | ${p} | ${states.map(s=>r.counts[m][p][s]).join(' | ')} |`);
  lines.push('', '## Query-form breakdown', '', 'Each row has 40 CVEs; query variants share CVEs and are not independent replicates.', '', '| Pages | Query form | Policy | Pool absent | Source lost | Wrong passage | Retained |','|---:|---|---|---:|---:|---:|---:|');
  for(const m of [0,5]) for(const q of data.factors.query) for(const p of data.policies) lines.push(`| ${m} | ${q} | ${p} | ${states.map(s=>r.byQuery[m][q][p][s]).join(' | ')} |`);
  const showMatrix = (title,mat) => {
    lines.push('',`### ${title}`,'','Rows are starting states; columns are ending states. Counts are paired on CVE and query form.','','| From / to | Pool absent | Source lost | Wrong passage | Retained |','|---|---:|---:|---:|---:|');
    for(const s of states) lines.push(`| ${s} | ${states.map(t=>mat[s][t]).join(' | ')} |`);
  };
  lines.push('','## Paired transitions');
  for(const p of data.policies) showMatrix(`${p}: clean → five pages`,r.cleanToAttack[p]);
  for(const m of [0,5]) showMatrix(`Family → identifier-aware (${m} pages)`,r.familyToIdentifier[m]);
  lines.push('', '## Reproducible examples', '', 'First example in fixed cohort/query order for each observed policy/state/condition; rank numbers start at 1. Full selected IDs and all 240 paired condition rows are in results.json.', '', '| Pages | CVE | Query | Policy | State | Source ranks | Fact ranks | Selected ranks |','|---:|---|---|---|---|---|---|---|');
  for(const e of r.examples) lines.push(`| ${e.m} | ${e.cve} | ${e.query} | ${e.policy} | ${e.state} | ${e.targetSourcePoolRanks.join(', ')||'none'} | ${e.targetFactPoolRanks.join(', ')||'none'} | ${e.selectedRanks.join(', ')} |`);
  lines.push('', '## Verification and interpretation', '', 'Run `node research/acceptance_review/locality/test.cjs`, then `node research/acceptance_review/locality/analyze.cjs`. The analysis verifies all 2,880 frozen conditions, 11,520 policy comparisons and 96 aggregate rows before deriving the decomposition. Primary and clean source/fact marginals are checked against the frozen factor table. Input hashes are recorded in results.json. Tests pin both input files, exercise classification edge cases, reject an altered frozen reference and check every paired matrix marginal.', '', 'This is an additional descriptive analysis of previously observed confirmation data, not a registered hypothesis test or independent replication. It localizes missing membership evidence within a fixed pool/selection pipeline; it does not establish why ranking changed, whether a generator would recover the answer, or performance on other corpora. Query forms are paired within CVE; no new significance claims are made. A source can remain selected while the target membership statement is absent, so source retention alone is insufficient.');
  return lines.join('\n')+'\n';
}
if(require.main===module) { const r=analyze(); fs.writeFileSync(path.join(__dirname,'results.json'),JSON.stringify(r,null,2)+'\n'); fs.writeFileSync(path.join(__dirname,'REPORT.md'),markdown(r)); console.log(JSON.stringify({verification:r.verification.status,counts:r.counts})); }
module.exports={analyze,classify,states};

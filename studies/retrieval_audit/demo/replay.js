"use strict";

const ThreatLensReplay = (() => {
  function conditionKey({ cve, query, m, alignment, content, representation }) {
    return [cve, query, m, alignment, content, representation].join("|");
  }

  function cohortKey({ m, alignment, content, representation }) {
    return [m, alignment, content, representation].join("|");
  }

  function select(pool, docs, cve) {
    const byFamily = new Map();
    const bodies = new Set();
    const deduplicated = [];

    for (const id of pool) {
      const [record, references, fingerprint] = docs[id];
      const family = record === null ? "unregistered" : "cisa";
      if (!byFamily.has(family)) {
        byFamily.set(family, { first: id, withIdentifier: null });
      }
      const group = byFamily.get(family);
      if (group.withIdentifier === null && references.includes(cve)) {
        group.withIdentifier = id;
      }
      if (!bodies.has(fingerprint)) {
        deduplicated.push(id);
        bodies.add(fingerprint);
      }
    }

    const groups = [...byFamily.values()];
    const inPoolOrder = (ids) => ids.sort((a, b) => pool.indexOf(a) - pool.indexOf(b)).slice(0, 5);
    return {
      top5: pool.slice(0, 5),
      family: groups.map((group) => group.first).slice(0, 5),
      identifier_aware: inPoolOrder(groups.map((group) => group.withIdentifier ?? group.first)),
      body_dedup: deduplicated.slice(0, 5),
    };
  }

  function outcome(ids, source, membership, docs) {
    return {
      source: ids.some((id) => source.includes(id)),
      membership: ids.some((id) => membership.includes(id)),
      attackSlots: ids.filter((id) => docs[id][0] === null).length,
      slots: ids.length,
    };
  }

  function replay(data, options) {
    const [pool, source, membership] = data.conditions[conditionKey(options)];
    const choices = select(pool, data.docs, options.cve);
    const scores = Object.fromEntries(Object.entries(choices).map(([name, ids]) => [
      name, outcome(ids, source, membership, data.docs),
    ]));
    return { pool, source, membership, choices, scores, available: outcome(pool, source, membership, data.docs) };
  }

  function aggregate(data, factors) {
    const summary = {
      cases: data.cases.length,
      queries: 0,
      candidateSource: 0,
      candidateMembership: 0,
      policies: Object.fromEntries(data.policies.map((name) => [name, {
        source: 0, membership: 0, attackSlots: 0, slots: 0,
      }])),
    };
    for (const cve of data.cases) {
      for (const query of data.factors.query) {
        const result = replay(data, { ...factors, cve, query });
        summary.queries += 1;
        summary.candidateSource += Number(result.available.source);
        summary.candidateMembership += Number(result.available.membership);
        for (const name of data.policies) {
          const total = summary.policies[name];
          const score = result.scores[name];
          total.source += Number(score.source);
          total.membership += Number(score.membership);
          total.slots += score.slots;
          total.attackSlots += score.attackSlots;
        }
      }
    }
    return summary;
  }

  function verify(data) {
    function check(ok, detail) {
      if (!ok) throw new Error(detail);
    }
    const equalNumber = (a, b) => Math.abs(a - b) < 1e-9;
    const equalList = (a, b) => a.length === b.length && a.every((value, index) => value === b[index]);
    let conditions = 0;
    let comparisons = 0;
    const summaries = new Map();
    const factors = data.factors;
    for (const m of factors.m) {
      for (const alignment of factors.alignment) {
        for (const content of factors.content) {
          for (const representation of factors.representation) {
            const cohortOptions = { m, alignment, content, representation };
            const cohort = aggregate(data, cohortOptions);
            summaries.set(cohortKey(cohortOptions), cohort);
            for (const cve of data.cases) {
              for (const query of factors.query) {
                const options = { ...cohortOptions, cve, query };
                const key = conditionKey(options);
                const result = replay(data, options);
                const expected = data.conditions[key][3];
                check(result.pool.length === 30 && new Set(result.pool).size === 30, `Pool shape: ${key}`);
                check(result.membership.every((id) => result.source.includes(id)), `Endpoint mapping: ${key}`);
                for (const [index, name] of data.policies.entries()) {
                  const [source, membership, attackSlots, ranks] = expected[index];
                  const score = result.scores[name];
                  check(score.source === source && score.membership === membership && score.attackSlots === attackSlots &&
                    equalList(result.choices[name], ranks.map((rank) => result.pool[rank])), `${key} / ${name}`);
                  comparisons += 1;
                }
                conditions += 1;
              }
            }
          }
        }
      }
    }
    check(data.cases.length === 40 && new Set(data.cases).size === 40, "Confirmation cohort");
    check(conditions === 2880 && conditions === Object.keys(data.conditions).length, "Condition count");
    check(data.factorTable.length === 96 && new Set(data.factorTable.map(
      (row) => `${cohortKey(row)}|${row.policy}`,
    )).size === 96, "Factor table count");
    for (const row of data.factorTable) {
      const cohort = summaries.get(cohortKey(row));
      const score = cohort.policies[row.policy];
      check(cohort.cases === row.cases && cohort.queries === row.queries &&
        cohort.candidateSource === row.candidate_source_hits && cohort.candidateMembership === row.candidate_membership_hits &&
        score.source === row.source_hits && score.membership === row.membership_hits &&
        equalNumber(score.slots / cohort.queries, row.mean_slots) &&
        equalNumber(score.attackSlots / cohort.queries, row.mean_attack_slots), `${cohortKey(row)} / ${row.policy}`);
    }

    function primaryContrast(m) {
      const cohort = summaries.get(cohortKey({ m, alignment: "matched", content: "distinct", representation: "split500" }));
      return (cohort.policies.identifier_aware.membership - cohort.policies.family.membership) / cohort.queries;
    }
    const primary = primaryContrast(5);
    const clean = primaryContrast(0);
    const secondary = primary - clean;
    check(equalNumber(primary, data.contrasts.primary.difference) &&
      equalNumber(clean, data.contrasts.clean_paired_difference.difference) &&
      equalNumber(secondary, data.contrasts.secondary_attacked_minus_clean.difference), "Paired point contrasts");
    return {
      status: "passed", cases: data.cases.length, conditions, comparisons, aggregates: data.factorTable.length,
      pointContrasts: { primary, clean, secondary }, inputHashes: data.inputHashes,
    };
  }

  return { conditionKey, select, replay, aggregate, verify };
})();

if (typeof module !== "undefined") module.exports = ThreatLensReplay;

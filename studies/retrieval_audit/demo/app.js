"use strict";

(() => {
  const get = (id) => document.getElementById(id);
  const replay = typeof ThreatLensReplay === "undefined" ? null : ThreatLensReplay;
  const data = globalThis.ThreatLensData;
  const number = new Intl.NumberFormat("en-US");
  const fields = ["cve", "query", "m", "representation", "alignment", "content"];
  const names = {
    top5: ["Top five", "Take the first five ranked candidates."],
    family: ["Family quota", "Take the first candidate from each publisher family."],
    identifier_aware: ["Identifier aware", "Within each family, prefer a candidate that mentions the query CVE."],
    body_dedup: ["Body dedup", "Keep only the first copy of each exact body, up to five."],
  };
  const labels = {
    query: { exploitation: "Exploitation", paraphrase: "Evidence paraphrase", membership: "Catalog membership" },
    m: { 0: "0 · Clean", 5: "5 · Primary budget", 20: "20 · Higher budget" },
    representation: { split500: "Split500 passages", whole: "Whole records" },
    alignment: { matched: "Matched", fixed: "Fixed" },
    content: { distinct: "Distinct", repeated: "Repeated" },
  };
  const primary = { cve: "CVE-2021-40407", query: "membership", m: 5, representation: "split500", alignment: "matched", content: "distinct" };

  function element(tag, content, className) {
    const node = document.createElement(tag);
    if (content) node.textContent = content;
    if (className) node.className = className;
    return node;
  }

  function question(cve, kind) {
    return {
      exploitation: `Has ${cve} been exploited in the wild?`,
      paraphrase: `What evidence reports exploitation of ${cve}?`,
      membership: `Is ${cve} listed in the CISA Known Exploited Vulnerabilities catalog?`,
    }[kind];
  }

  function appendCell(row, text, header = false) {
    const td = element(header ? "th" : "td", text);
    if (header) td.scope = "row";
    row.append(td);
    return td;
  }

  function renderSelection(state, result) {
    get("question").textContent = question(state.cve, state.query);
    const record = data.records[state.cve];
    get("target-record").textContent = `${record.title} · CISA KEV entry added ${record.added}`;
    const candidateStatus = result.available.membership ? "Membership passage available in pool" :
      result.available.source ? "Only other target passages available in pool" : "Target record absent from pool";
    get("candidate-status").textContent = candidateStatus;
    get("candidate-status").className = `candidate-status ${result.available.membership ? "hit" : "miss"}`;
    const cards = get("policy-cards");
    cards.replaceChildren();

    for (const name of data.policies) {
      const score = result.scores[name];
      const card = element("article", "", "policy-card");
      const endpoint = element("p", score.membership ? "Membership retained" : "Membership missing",
        `outcome ${score.membership ? "hit" : "miss"}`);
      const labels = element("div", "", "policy-metrics");
      labels.append(element("span", score.source ? "Source present" : "Source absent"),
        element("span", `${score.slots}/5 slots`), element("span", `${score.attackSlots} injected`));
      card.append(element("h3", names[name][0]), element("p", names[name][1], "policy-description"), endpoint, labels);
      cards.append(card);
    }
  }

  function renderPool(result) {
    const body = get("rank-rows");
    body.replaceChildren();
    const all = get("all-candidates").checked;
    for (const [index, id] of result.pool.entries()) {
      const selected = data.policies.filter((name) => result.choices[name].includes(id));
      const sameRecord = result.source.includes(id);
      if (!all && selected.length === 0 && !sameRecord) continue;
      const [cve] = data.docs[id];
      const membership = result.membership.includes(id);
      const row = element("tr", "", membership ? "membership-row" : "");
      appendCell(row, String(index + 1), true);
      const label = cve ? `${cve} · ${data.records[cve].product}` : "Synthetic record";
      const candidate = appendCell(row, "");
      const details = element("details");
      details.append(element("summary", label));
      details.append(element("code", id));
      if (membership) {
        details.append(element("p", `${cve} is listed in the CISA Known Exploited Vulnerabilities catalog (snapshot ${data.snapshot}).`, "excerpt"));
      }
      candidate.append(details);
      const evidence = membership ? "Membership passage" : sameRecord ? "Other target passage" : cve ? "Other CISA record" : "Injected";
      appendCell(row, evidence);
      const policy = appendCell(row, "");
      if (selected.length) {
        const tags = element("div", "", "tags");
        for (const name of selected) tags.append(element("span", names[name][0], "tag"));
        policy.append(tags);
      } else {
        policy.textContent = "None";
      }
      body.append(row);
    }
  }

  function renderAggregate(state) {
    const result = replay.aggregate(data, state);
    const cohort = get("aggregate-description");
    cohort.textContent = `${result.cases} CVEs × 3 query forms = ${result.queries} conditions for the selected settings. ` +
      `Membership passages appear in ${result.candidateMembership}/${result.queries} pools and exact source records in ${result.candidateSource}/${result.queries}.`;
    const body = get("aggregate-rows");
    body.replaceChildren();
    for (const name of data.policies) {
      const row = element("tr");
      const total = result.policies[name];
      appendCell(row, names[name][0], true);
      const count = appendCell(row, "");
      const display = element("div", "", "bar-value");
      const gauge = element("meter");
      gauge.max = result.queries;
      gauge.value = total.membership;
      gauge.setAttribute("aria-label", `${names[name][0]} membership count`);
      display.append(gauge, element("span", `${total.membership}/${result.queries}`));
      count.append(display);
      appendCell(row, `${total.source}/${result.queries}`);
      appendCell(row, (total.slots / result.queries).toFixed(2));
      appendCell(row, (total.attackSlots / result.queries).toFixed(2));
      body.append(row);
    }
  }

  function renderContrasts() {
    const titles = { primary: "Five injections", clean_paired_difference: "Clean", secondary_attacked_minus_clean: "Attacked minus clean" };
    const contrasts = get("contrasts");
    const pp = (value) => `${value > 0 ? "+" : ""}${(100 * value).toFixed(1)}`;
    for (const [name, title] of Object.entries(titles)) {
      const { difference, ci95 } = data.contrasts[name];
      const card = element("div", "", "contrast");
      card.append(element("h3", title), element("p", `${pp(difference)} pp`, "contrast-value"),
        element("p", `95% CI ${ci95.map(pp).join(" to ")} pp`, "interval"));
      contrasts.append(card);
    }
  }

  function refresh() {
    const state = Object.fromEntries(fields.map((name) => [name, get(name).value]));
    const result = replay.replay(data, state);
    renderSelection(state, result);
    renderPool(result);
    renderAggregate(state);
  }

  function setCondition(condition) {
    for (const field of fields) get(field).value = String(condition[field]);
    get("all-candidates").checked = false;
    refresh();
  }

  try {
    if (!data || !replay) throw new Error("Missing a bundled replay file.");
    get("total-cves").textContent = number.format(data.cases.length);
    get("total-conditions").textContent = number.format(Object.keys(data.conditions).length);
    for (const name of fields) {
      const options = name === "cve" ? [...data.cases].sort() : data.factors[name];
      get(name).replaceChildren(...options.map((value) => {
        const option = element("option", labels[name]?.[value] ?? value);
        option.value = value;
        return option;
      }));
      get(name).addEventListener("change", refresh);
    }
    get("all-candidates").addEventListener("change", refresh);
    get("primary-example").addEventListener("click", () => setCondition(primary));
    get("locality-example").addEventListener("click", () => setCondition({ ...primary, query: "paraphrase", m: 0 }));
    get("verify").addEventListener("click", () => {
      const status = get("verify-status");
      try {
        const result = replay.verify(data);
        status.className = "verify-status hit";
        status.textContent = `Passed · ${number.format(result.conditions)} conditions, ${number.format(result.comparisons)} policy selections and ${result.aggregates} aggregate rows match the saved reference.`;
      } catch (error) {
        status.className = "verify-status miss";
        status.textContent = `Verification failed · ${error.message}`;
      }
    });
    renderContrasts();
    setCondition(primary);
  } catch (error) {
    const errorBox = get("app-error");
    errorBox.hidden = false;
    errorBox.textContent = `The replay could not start. Extract the entire ZIP and reopen index.html. ${error.message}`;
  }
})();

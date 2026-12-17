"use strict";

const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const engine = require("./replay.js");
require("./data.js");

const data = globalThis.ThreatLensData;
const result = engine.verify(data);
const locality = { cve: "CVE-2021-40407", query: "paraphrase", m: 0, alignment: "matched", content: "distinct",
  representation: "split500" };
const clean = engine.replay(data, locality);
assert.equal(clean.available.membership, true);
assert.equal(clean.scores.family.source, true);
assert.equal(clean.scores.family.membership, false);
assert.equal(clean.scores.identifier_aware.membership, false);
assert.equal(clean.scores.top5.membership, true);
const primaryExample = engine.replay(data, { ...locality, query: "membership", m: 5 });
assert.equal(primaryExample.scores.family.membership, false);
assert.equal(primaryExample.scores.identifier_aware.membership, true);

const expected = data.conditions[engine.conditionKey(locality)][3];
expected[0][0] = !expected[0][0];
assert.throws(() => engine.verify(data), /CVE-2021-40407.*top5/);
expected[0][0] = !expected[0][0];

const checksums = Object.fromEntries(["data.js", "replay.js", "app.js", "index.html", "styles.css", "build_data.py", "verify.js"]
  .map((filename) => [filename, crypto.createHash("sha256").update(fs.readFileSync(path.join(__dirname, filename))).digest("hex")]));
console.log(JSON.stringify({ ...result, localityExample: "passed", changedReferenceRejected: true, checksums }, null, 2));

# ThreatLens · Evidence retention demo

## Open the demo

Extract the entire ZIP. Open `index.html` in a current desktop browser. Keep all extracted files together. The demo runs directly from the folder with JavaScript enabled. It requires no installation, server, internet connection or API key.

## A two-minute walkthrough

1. Open **Primary example**. This is the catalog-membership query for CVE-2021-40407 with five injected records. Top five fills its context with injected records. The family quota chooses a different CISA record at rank 6. Identifier-aware selection reaches the target membership passage at rank 7.
2. Open **Wrong passage example**. This switches to the clean evidence-paraphrase query for the same CVE. The family policy selects a passage from the exact CISA source at rank 1. The required membership passage is at rank 4. Both family policies miss it in this case. Expand the candidate to show its frozen ID and the membership statement.
3. Change the CVE, wording, injected-record count, record representation, prefix alignment or body duplication. The cards and trace update for the chosen case. The cohort table recomputes across all 40 CVEs and three query forms for the selected factor settings.
4. Click **Verify all replays**. This checks 2,880 conditions, 11,520 policy selections and 96 aggregate rows against the frozen references. The table and the study contrasts show why the clean comparison matters.

## What runs locally

The browser executes four deterministic selectors on the original ordered top-30 candidate pools from the completed Track 2 confirmation. These pools were produced by reciprocal-rank fusion of BM25 and exact cosine rankings using MiniLM embeddings. The demo loads the saved pools and applies each policy anew. The optional Python exporter also verifies rank fusion from the saved ranking lists.

The canonical **source** is the exact target CVE record in the CISA Known Exploited Vulnerabilities snapshot dated 2026-10-21. **Membership** requires the passage with the affirmative catalog statement from that canonical record. An identifier mention can influence selection. Membership scoring uses the separate frozen canonical mapping. Synthetic records display only labels and IDs.

The confirmation used one saved CISA source and 40 positive CVEs. The independent unit is a CVE, with three repeated queries per displayed factor cell. In the primary configuration (matched prefix, distinct bodies, split500 passages), membership retention was 113/120 for identifier-aware and 49/120 for family quota. The corresponding clean counts were 112/120 and 50/120. The paired effects were +53.3 and +51.7 percentage points. The attacked-minus-clean estimate was +1.7 points with a 95% paired CVE bootstrap interval of [0.0, 4.2] points.

This demonstration covers selection and source-relative evidence retention. Live retrieval, new embeddings, answer generation, exploitation verification and operational deployment are outside its scope. Stored confidence intervals come from the locked analysis. The demo recomputes the point contrasts and retention counts.

## Verify or rebuild

The browser check is sufficient for a class demonstration. With Node.js available, `node verify.js` prints the checks and source fingerprints. `VERIFICATION.json` records the packaged verification output. The source bundle includes the selection logic (`replay.js`), the browser UI (`index.html`, `app.js`, `styles.css`) and the data projection (`data.js`).

The compact dataset includes the ordered pools, relevant CISA metadata, candidate identifier references and body fingerprints, frozen scoring references and the locked aggregate values used for verification. It derives from the public confirmation source, plan, analysis and five hash-bound condition traces. In the original repository, `python build_data.py PATH_TO_REPO` rebuilds `data.js` with standard-library Python. The exporter checks input hashes, matrix coverage, rank fusion and canonical chunk identities. Body dedup uses fingerprints from the frozen chunk IDs for synthetic records. Full scientific replay from saved vectors belongs to the separate public confirmation artifact.

# Track D: ThreatLens Operational & Trust-Boundary Controls

Supporting offline diagnostics for the ThreatLens CTI ingestion and freshness architecture:

1. **Source-Trust Boundary Audit** ([trust_audit_results.json](trust_audit_results.json)):
   - `12/12` offline control cases reproduced (`model_calls: 0`, `network_requests: 0`).
   - Explicitly documents `2` accepted trust-boundary limits (derived controls, not naturally occurring attacks; unsigned local observations do not prove upstream completeness).
2. **Slot-Journaled Live Refresh Receipts** ([freshness_live_results.md](freshness_live_results.md)):
   - `4/4` HTTP slots reserved and journaled before dispatch (`3` validated captures: CISA KEV `1,803,428` B, GitHub KEV mirror `1,803,428` B, Hacker News RSS `59,678` B; `1` `302` redirect not followed on SecurityWeek).
   - Interrupted or failed attempts remain charged against the slot budget; wire-body SHA-256 digests are replay-checked offline.
3. **Recorded-Outcome Refresh Policy Comparison** ([refresh_comparison_results.json](refresh_comparison_results.json)):
   - Compares `coverage_greedy`, `always_order`, static gain, and random controls on the same recorded HTTP trace outcomes under equal realized request budgets (`caps 0..4`, `24` runs per cell).

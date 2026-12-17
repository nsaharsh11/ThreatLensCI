"""Standalone unit tests for the ThreatLens deterministic governance package."""
from __future__ import annotations

import os
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from governance import diversity, entities, escalation, masking, verify  # noqa: E402
from governance.severity import Severity, infer_from_evidence, infer_from_query, policy_for, resolve  # noqa: E402

NOW = datetime(2026, 11, 7, tzinfo=timezone.utc)


def _kev_chunk(cid: str, cve: str, ransomware: str | None = None, day: str = "2024-04-12") -> dict:
    text = f"CISA KEV Entry {cve}: Example. Required Action: Apply updates per vendor instructions."
    if ransomware:
        text += f" Known Ransomware Campaign Use: {ransomware}."
    return {
        "id": cid,
        "text": text,
        "metadata": {
            "source": f"https://www.cisa.gov/known-exploited-vulnerabilities-catalog#{cve}",
            "source_name": "cisa_kev",
            "timestamp": f"{day}T00:00:00+00:00",
        },
    }


def _nvd_chunk(cid: str, cve: str, text: str | None = None, day: str = "2024-04-12") -> dict:
    return {
        "id": cid,
        "text": text or f"{cve} has CVSS 10.0 and affects PAN-OS 10.2.9.",
        "metadata": {
            "source": f"https://nvd.nist.gov/vuln/detail/{cve}",
            "source_name": "nvd_recent",
            "timestamp": f"{day}T00:00:00+00:00",
        },
    }


class GovernanceUnitTests(unittest.TestCase):
    def test_entities_and_unicode_hyphen_normalization(self):
        found = entities.extract("CVE-2024-3400 via t1059.001 to evil[.]com and 8.8.8.8 dropping smss.exe")
        self.assertEqual(found["cve"], {"CVE-2024-3400"})
        self.assertEqual(found["ttp"], {"T1059.001"})
        self.assertEqual(found["domain"], {"evil.com"})
        self.assertEqual(found["ipv4"], {"8.8.8.8"})
        self.assertNotIn("smss.exe", entities.flatten(found))

        # Non-breaking Unicode hyphen must still resolve as a CVE identifier.
        self.assertEqual(entities.extract("CVE\u20112024\u20119999")["cve"], {"CVE-2024-9999"})
        evidence_by_id = {"nvd": "CVE-2024-3400 has CVSS 10.0 and affects PAN-OS 10.2.9."}
        res = verify.verify("CVE\u20112024\u20119999 is related [Source: nvd].", evidence_by_id)
        self.assertEqual(res.unsupported[0].entity_failures, ["CVE-2024-9999"])
        self.assertFalse(verify.verify("CVE\u20112024\u20113400 has CVSS 10.0 [Source: nvd].", evidence_by_id).unsupported)

    def test_whole_token_matching_prevents_substring_spoofing(self):
        text = entities.normalize("Seen at sub.evil.com and 10.0.0.12")
        self.assertFalse(entities.mentioned_in("evil.com", text))
        self.assertFalse(entities.mentioned_in("10.0.0.1", text))
        self.assertTrue(entities.mentioned_in("sub.evil.com", text))

    def test_severity_policy_never_downgrades(self):
        self.assertEqual(policy_for(Severity.HIGH, 0.70).sim_threshold, 0.75)
        self.assertEqual(policy_for(Severity.CRITICAL, 0.70).sim_threshold, 0.80)
        with patch.dict(os.environ, {"RAGSEC_GATE_THRESHOLD_CRITICAL": "0.10", "RAGSEC_MIN_FAMILIES_HIGH": "0"}):
            self.assertEqual(policy_for(Severity.CRITICAL, 0.70).sim_threshold, 0.70)
            self.assertEqual(policy_for(Severity.HIGH, 0.70).min_families, 1)
        self.assertEqual(resolve(Severity.HIGH, Severity.LOW), Severity.HIGH)
        self.assertEqual(infer_from_query("Signs of lateral movement from host A")[0], Severity.HIGH)

    def test_kev_ransomware_raises_severity_only_for_queried_cve(self):
        evidence = diversity.describe([_kev_chunk("k1", "CVE-2023-4966", "Known")], now=NOW)
        self.assertEqual(infer_from_evidence("Is CVE-2023-4966 exploited?", evidence)[0], Severity.CRITICAL)
        self.assertEqual(infer_from_evidence("Is CVE-2024-0001 exploited?", evidence)[0], Severity.LOW)

    def test_unvetted_hosts_are_pooled_and_never_corroborate(self):
        self.assertEqual(diversity.family_of("https://blog-a.example/cve", "CISA KEV"), diversity.UNVETTED)
        self.assertEqual(diversity.family_of("https://blog-b.example/cve", "NVD"), diversity.UNVETTED)
        self.assertEqual(diversity.family_of("https://www.cisa.gov/kev"), "cisa")
        self.assertEqual(diversity.family_of("https://nvd.nist.gov/vuln/detail/CVE-2024-3400"), "nist")

        # Two unregistered blogs + one real source must still yield only 1 corroborating family.
        chunks = [
            _kev_chunk("k1", "CVE-2024-3400"),
            {"id": "a1", "text": "CVE-2024-3400 exploited", "metadata": {"source": "https://a.example/1"}},
            {"id": "a2", "text": "CVE-2024-3400 exploited", "metadata": {"source": "https://b.example/2"}},
        ]
        ev = diversity.describe(chunks, now=NOW)
        self.assertEqual(len(diversity.families(ev)), 1)

    def test_masking_hides_internal_targets_and_keeps_public_cves(self):
        original = "Host srv01.corp.internal (10.20.30.40) hit by CVE-2024-3400 from 8.8.8.8 via CORP\\alice."
        masker = masking.Masker()
        masked = masker.mask(original)
        counts = masker.counts()
        self.assertNotIn("10.20.30.40", masked)
        self.assertNotIn("srv01.corp.internal", masked)
        self.assertNotIn("CORP\\alice", masked)
        self.assertIn("CVE-2024-3400", masked)
        self.assertIn("8.8.8.8", masked)
        self.assertEqual(counts["IP"], 1)
        self.assertEqual(counts["HOST"], 1)
        self.assertEqual(counts["ACCOUNT"], 1)
        self.assertEqual(masker.unmask(masked), original)

    def test_escalation_message_is_deterministic(self):
        msg = escalation.message("HIGH", ["missing corroborating publisher family (1 < 2)"])
        self.assertIn("severity HIGH", msg)
        self.assertIn("missing corroborating publisher family", msg)


if __name__ == "__main__":
    unittest.main()

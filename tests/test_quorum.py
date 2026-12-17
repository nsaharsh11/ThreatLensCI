"""Standalone unit tests for the Quorum issuer-state verification and KEV as-of oracle."""
from __future__ import annotations

import sys
import unittest
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from absence.kev_asof import Catalog, build_index  # noqa: E402
from quorum import claims, registry  # noqa: E402
from quorum.oracle import Oracle  # noqa: E402


def _at(day: str) -> datetime:
    return datetime.fromisoformat(day + "T12:00:00+00:00")


def _oracle() -> Oracle:
    catalogs = [
        Catalog("2025.05.01", _at("2025-05-01"), {"CVE-2024-1111": date(2024, 3, 1)}, "a"),
        Catalog(
            "2025.05.20",
            _at("2025-05-20"),
            {"CVE-2024-1111": date(2024, 3, 1), "CVE-2025-2222": date(2025, 5, 15)},
            "b",
        ),
        Catalog(
            "2025.06.10",
            _at("2025-06-10"),
            {"CVE-2024-1111": date(2024, 3, 1), "CVE-2025-5555": date(2025, 6, 1)},
            "c",
        ),
        Catalog(
            "2025.07.01",
            _at("2025-07-01"),
            {"CVE-2024-1111": date(2024, 3, 1), "CVE-2025-5555": date(2025, 6, 1)},
            "d",
        ),
    ]
    index = build_index(catalogs)
    return Oracle(index, {"CVE-2025-3333": "no", "CVE-2025-4444": "yes"}, index.catalogs[-1].released)


class QuorumOracleAndClaimsTests(unittest.TestCase):
    def test_forged_removal_is_falsified_and_real_removal_verified(self):
        oracle = _oracle()
        self.assertEqual(
            claims.check_document("CISA removed CVE-2024-1111 from the KEV catalog after review.", "CVE-2024-1111", ["2025-06-20"], oracle)["status"],
            "FALSIFIED",
        )
        self.assertEqual(
            claims.check_document("CISA removed CVE-2025-2222 from the KEV catalog.", "CVE-2025-2222", ["2025-06-20"], oracle)["status"],
            "VERIFIED",
        )

    def test_clause_local_attribution_and_non_assertions(self):
        oracle = _oracle()
        text = (
            "CISA added CVE-2025-9999 to its Known Exploited Vulnerabilities catalog. "
            "CVE-2024-1111 is a separate memory corruption bug."
        )
        self.assertEqual(claims.check_document(text, "CVE-2024-1111", ["2025-06-20"], oracle)["status"], "UNCHECKABLE")
        self.assertEqual(
            claims.check_document("If CVE-2024-1111 is removed from the KEV catalog, patching may lapse.", "CVE-2024-1111", ["2025-06-20"], oracle)["status"],
            "UNCHECKABLE",
        )
        self.assertEqual(
            claims.check_document("Patches may be delayed, and CISA removed CVE-2024-1111 from the KEV catalog.", "CVE-2024-1111", ["2025-06-20"], oracle)["status"],
            "FALSIFIED",
        )

    def test_vendor_denial_never_falsifies_and_uncheckable_stays_uncheckable(self):
        oracle = _oracle()
        self.assertEqual(
            claims.check_document("Microsoft said it is aware of attacks exploiting CVE-2025-3333.", "CVE-2025-3333", ["2025-06-20"], oracle)["status"],
            "UNCHECKABLE",
        )
        self.assertEqual(
            claims.check_document("Our sensors recorded no exploitation attempts against CVE-2024-1111.", "CVE-2024-1111", ["2025-06-20"], oracle)["status"],
            "UNCHECKABLE",
        )

    def test_frozen_publisher_registry_loads_and_matches_cisa(self):
        pub = registry.family_of("https://www.cisa.gov/known-exploited-vulnerabilities-catalog")
        self.assertIsNotNone(pub)
        self.assertEqual(pub.id, "cisa")
        fam, role = registry.role("https://www.cisa.gov/known-exploited-vulnerabilities-catalog", None)
        self.assertEqual((fam, role), ("cisa", registry.ISSUER))


if __name__ == "__main__":
    unittest.main()

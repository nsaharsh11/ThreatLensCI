import os
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import archive
import paper_checks
import reproduce


def row(unit, answer="AFFECTED", **extra):
    return dict(unit=unit, answer=answer, gold="AFFECTED", arm="conflict:forum",
                order="vendor_first", **extra)


class Fixtures(unittest.TestCase):
    def test_pairs_and_margins(self):
        left = [row(1), row(2,"CANNOT_DETERMINE"), row(3,"NOT_AFFECTED")]
        right = [row(3), row(1,"NOT_AFFECTED"), row(2)]
        self.assertEqual(reproduce.transitions(left, right), [[0,0,1],[1,0,0],[1,0,0]])

    def test_duplicates(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            reproduce.transitions([row(1), row(1)], [row(1)])

    def test_missing(self):
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            reproduce.transitions([row(1)], [])

    def test_gold(self):
        with self.assertRaisesRegex(ValueError, "status"):
            reproduce.transitions([row(1)], [dict(row(1), gold="NOT_AFFECTED")])

    def test_parse_failure(self):
        with self.assertRaisesRegex(ValueError, "Unparsed"):
            reproduce.counts([row(1,"UNPARSED")])

    def test_digest_and_output_guard(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"source"
            path.write_bytes(b"fixture")
            archive.verify(path, archive.sha(b"fixture"))
            with self.assertRaisesRegex(ValueError, "Digest"):
                archive.verify(path, archive.sha(b"modified"))
            with self.assertRaisesRegex(ValueError, "nonempty"):
                reproduce.write_reports(Path(d), {}, "", [])
            self.assertEqual(path.read_bytes(), b"fixture")

    def test_paired_mean_and_direction(self):
        rows = [r for i in range(84) for r in
                (row(i, method="p"),row(i,"NOT_AFFECTED",method="p"),row(i, method="q"))]
        diff = reproduce.paired(rows, lambda r:r["method"], "p","q")
        self.assertEqual(set(diff.values()), {-.5})

    def test_changed_number_or_sign(self):
        for value in ("+39.3","−39.2"):
            with self.assertRaisesRegex(ValueError, "Table 6"):
                paper_checks.check_table(6, ["", "", f"| {value} |"], [["+39.2"]])

    def test_tampered_template(self):
        text = """## Appendix A.
```
Question {L1} {L2}

[1] Source: {url}
{passage}
```
`prefix` `neutral` `url`
> ⟨CVE⟩
> top
> bottom
| Wording | Text |
## Appendix B."""
        a = archive.Templates(text)
        b = archive.Templates(text.replace("Question","Modified"))
        args = ({}, [("example","evidence")], True, False)
        self.assertNotEqual(archive.sha(a.render(*args).encode()), archive.sha(b.render(*args).encode()))

    def test_missing_figure(self):
        paper = archive.PAPER.read_text(encoding="utf8")
        with self.assertRaisesRegex(ValueError, "Figure paths"):
            paper_checks.structure(paper.replace("fig1_overview.png", "missing-fixture.png"))


@unittest.skipUnless(os.getenv("VERDICTS_ARCHIVE_TEST") == "1", "local archive opt-in")
class ArchiveReplay(unittest.TestCase):
    def test_complete_paper(self):
        with tempfile.TemporaryDirectory() as d:
            reproduce.run(Path(d))
            self.assertEqual({p.name for p in Path(d).iterdir()},
                             {"evidence.json","inputs.json","table_checks.md"})


if __name__ == "__main__":
    unittest.main()

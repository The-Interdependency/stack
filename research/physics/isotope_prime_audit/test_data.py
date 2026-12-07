"""Public-reference witnesses and failure cases for the frozen data contract."""
import csv
import hashlib
import math
import tempfile
import unittest
from pathlib import Path

try:
    from . import data
except ImportError:
    import data

ROOT = Path(__file__).resolve().parent


class NuclearDataTests(unittest.TestCase):
    def test_frozen_cohort(self):
        csv_path = ROOT / "data.csv"
        self.assertEqual(hashlib.sha256(csv_path.read_bytes()).hexdigest(),
                         "702669d8766247c5dd20a31aa8c1874f1aba64c31cef1b61b19d38ed6bc697f4")
        with csv_path.open() as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 3339)
        keyed = {(int(row["Z"]), int(row["A"])): row for row in rows}
        self.assertEqual(len(keyed), len(rows))
        self.assertTrue(all(int(r["A"]) == int(r["Z"]) + int(r["N"]) for r in rows))
        self.assertEqual(keyed[6, 12]["binding_kev_per_nucleon"], "7680.1446")
        self.assertEqual(keyed[6, 14]["decay_mode"], "beta_minus")
        self.assertEqual(keyed[19, 40]["decay_mode"], "beta_minus")
        self.assertEqual(keyed[52, 123]["stable"], "1")
        self.assertEqual(keyed[52, 123]["decay_mode"], "")
        self.assertEqual(keyed[52, 123]["log10_half_life_s"], "")
        self.assertEqual(keyed[118, 294]["binding_kev_per_nucleon"], "")
        self.assertAlmostEqual(float(keyed[1, 3]["log10_half_life_s"]),
                               math.log10(12.32 * 31556926))
        self.assertNotIn((0, 1), keyed)

    def test_majority(self):
        cases = {
            "B+=100;EC=85.21 24;e+=14.79 24": "beta_plus_or_ec",
            "IS=100;A=100;2B+ ?": "alpha",
            "B-=100;B-A=100": "beta_minus",
            "B-=100[gs=12,m=88]": "beta_minus",
            "B-=100#;B-n=80 10": "",
            "A=50 2;B+=50 2": "",
            "A=?;B+~100": "",
            "A=70 2;SF=65 1": "",
        }
        for branches, expected in cases.items():
            with self.subTest(branches=branches):
                self.assertEqual(data.majority_family(branches), expected)

    def test_estimates_and_one_sided_bounds(self):
        def line(half, unit="s", uncertainty="", branches=""):
            return " " * 69 + f"{half:9s}{unit:2s} {uncertainty:7s}" + " " * 31 + branches

        for value in ["10#", "~10", ">10", "<10"]:
            self.assertEqual(data.endpoints(line(value))[2], "")
        self.assertEqual(data.endpoints(line("", "", "<26 ns", "n ?")), (0, "", ""))
        self.assertEqual(data.endpoints(line(">10#", branches="B+ ?;A=?")), (0, "", ""))
        self.assertEqual(data.endpoints(line("20#", branches="B- ?;IS=2")), ("", "", ""))
        self.assertEqual(data.endpoints(line(">10")), ("", "", ""))
        self.assertEqual(data.endpoints(line("<10")), (0, "", ""))
        self.assertEqual(data.endpoints(line("10#")), ("", "", ""))
        self.assertEqual(data.endpoints(line("stbl", "", ">2Py", "IS=1;EC=100")), (1, "", ""))

    def test_corrupt_cache_refused_before_other_sources(self):
        with tempfile.TemporaryDirectory() as cache:
            path = Path(cache)
            (path / "nubase_4.mas20.txt").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                data.sources(path)


if __name__ == "__main__":
    unittest.main()

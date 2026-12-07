"""Reference cases and outcome-masking tests for state_pairs."""
from pathlib import Path
import tempfile
import unittest
from state_pairs import analyze, audit, parse_state

def record(i, spin, excitation="", order=" "):
    row = list(" " * 209)
    for offset, field in [(0,"099"), (4,"043"), (7,str(i)), (42,excitation),
                          (67,order), (88,spin), (114,"1958")]:
        row[offset:offset+len(field)] = field
    return "".join(row)

class StatePairTests(unittest.TestCase):
    def test_half_life_and_branch_masking(self):
        rows = [record(0, "9/2+*"), record(1, "1/2-*", "142.6836")]
        def fill(row):
            return row[:69]+"?"*19+row[88:119]+"?"*90
        reference = analyze(rows)
        self.assertEqual(analyze(map(fill,rows)), reference)
        self.assertEqual(reference["composition"]["distinct"], 0)
        self.assertEqual(reference["direct_spin"]["Jpi"]["distinct"], 1)

    def test_null_and_aliased_spins(self):
        rows = [record(0, "0+"), record(1, "0+     T=1", "12.2"),
                record(2, "(0+)", "500#")]
        out = analyze(rows)
        self.assertEqual(out["total_pairs"], 2)
        self.assertEqual(out["definite"]["Jpi"], {"pairs":1, "distinct":0})
        self.assertEqual(out["evaluated_excitation_keV"], {"pairs":1, "distinct":1})
        self.assertEqual(len(out["equal_Jpi"]), 1)
        self.assertEqual(out["direct_spin"]["Jpi"]["pairs"], 0)
        self.assertIsNone(parse_state(record(1,"1/2-#",order="*")))
        for value in ["(1/2-)", "1/2-#", "1/2+,3/2+", "1/2", "high", ""]:
            with self.subTest(value=value):
                self.assertIsNone(parse_state(record(1,value)).spin)
    def test_wrong_digest(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "wrong.txt"
            path.write_text("other")
            with self.assertRaises(ValueError):
                audit(path)

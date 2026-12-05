# ratios: loc_comments=91:9 imports_exports=9:4 calls_definitions=44:6
"""Fixed scorer kernel: literal obligations, recoverable edits, and native Rust observations.

The Python owner's decision lives in The-Interdependency/skill-lib at
32aea61b19aca6c432ac0aa9ff3d5951b1b0eadf, action-calibration/scripts/identify_rules.py.
The fixture SHA-256 is the recorded 679-byte Rust decision from the translation experiment.
"""
from hashlib import sha256
import os
from pathlib import Path
import shutil
import struct
import subprocess
from tempfile import TemporaryDirectory
import unittest

from rust_gonol import construct, evaluate_decision, replay


FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "scorer_decision.rs"
SOURCE_HASH = "64da038e275a76be491c74dcfa26ebdb6af0a73fb5b1b3dadd3192e91e40f9d4"
HOST_BITS = 8 * struct.calcsize("P")
MAX_COUNT = (1 << HOST_BITS) - 1

DISCOVERY = ("FALSIFIED", "No candidate fits discovery.")
HOLDOUT = ("FALSIFIED", "Validation contradicted every discovery survivor.")
SOLE = ("UNRESOLVED", "The sole declared rule fits, but no rival was tested.")
TIED = ("UNRESOLVED", "Discovery did not distinguish a single candidate.")
MISSING = ("UNRESOLVED", "No held-out observations were supplied.")
IDENTIFIED = ("IDENTIFIED", "One discovery candidate matched all held-out observations.")

# Positional counts: declared hypotheses, discovery survivors, validation survivors,
# validation contexts. Earlier branches win when multiple conditions hold.
CASES = [
    ((2, 0, 0, 0), DISCOVERY),
    ((2, 1, 0, 1), HOLDOUT),
    ((1, 1, 0, 1), HOLDOUT),
    ((1, 1, 1, 0), SOLE),
    ((3, 2, 2, 0), TIED),
    ((2, 1, 1, 0), MISSING),
    ((2, 1, 1, 1), IDENTIFIED),
    ((MAX_COUNT, 1, 1, MAX_COUNT), IDENTIFIED),
]


def fixed_source():
    raw = FIXTURE.read_bytes()
    if len(raw) != 679 or sha256(raw).hexdigest() != SOURCE_HASH:
        raise AssertionError("The compiler witness requires the frozen scorer decision fixture")
    return raw


def edit(raw, old, new):
    if raw.count(old) != 1:
        raise AssertionError(f"Expected exactly one edit site for {old!r}")
    return raw.replace(old, new)


def variants():
    raw = fixed_source()
    yield "original", raw, CASES
    yield "renamed", raw.replace(b"candidates", b"discovery_count"), CASES
    # Each fault has one decisive input and an exact predicted *wrong* tuple.
    # rustc and the evaluator must both report the changed value.
    yield "wrong_binding", edit(raw, b"remaining == 0", b"candidates == 0"), [(CASES[1][0], IDENTIFIED)]
    yield "wrong_cutoff", edit(raw, b"candidates > 1", b"candidates > 2"), [(CASES[4][0], MISSING)]
    yield "wrong_status", edit(raw, b'"IDENTIFIED"', b'"FALSIFIED"'), [
        (CASES[6][0], ("FALSIFIED", IDENTIFIED[1]))
    ]
    yield "swapped_tuple", edit(
        raw, b'"IDENTIFIED", "One discovery candidate matched all held-out observations."',
        b'"One discovery candidate matched all held-out observations.", "IDENTIFIED"',
    ), [(CASES[6][0], (IDENTIFIED[1], IDENTIFIED[0]))]


class ScorerDecisionWitness(unittest.TestCase):
    def test_literal_obligations_and_seeded_defects(self):
        owner_obligations = dict(CASES)
        for name, raw, probes in variants():
            with self.subTest(variant=name):
                record = construct(raw, source_id="scorer_decision.rs", decision=True, usize_bits=HOST_BITS)
                self.assertEqual(replay(record, original=raw), raw)
                for counts, expected in probes:
                    actual = evaluate_decision(record, list(counts))
                    self.assertEqual(actual, expected, counts)
                    if name not in ("original", "renamed"):
                        self.assertNotEqual(actual, owner_obligations[counts])

    @unittest.skipUnless(os.environ.get("RUSTC") or shutil.which("rustc"), "rustc required for native witness")
    def test_rustc_executes_each_recovered_variant(self):
        compiler = os.environ.get("RUSTC", "rustc")
        with TemporaryDirectory() as directory:
            root = Path(directory)
            modules = []
            statements = ['println!("{}", usize::BITS);']
            expected_lines = [str(HOST_BITS)]
            for name, raw, probes in variants():
                record = construct(raw, source_id="scorer_decision.rs", decision=True, usize_bits=HOST_BITS)
                recovered = replay(record, original=raw)
                (root / f"{name}.rs").write_bytes(recovered)
                modules.append(f"mod {name};")
                for counts, expected in probes:
                    args = ", ".join(str(n) for n in counts)
                    statements.append(f"let (status, reason) = {name}::decide({args});")
                    statements.append('println!("{}\\t{}", status, reason);')
                    observed = evaluate_decision(record, list(counts))
                    self.assertEqual(observed, expected, (name, counts))
                    expected_lines.append("\t".join(observed))
            harness = "\n".join([*modules, "fn main() {", *statements, "}"])
            (root / "main.rs").write_text(harness, encoding="utf-8")
            subprocess.run([compiler, "--edition=2021", "main.rs", "-o", "witness"],
                           cwd=root, capture_output=True, check=True)
            result = subprocess.run([str(root / "witness")], capture_output=True, check=True,
                                    encoding="utf-8")
            self.assertEqual(result.stderr, "")
            self.assertEqual(result.stdout.splitlines(), expected_lines)
# ratios: loc_comments=91:9 imports_exports=9:4 calls_definitions=44:6

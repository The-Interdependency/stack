import tempfile
import unittest
from pathlib import Path

from research.edcm.python_contracts.external_case import external_fixture
from research.edcm.python_contracts.oracles import collect
from research.edcm.python_contracts.semantics import evaluate


class ExternalCaseTests(unittest.TestCase):
    def test_unchanged_owner_expectations_and_targeted_failure(self):
        fixture = external_fixture()
        cases = collect(fixture.source)
        self.assertEqual([c.line + fixture.line_offset for c in cases], [1067, 1069, 1071, 1073])
        self.assertEqual([c.args for c in cases], [(" ",), ("\t",), ("\n",), ("x",)])
        self.assertEqual([c.expected for c in cases], [True, True, False, False])
        for variant, source in fixture.variants.items():
            with self.subTest(variant=variant):
                self.assertEqual(collect(source), cases)
                failing = [
                    case.line + fixture.line_offset for case in cases
                    if evaluate(source, case.function, case.args) is not case.expected
                ]
                self.assertEqual(failing, [1071] if variant == "mutant" else [])

    def test_a_substitute_module_cannot_supply_its_own_contracts(self):
        with tempfile.TemporaryDirectory() as tmp:
            substitute = Path(tmp) / "difflib.py"
            substitute.write_bytes(b"raise RuntimeError('unexpected import')\n")
            with self.assertRaisesRegex(ValueError, "requires exact CPython"):
                external_fixture(substitute)

# ratios: loc_comments=34:1 imports_exports=5:1 calls_definitions=18:2
"""Check the frozen native observations against their exact probes and language rules."""
from hashlib import sha256
import json
from pathlib import Path
import unittest

import qualify_evaluation_order as probe


class EvaluationReceiptTests(unittest.TestCase):
    def test_complete_reference_still_agrees_with_current_sources_and_oracles(self):
        qualifier = Path(probe.__file__).resolve()
        receipt = json.loads((qualifier.parent / "evidence/evaluation-order.json").read_bytes())
        self.assertEqual(receipt["schema"], "native-evaluation-order/1")
        self.assertEqual(receipt["qualifier_sha256"], sha256(qualifier.read_bytes()).hexdigest())
        self.assertEqual(receipt["inputs"], [list(row) for row in probe.INPUTS])
        self.assertEqual(set(receipt["languages"]), set(probe.SOURCES))
        observations = 0
        for language, row in receipt["languages"].items():
            with self.subTest(language=language):
                source = probe.FIXTURES / probe.SOURCES[language]
                self.assertEqual(row["source_sha256"], sha256(source.read_bytes()).hexdigest())
                self.assertTrue(row["toolchain"])
                modes = {"c": ("O0", "O2"), "cpp": ("O0", "O2"),
                         "fortran": ("O0", "O2"), "rust": ("O0", "O2"),
                         "java": ("jvm",), "typescript": ("node",),
                         "python": ("interpreter",), "ruby": ("interpreter",)}
                self.assertEqual(set(row["observations"]), set(modes[language]))
                for samples in row["observations"].values():
                    for inputs, sample in zip(probe.INPUTS, samples, strict=True):
                        expected = probe.expected(language, inputs)
                        self.assertEqual(set(sample), set(probe.CASES))
                        for case, actual in sample.items():
                            traces, result = expected[case]
                            self.assertIn(actual, {f"{trace}:{result}" for trace in traces},
                                          (language, inputs, case))
                            observations += 1
        self.assertEqual(observations, 360)
# ratios: loc_comments=34:1 imports_exports=5:1 calls_definitions=18:2

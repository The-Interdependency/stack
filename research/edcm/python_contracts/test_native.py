"""Regressions for the experiment's interpretation of unchanged native witnesses."""

import textwrap
import unittest

from research.edcm.python_contracts import native


def fixture(test_module):
    return native._execute(b"", textwrap.dedent(test_module).encode(), catalog=False)


class NativeHarnessTests(unittest.TestCase):
    def test_preserves_independent_test_outcomes_and_subtest_assertion(self):
        report = fixture("""
            import unittest
            class Controls(unittest.TestCase):
                def test_correct(self):
                    self.assertEqual(3, 3)
                def test_field(self):
                    for field in ('name', 'description'):
                        with self.subTest(field=field):
                            self.assertEqual(field, 'name')
                def test_infrastructure(self):
                    raise OSError('fixture unavailable')
                @unittest.skip('outside this interpreter')
                def test_optional(self):
                    self.fail()
        """)
        self.assertEqual(report["status"], "EXECUTED")
        self.assertEqual(report["discovered"], 4)
        by_name = {case["id"].split(".")[-1]: case for case in report["cases"]}
        self.assertEqual({name: case["status"] for name, case in by_name.items()}, {
            "test_correct": "PASS", "test_field": "FAIL", "test_infrastructure": "ERROR", "test_optional": "SKIP",
        })
        failure, = by_name["test_field"]["details"]
        self.assertEqual(failure["type"], "AssertionError")
        self.assertIn("description", failure["subtest"])
        self.assertEqual(failure["statement"], "self.assertEqual(field, 'name')")

    def test_collection_error_and_empty_collection_remain_distinct(self):
        self.assertEqual(fixture("import unittest")["status"], "EMPTY")
        failed = fixture("raise RuntimeError('cannot collect witness')")
        self.assertEqual(failed["status"], "HARNESS_ERROR")
        self.assertIsNone(failed["discovered"])
        self.assertIn("cannot collect witness", failed["harness_errors"][0])

    def test_class_setup_error_does_not_report_passed_or_executed_case(self):
        report = fixture("""
            import unittest
            class Controls(unittest.TestCase):
                @classmethod
                def setUpClass(cls):
                    raise RuntimeError('class setup failed')
                def test_never_started(self):
                    self.fail()
        """)
        self.assertEqual(report["status"], "HARNESS_ERROR")
        self.assertEqual(report["discovered"], 1)
        self.assertEqual(report["cases"], [])
        self.assertEqual(report["harness_errors"][0]["detail"]["type"], "RuntimeError")

    def test_missing_or_wrongly_attributed_failure_cannot_kill_control(self):
        rows = [{"id": name, "status": "PASS", "details": []} for name in sorted(native.CASES)]
        report = {"status": "EXECUTED", "discovered": 7, "witness_sha256": native.WITNESS_SHA,
                  "source_sha256": native.SOURCE_DIGESTS["stale_receipt"], "cases": rows,
                  "description_probe": {"status": "PASS"}}
        target = next(row for row in rows if row["id"] == native.PREFIX + native.DISCLOSURE)
        target.update(status="FAIL", details=[{"line": 41, "type": "AssertionError"}])
        self.assertFalse(native.assess_native("stale_receipt", report)["matches_protocol"])
        target["details"][0]["line"] = 62
        self.assertTrue(native.assess_native("stale_receipt", report)["matches_protocol"])
        report["source_sha256"] = native.SOURCE_DIGESTS["original"]
        self.assertFalse(native.assess_native("stale_receipt", report)["matches_protocol"])

    def test_unpinned_owner_witness_is_refused_before_import(self):
        with self.assertRaisesRegex(ValueError, "witness bytes"):
            native.run_witnesses(b"raise RuntimeError()", b"raise RuntimeError()")

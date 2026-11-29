"""Cross-source checks; require the exact UCNS producer Git object store."""
import copy
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from ahbg.campaign.projection_explorer import (
    DEMO_PATH, SOURCE_LOCK, materialize_source, replay_expedition, run_expedition,
)
from ahbg.play.game import Plane, fingerprint


class ProjectionExpeditionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = Path(os.environ["AHBG_UCNS_PROJECTION_SOURCE"]).resolve()

    def test_outward_twice_reverse_private_report_and_default_plane(self):
        before = Plane("projection-expedition", 255)
        record = run_expedition(self.source)
        self.assertEqual([row["site"] for row in record["stages"]], list(DEMO_PATH))
        self.assertEqual([row["seed_slot"] for row in record["walk"]["sites"]],
                         ["RING_1", None, None, None, "RING_1"])
        self.assertEqual([edge["witness_relation_id"] for edge in record["walk"]["edges"]],
                         ["STRUCTURAL:CENTER-RING_1"] * 2 + ["STRUCTURAL:CENTER-RING_4"] * 2)
        self.assertEqual(record["walk"]["sites"][2]["point"], {
            "x": {"rational": "3/2", "sqrt3": "0"},
            "y": {"rational": "0", "sqrt3": "3/2"}})
        for row in record["stages"]:
            self.assertEqual(row["inboxes"]["explorer"], [])
            self.assertEqual(row["inboxes"]["rival"], [])
            self.assertEqual(row["inboxes"]["fauna"], [])
            self.assertEqual(bool(row["inboxes"]["builder"]), row["step"] >= 2)
        report, = record["stages"][-1]["inboxes"]["builder"]
        self.assertEqual(report["site"]["identity"], DEMO_PATH[2])
        self.assertEqual(report["band_occupancy"], "hmmm")
        self.assertEqual(set(record["stages"][-1]["discovered"]), set(DEMO_PATH))
        self.assertEqual(record["canonical"]["field_sha256"], fingerprint(before.field.snapshot()))
        self.assertEqual(record["canonical"]["construction"], before.ledger.as_dict())
        self.assertEqual(record["canonical"]["builder_position"], "RING_0")
        self.assertEqual(record["canonical"]["explorer_position"], "RING_1")
        self.assertEqual(len(record["canonical"]["tile_ids"]), 7)
        self.assertTrue(set(DEMO_PATH).isdisjoint(record["canonical"]["tile_ids"]))
        # A real default game still cannot submit the research-site identity.
        plan = next(row for row in before.observe("amber", "explorer")["legal"]
                    if row["action"] == "relocate")
        with self.assertRaises(ValueError):
            before.validate("amber", {"session_id": before.room, "turn": 0,
                          "intents": [dict(plan, to_tile_id=DEMO_PATH[1])]})
        self.assertEqual(replay_expedition(self.source, record), record)

    def test_invalid_nonadjacent_and_wrong_entry(self):
        for path in ([DEMO_PATH[0], "PETAL_0"], [DEMO_PATH[0], DEMO_PATH[2]],
                     [DEMO_PATH[0], DEMO_PATH[0]], ["seed-projection-site-v1:1:0", "seed-projection-site-v1:2:0"]):
            with self.subTest(path=path), self.assertRaises(ValueError):
                run_expedition(self.source, path, 1)
        with self.assertRaisesRegex(ValueError, "exterior"):
            run_expedition(self.source, DEMO_PATH, 0)

    def test_receipt_fresh_process_and_mismatch(self):
        command = [sys.executable, "-m", "ahbg.campaign.projection_explorer", "--ucns-source", str(self.source)]
        data = subprocess.check_output(command + ["record"])
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "receipt.json"
            path.write_bytes(data)
            self.assertEqual(subprocess.check_output(command + ["replay", str(path)]), data)
        changed = copy.deepcopy(json.loads(data))
        changed["walk"]["edges"][0]["witness_relation_id"] = "unwitnessed"
        with self.assertRaisesRegex(ValueError, "receipt differs"):
            replay_expedition(self.source, changed)

    def test_missing_source_pin_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            subprocess.run(["git", "init", "-q", temp], check=True)
            with self.assertRaisesRegex(ValueError, "pinned UCNS Git objects"):
                run_expedition(Path(temp))

    def test_source_lock_mismatch_fails_before_materialization(self):
        lock = json.loads(SOURCE_LOCK.read_text())
        for field in ("package_tree", "projection_blob"):
            with self.subTest(field=field), tempfile.TemporaryDirectory() as temp:
                changed = dict(lock, **{field: "0" * 40})
                destination = Path(temp)
                with self.assertRaisesRegex(ValueError, "source identity differs"):
                    materialize_source(self.source, destination, changed)
                self.assertEqual(list(destination.iterdir()), [])
        for field in ("standing", "schema", "repository", "module"):
            with self.subTest(field=field), tempfile.TemporaryDirectory() as temp:
                with self.assertRaisesRegex(ValueError, "unsupported.*source lock"):
                    materialize_source(self.source, Path(temp), dict(lock, **{field: "other"}))
                self.assertEqual(list(Path(temp).iterdir()), [])

    def test_uncommitted_source_bytes_are_not_consumed(self):
        # A private local clone can hold arbitrary working-tree changes. The
        # consumer must materialize and bind only the locked Git objects.
        expected = run_expedition(self.source)
        with tempfile.TemporaryDirectory() as temp:
            clone = Path(temp) / "source"
            subprocess.run(["git", "clone", "--quiet", "--local", str(self.source), str(clone)], check=True)
            changed = clone / "src/ucns/mobius_seed_projection.py"
            changed.write_text("raise RuntimeError('uncommitted source must not execute')\n")
            self.assertEqual(run_expedition(clone), expected)


if __name__ == "__main__":
    unittest.main()

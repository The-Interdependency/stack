# ratios: loc_comments=49:3 imports_exports=6:1 calls_definitions=23:7
"""Challenge the manifest lock independently of the metric producers."""
import hashlib
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from check_manifest_receipt import FROZEN, measured_lock, verify_lock


class ManifestReceiptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = b'{"reviewed":1}\n'
        cls.lock, cls.wire = cls.attestation(cls.manifest)

    @classmethod
    def attestation(cls, manifest, *, different_result=False):
        # Use ordinary JSON primitives and the frozen field address as an
        # independent fixture author; do not call the code under comparison.
        record = json.loads(FROZEN.read_bytes())
        del record["receipt_sha256"]
        manifest_sha = hashlib.sha256(manifest).hexdigest()
        assert record["inputs"][1]["identity"] == "stack-manifest-source"
        record["inputs"][1]["sha256"] = manifest_sha
        def wire(value):
            return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()

        if different_result:
            observation = record["observations"][0]
            observation["value"]["value"] = not observation["value"]["value"]
            del observation["observation_sha256"]
            observation["observation_sha256"] = hashlib.sha256(wire(observation)).hexdigest()
        receipt_sha = hashlib.sha256(wire(record)).hexdigest()
        record["receipt_sha256"] = receipt_sha
        return ({"stack_manifest_sha256": manifest_sha, "attested_receipt_sha256": receipt_sha},
                wire(record) + b"\n")

    def test_reviewed_manifest_and_its_complete_canonical_attestation(self):
        verify_lock(self.manifest, self.wire, self.lock)
        self.assertEqual(measured_lock(self.manifest, self.wire), self.lock)

    def test_unreviewed_third_manifest_fails_even_when_honestly_resealed(self):
        third = b'{"reviewed":2}\n'
        _, third_attestation = self.attestation(third)
        with self.assertRaisesRegex(ValueError, "unreviewed"):
            verify_lock(third, third_attestation, self.lock)

    def test_stale_wrong_observation_and_noncanonical_output(self):
        with self.assertRaises(ValueError):
            verify_lock(self.manifest, FROZEN.read_bytes(), self.lock)
        altered_lock, altered = self.attestation(self.manifest, different_result=True)
        with self.assertRaises(ValueError):
            verify_lock(self.manifest, altered, altered_lock)
        with self.assertRaises(ValueError):
            verify_lock(self.manifest, self.wire + b"\n", self.lock)

    def test_wrong_receipt_lock_fails_even_when_manifest_matches(self):
        with self.assertRaisesRegex(ValueError, "unreviewed"):
            verify_lock(self.manifest, self.wire, dict(self.lock, attested_receipt_sha256="0"*64))
# ratios: loc_comments=49:3 imports_exports=6:1 calls_definitions=23:7

# ratios: loc_comments=29:1 imports_exports=6:1 calls_definitions=13:2
"""The public order qualification and the ZIP must reject a changed producer."""
from hashlib import sha256
import json
from pathlib import Path
import unittest

from verify_order_producers import verify_producers


class ProducerMigrationTests(unittest.TestCase):
    def test_live_identity_and_each_migration_boundary(self):
        forge = Path(__file__).resolve().parents[1]
        root = forge.parents[1]
        evidence = forge / "evidence"
        historical = (evidence / "evaluation-order-producers.json").read_bytes()
        migration = (evidence / "ordered-tree-migration.json").read_bytes()
        from uchc_construction import ordered_tree
        owner_bytes = Path(ordered_tree.__file__).read_bytes()
        def read(path):
            return (root / path).read_bytes()
        verify_producers(historical, migration, read, owner_bytes)
        move = json.loads(migration)
        for label, old, new, load, owner in (
            ("manifest", historical + b" ", migration, read, owner_bytes),
            ("adapter", historical, migration,
             lambda path: b"wrong adapter" if path == move["adapter"]["path"] else read(path), owner_bytes),
            ("owner", historical, migration, read, owner_bytes + b"\n"),
            ("prior digest", historical, migration.replace(move["adapter"]["previous_sha256"].encode(),
                                                            sha256(b"bad").hexdigest().encode()),
             read, owner_bytes),
        ):
            with self.subTest(label=label), self.assertRaises(ValueError):
                verify_producers(old, new, load, owner)
# ratios: loc_comments=29:1 imports_exports=6:1 calls_definitions=13:2

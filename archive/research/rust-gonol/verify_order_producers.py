# ratios: loc_comments=24:2 imports_exports=2:1 calls_definitions=11:1
"""Check the frozen order-probe sources and the UCHC construction migration."""
from hashlib import sha256
import json


def verify_producers(historical, migration, read_stack, owner_bytes):
    """Check the current Stack and UCHC bytes against their declared revisions."""
    move = json.loads(migration)
    if sha256(historical).hexdigest() != move["historical_manifest_sha256"]:
        raise ValueError("historical order-producer manifest changed")
    owner = move["owner"]
    if (owner["repository"] != "The-Interdependency/uchc"
            or owner["path"] != "shared/uchc_construction/ordered_tree.py"
            or sha256(owner_bytes).hexdigest() != owner["sha256"]):
        raise ValueError("UCHC ordered-tree producer differs from the migrated implementation")
    adapter = move["adapter"]
    migrated = False
    for producer in json.loads(historical)["producers"]:
        for path, expected in producer["sha256"].items():
            if path == adapter["path"]:
                if migrated or expected != adapter["previous_sha256"]:
                    raise ValueError("ordered-tree migration does not match the original producer")
                expected = adapter["current_sha256"]
                migrated = True
            if sha256(read_stack(path)).hexdigest() != expected:
                raise ValueError(f"{path} differs from the qualified order-probe source")
    if not migrated:
        raise ValueError("ordered-tree migration is missing its original producer")
# ratios: loc_comments=24:2 imports_exports=2:1 calls_definitions=11:1

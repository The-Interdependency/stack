# ratios: loc_comments=47:2 imports_exports=5:4 calls_definitions=24:4
"""Verify a live attestation against the frozen observations and the reviewed Stack lock."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

AREA = Path(__file__).resolve().parent
ROOT = AREA.parents[1]
FROZEN = AREA / "receipts/native-mobius-v0-stack-99820c0e.json"
LOCK = ROOT / "docs/work-graphs/digital-metrics-manifest.json"
FROZEN_FILE_SHA256 = "b9ac92ec314a6efcd50791dc0d74ca00c56cb92f04ae931b74ce6d21e8df6919"


def canonical_bytes(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


def measured_lock(manifest, attested):
    """Only the Stack manifest input and the resulting receipt digest can change."""
    raw = FROZEN.read_bytes()
    if sha256(raw).hexdigest() != FROZEN_FILE_SHA256:
        raise ValueError("the historical digital-metrics reference changed")
    receipt = json.loads(raw)
    manifest_hash = sha256(manifest).hexdigest()
    source, = (item for item in receipt["inputs"] if item["identity"] == "stack-manifest-source")
    source["sha256"] = manifest_hash
    del receipt["receipt_sha256"]
    digest = sha256(canonical_bytes(receipt)).hexdigest()
    receipt["receipt_sha256"] = digest
    if attested != canonical_bytes(receipt) + b"\n":
        raise ValueError("fresh replay differs from the historical measurement or manifest binding")
    return {"stack_manifest_sha256": manifest_hash, "attested_receipt_sha256": digest}


def verify_lock(manifest, attested, selected):
    if measured_lock(manifest, attested) != selected:
        raise ValueError("unreviewed Stack manifest or attestation digest")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("attested", type=Path, help="fresh output of the native receipt verifier")
    parser.add_argument("--print-lock", action="store_true", help="print a proposed lock for review")
    args = parser.parse_args()
    manifest = (ROOT / "stack-manifest.json").read_bytes()
    attested = args.attested.read_bytes()
    if args.print_lock:
        print(json.dumps(measured_lock(manifest, attested), indent=2))
    else:
        verify_lock(manifest, attested, json.loads(LOCK.read_bytes()))
        print("Reviewed Stack manifest and attested metric receipt match the frozen observations.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as exc:
        sys.exit(str(exc))
# ratios: loc_comments=47:2 imports_exports=5:4 calls_definitions=24:4

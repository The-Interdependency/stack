"""Opt-in, noncanonical AHBG Explorer projection experiment; no live game mutation."""

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path


SOURCE_LOCK = Path(__file__).with_name("projection-source.json")
DEMO_PATH = tuple(f"seed-projection-site-v1:0:{r}" for r in (1, 2, 3, 2, 1))
RECEIPT_SCHEMA = "interdependency.ahbg.projection-expedition/1"


def _git(source, *args):
    try:
        return subprocess.check_output(
            ["git", "--no-replace-objects", "-C", str(source), *args],
            stderr=subprocess.PIPE,
        )
    except (OSError, subprocess.CalledProcessError) as error:
        raise ValueError("pinned UCNS Git objects are unavailable; fetch the source lock revision") from error


def validate_source_lock(lock):
    expected = {
        "schema": "interdependency.ahbg.projection-source/1",
        "repository": "The-Interdependency/ucns",
        "module": "ucns.mobius_seed_projection",
        "standing": "nonselecting-center-projection-candidate",
    }
    hashes = ("commit", "package_tree", "projection_blob")
    if (not isinstance(lock, dict) or set(lock) != set(expected) | set(hashes)
            or any(lock[field] != value for field, value in expected.items())
            or any(not isinstance(lock[field], str) or not re.fullmatch(r"[0-9a-f]{40}", lock[field])
                   for field in hashes)):
        raise ValueError("unsupported UCNS projection source lock")


def materialize_source(source, destination, lock):
    """Read only pinned Git objects, never caller checkout files or installed UCNS."""
    validate_source_lock(lock)
    commit = lock["commit"]
    for path, expected in (("src/ucns", lock["package_tree"]),
                           ("src/ucns/mobius_seed_projection.py", lock["projection_blob"])):
        if _git(source, "rev-parse", f"{commit}:{path}").decode().strip() != expected:
            raise ValueError("UCNS projection source identity differs from lock")
    rows = _git(source, "ls-tree", "-r", "-z", commit, "src/ucns").split(b"\0")
    for row in filter(None, rows):
        header, filename = row.decode().split("\t", 1)
        mode, kind, sha = header.split()
        path = Path(filename)
        if (kind != "blob" or mode not in ("100644", "100755")
                or path.parts[:2] != ("src", "ucns") or ".." in path.parts):
            raise ValueError("unsupported UCNS source tree entry")
        data = _git(source, "cat-file", "blob", sha)
        digest = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
        if digest != sha:
            raise ValueError("UCNS source blob identity differs")
        target = destination / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)


def _native_worker(package_root, request):
    """Run only in the isolated interpreter with the materialized producer."""
    sys.path.insert(0, str(package_root))
    from ucns.mobius_seed import BandSlot
    from ucns.mobius_seed_projection import (
        replay_seed_projection_path, site_for_slot, site_from_identity,
    )

    def site(value):
        point = value.point
        return {"identity": value.identity,
                "seed_slot": value.seed_slot.value if value.seed_slot is not None else None,
                "point": {axis: {"rational": str(part.rational), "sqrt3": str(part.sqrt3)}
                          for axis, part in (("x", point.x), ("y", point.y))}}

    identities = request["path"]
    entry = site_for_slot(BandSlot(request["entry_slot"]))
    edges = replay_seed_projection_path(identities)
    if identities[0] != entry.identity:
        raise ValueError("projection path does not start at the Explorer's native Seed slot")
    return {
        "sites": [site(site_from_identity(identity)) for identity in identities],
        "edges": [{"source": edge.source.identity, "destination": edge.destination.identity,
                   "standing": edge.standing, "witness_relation_id": edge.witness_relation_id}
                  for edge in edges],
    }


def native_walk(source, request, lock):
    """Replay via the native producer in a fresh process beside the old Stack pin."""
    with tempfile.TemporaryDirectory(prefix="ahbg-projection-source-") as temp:
        root = Path(temp)
        materialize_source(source, root, lock)
        result = subprocess.run(
            [sys.executable, "-I", "-S", str(Path(__file__).resolve()),
             "_native", str(root / "src")],
            input=json.dumps(request), text=True, capture_output=True,
        )
        if result.returncode:
            details = result.stderr.strip().splitlines()
            raise ValueError("UCNS rejected the projection path: " + (details[-1] if details else "worker failed"))
        return json.loads(result.stdout)


def run_expedition(source, identities=DEMO_PATH, report_step=2):
    """Trace projected sites and one explicitly selected private research report.

    The canonical Plane is disposable. The report uses its real per-unit inbox
    projection, not a second game engine; exterior sites never enter its field.
    """
    from ahbg.play.game import Plane, fingerprint

    if isinstance(identities, (str, bytes)):
        raise ValueError("provide a sequence of canonical site identities")
    path = list(identities)
    if not path or any(not isinstance(identity, str) for identity in path):
        raise ValueError("provide a nonempty sequence of canonical site identities")
    if type(report_step) is not int or not 0 <= report_step < len(path):
        raise ValueError("report step must identify a visited path site")

    lock = json.loads(SOURCE_LOCK.read_text())
    plane = Plane("projection-expedition", 255)
    # Scope: canonical positions, terrain, occupancy, ledger, journal and
    # ordinary discovery are unchanged throughout. Only the private synthetic
    # report enters the disposable plane's Builder diary.
    before_field = plane.field.snapshot()
    before_ledger = plane.ledger.as_dict()
    before_history = list(plane.history)
    before_chain = [row.payload() for row in plane.chain.records]
    before_discovery = {unit: sorted(tiles) for unit, tiles in plane.discovered.items()}
    entry = plane.field.occupants["explorer"].tile_id
    request = {"entry_slot": entry, "path": path}
    walk = native_walk(source, request, lock)
    reported_site = walk["sites"][report_step]
    if reported_site["seed_slot"] is not None:
        raise ValueError("select an exterior projection site for this research report")

    seen = set()
    stages = []
    report = None
    for index, site in enumerate(walk["sites"]):
        seen.add(site["identity"])
        if index == report_step:
            report = {"kind": "projection_scout_report", "from": "explorer", "to": "builder",
                      "projection_step": index, "site": site, "source_commit": lock["commit"],
                      "standing": lock["standing"], "band_occupancy": "hmmm",
                      "construction": "not-a-Seed-construction-slot",
                      "text": "Explorer visited an exact center-projection candidate, not an admitted band."}
            plane.diaries["builder"].append(report)
        observations = {role: plane.observe(seat, role)["inbox"] for seat, role in (
            ("amber", "builder"), ("amber", "explorer"), ("indigo", "rival"), ("wild", "fauna"))}
        expected = [report] if report is not None else []
        if observations != {"builder": expected, "explorer": [], "rival": [], "fauna": []}:
            raise ValueError("projection report crossed its intended unit inbox boundary")
        stages.append({"step": index, "site": site["identity"], "discovered": sorted(seen),
                       "inboxes": observations})

    if (plane.field.snapshot() != before_field or plane.ledger.as_dict() != before_ledger
            or plane.history != before_history or [row.payload() for row in plane.chain.records] != before_chain
            or {unit: sorted(tiles) for unit, tiles in plane.discovered.items()} != before_discovery):
        raise ValueError("projection experiment changed canonical game state")
    view = plane.observe("amber")
    canonical_tiles = [tile["tile_id"] for tile in before_field["tiles"]]
    return {
        "schema": RECEIPT_SCHEMA, "source": lock,
        "input": {"path": path, "report_step": report_step}, "walk": walk, "stages": stages,
        "canonical": {"geometry_source": view["presentation"]["geometry_source"],
                      "field_sha256": fingerprint(before_field), "construction": before_ledger,
                      "builder_position": plane.field.occupants["builder"].tile_id,
                      "explorer_position": entry, "tile_ids": canonical_tiles,
                      "ordinary_discovery": before_discovery},
        "nonclaims": ["projection overlay only; no exterior band admission or canonical movement",
                      "no exterior occupancy, ownership, construction or contact assertion",
                      "private role-view fixture; no live session or network access"],
    }


def replay_expedition(source, receipt):
    if receipt.get("schema") != RECEIPT_SCHEMA:
        raise ValueError("unknown projection expedition receipt")
    regenerated = run_expedition(source, receipt["input"]["path"], receipt["input"]["report_step"])
    if regenerated != receipt:
        raise ValueError("projection expedition receipt differs from replay")
    return regenerated


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ucns-source", required=True, type=Path,
                        help="local Git object store containing projection-source.json's commit")
    commands = parser.add_subparsers(dest="command", required=True)
    record = commands.add_parser("record")
    record.add_argument("path", nargs="*", default=DEMO_PATH)
    record.add_argument("--report-step", type=int, default=2)
    repeat = commands.add_parser("replay")
    repeat.add_argument("receipt", type=Path)
    args = parser.parse_args()
    receipt = (run_expedition(args.ucns_source, args.path, args.report_step) if args.command == "record"
               else replay_expedition(args.ucns_source, json.loads(args.receipt.read_text())))
    print(json.dumps(receipt, sort_keys=True, indent=2))


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "_native":
        print(json.dumps(_native_worker(Path(sys.argv[2]), json.load(sys.stdin))))
    else:
        main()

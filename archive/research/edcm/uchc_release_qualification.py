# ratios: loc_comments=300:55 imports_exports=13:10 calls_definitions=118:10
"""Reproduce the frozen EDCM projection on a3 and qualify a5 separately.

Run with an untouched source checkout at the revision pinned by UCHC_RELEASE_QUALIFICATION_PROTOCOL.json:
  PYTHONPATH=<untouched-stack>:<a3-install> OPENBLAS_NUM_THREADS=1 \
      python uchc_release_qualification.py capture baseline --artifact-root <artifact-directory> --output baseline.json
  PYTHONPATH=<untouched-stack>:<a5-install> OPENBLAS_NUM_THREADS=1 \
      python uchc_release_qualification.py capture candidate --artifact-root <artifact-directory> --output candidate.json
  python uchc_release_qualification.py compare baseline.json candidate.json --output decision.json

Both environments require unchanged UCNS and EDCM VCS installations, verified
wheel files in artifact-root/wheels and exact Git tags in artifact-root/sources/uchc.
"""
# === MODULE_BUILD ===
# id: stack_edcm_uchc_release_qualification
#   module_name: uchc_release_qualification
#   module_kind: instrument
#   summary: independently qualifies released UCHC a5 against the frozen EDCM a3 geometric instrument
#   owner: The-Interdependency/stack
#   public_surface: capture, compare, main
#   internal_surface: release byte and tag checks, producer RECORD verification, frozen payload replay
#   auth_boundary: none
#   storage_boundary: exclusive new capture and decision files outside Git repositories
#   network_boundary: none; offline wheel and Git-tag inputs
#   user_data_boundary: frozen public transcript fixtures only
#   admin_only: false
#   tests: research/edcm/tests/test_uchc_release_qualification.py
#   rollout: Stack-local compatibility qualification only
#   rollback: retire candidate without changing historical producer pins
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: edcm_uchc_release_identity
#   given: separately installed UCHC release, wheel and exact source tag
#   then: all admitted installed source and RECORD identities reconcile, and the historical a3 gate still rejects a5
#   class: provenance
# id: edcm_uchc_release_equivalence
#   given: valid separately source-bound a3 and a5 captures from the frozen instrument and runtime
#   then: compatibility survives only if the complete semantic payload and Unicode probes are byte-identical
#   class: correctness
# id: edcm_uchc_release_capture_integrity
#   given: capture data for the versioned protocol and harness
#   then: digest or expected producer identity mismatches refuse comparison; identity-only exclusion cannot hide payload drift
#   class: regression
# id: edcm_uchc_release_evidence_immutable
#   given: a qualification output path
#   then: existing files and Git repositories are refused; original source and prior seals remain untouched
#   class: provenance
# === END CONTRACTS ===
from __future__ import annotations
import argparse
import base64
import hashlib
import gzip
from importlib import import_module, metadata
import json
import os
from pathlib import Path
import platform
import subprocess
import zipfile

HERE = Path(__file__).resolve().parent
PROTOCOL_PATH = HERE / "UCHC_RELEASE_QUALIFICATION_PROTOCOL.json"
PROTOCOL = json.loads(PROTOCOL_PATH.read_bytes())
# Existing immutable instrument and seal at the protocol's exact Stack commit.
HISTORICAL_INSTRUMENT_SHA256 = "0435305b99b44eba2d37d5eaf24dfa4b67f5bea3b47276992af2523958121458"
HISTORICAL_RECEIPT_SHA256 = "7777f5f30bff69778053dccffddd27ae3b6a45def57f2f929c7b8bb6a7e5602d"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def strict_producer(project, modules, expected, wheel=False):
    """Check source identity, RECORD entries, and actual imported module paths."""
    dist = metadata.distribution(project)
    direct = json.loads(dist.read_text("direct_url.json") or "{}")
    require(not direct.get("dir_info", {}).get("editable"), "editable producer")
    if wheel:
        require(dist.version == expected["version"], "wrong UCHC release")
        require(direct.get("archive_info", {}).get("hashes", {}).get("sha256") == expected["sha256"],
                "wrong UCHC archive digest")
    else:
        require(direct.get("url") == f"https://github.com/The-Interdependency/{project}.git" and
                direct.get("vcs_info", {}).get("commit_id") == expected, f"wrong {project} VCS identity")
    require(bool(dist.files), f"missing {project} RECORD")
    paths = set()
    for entry in dist.files:
        if entry.hash is None:
            require(Path(str(entry)).suffix not in {".py", ".json", ".toml"},
                    f"unhashed source: {entry}")
            continue
        path = dist.locate_file(entry).resolve()
        require(entry.hash.mode == "sha256" and path.is_file(), f"invalid RECORD entry: {entry}")
        actual = base64.urlsafe_b64encode(hashlib.sha256(path.read_bytes()).digest()).decode().rstrip("=")
        require(actual == entry.hash.value, f"source mismatch: {entry}")
        paths.add(path)
    for m in modules:
        require(Path(m.__file__).resolve() in paths, f"shadowed import {m.__name__}")
    return {"version": dist.version, "record_entries": len(paths), "source_identity": expected}


def wheel_to_source(expected, artifact_root):
    """Verify official wheel digest and package members against exact tag bytes."""
    wheel = artifact_root / "wheels" / f"uchc-{expected['version']}-py3-none-any.whl"
    require(sha(wheel.read_bytes()) == expected["sha256"], "wrong downloaded wheel hash")
    repo = artifact_root / "sources" / "uchc"
    tag = f"uchc-v{expected['version']}"
    require(git(repo, "rev-parse", tag).decode().strip() == expected["commit"],
            "wrong source tag")
    prefixes = {
        "english_gonol": "human/english/english_gonol",
        "python_gonol": "programming/python/python_gonol",
        "cpp_gonol": "programming/cpp/cpp_gonol",
        "uchc_halving": "shared/uchc_halving",
        "uchc_polyglot": "shared/polyglot/uchc_polyglot",
    }
    members = {}
    with zipfile.ZipFile(wheel) as archive:
        for info in archive.infolist():
            parts = info.filename.split("/")
            if len(parts) < 2 or parts[0] not in prefixes or info.is_dir():
                continue
            path = "/".join((prefixes[parts[0]], *parts[1:]))
            payload = archive.read(info)
            source = git(repo, "show", f"{expected['commit']}:{path}")
            require(source == payload, f"wheel member differs from tag: {path}")
            members[info.filename] = sha(payload)
    require("uchc_halving/__init__.py" in members and
            "english_gonol/edcm_metric_origins.py" in members, "metric geometry package missing")
    return members


def capture(role, artifact_root):
    from research.edcm import epicycle_projection as inst

    context = PROTOCOL["source_context"]
    expected = context[f"{role}_uchc"]
    stack = Path(inst.__file__).resolve().parents[2]
    require(git(stack, "rev-parse", "HEAD").decode().strip() == context["stack"], "wrong Stack revision")
    require(not git(stack, "status", "--porcelain", "--untracked-files=no"), "tracked Stack tree mutated")
    require(sha(Path(inst.__file__).read_bytes()) == HISTORICAL_INSTRUMENT_SHA256,
            "historical instrument digest differs")
    require(platform.python_version() == PROTOCOL["runtime"]["python"], "wrong Python version")
    require(metadata.version("numpy") == PROTOCOL["runtime"]["numpy"], "wrong NumPy version")
    require(metadata.version("mpmath") == PROTOCOL["runtime"]["mpmath"], "wrong mpmath version")
    require(os.environ.get("OPENBLAS_NUM_THREADS") == str(PROTOCOL["runtime"]["openblas_num_threads"]),
            "wrong numeric thread setting")
    producer_checks = {
        "edcm": strict_producer("edcm", (inst.measurement, import_module("edcm.metric_origin_spec"),
                                     import_module("edcm.semantic_metric_space")), context["edcm"]),
        "ucns": strict_producer("ucns", (inst.attachment_codec, inst.attachment_stack), context["ucns"]),
        "uchc": strict_producer("uchc", (inst.geometry, inst.edcm_metric_origins), expected, wheel=True),
    }
    dist = metadata.distribution("uchc")
    members = wheel_to_source(expected, artifact_root)
    for name, h in members.items():
        require(sha(dist.locate_file(name).read_bytes()) == h, f"installed wheel member differs: {name}")
    authority = inst.geometry.authority()
    require(authority["commit"] == context["ucns"], "native geometry authority changed")
    for name, h in authority["source_sha256s"].items():
        path = Path(inst.attachment_stack.__file__).parent / (name + ".py")
        require(sha(path.read_bytes()) == h, f"UCNS source changed: {name}")
    # No monkeypatch or alteration of the historical producer gate. Candidate
    # execution follows its separate admission above; historical admission
    # *must* still fail closed for the a5 wheel.
    if role == "baseline":
        historical = inst.experiment()
        historical_gate = "PASS"
        payload = {k:v for k,v in historical.items() if k not in {"identity", "receipt_sha256"}}
        historical_digest = historical["receipt_sha256"]
        with gzip.open(inst.WORKSPACE / "evidence" / "epicycle-projection-v1.json.gz", "rt") as source:
            sealed = json.load(source)
        require(sealed["receipt_sha256"] == HISTORICAL_RECEIPT_SHA256 == sha(canonical({
            k:v for k,v in sealed.items() if k != "receipt_sha256"})), "stored seal digest differs")
        seal_replay = {
            "receipt_sha256": sealed["receipt_sha256"],
            "payload_byte_identical": canonical(payload) == canonical({
                k:v for k,v in sealed.items() if k not in {"identity","receipt_sha256"}}),
            "full_receipt_byte_identical": canonical(historical) == canonical(sealed),
            "identity_fields_changed": sorted(k for k in sealed["identity"]
                if canonical(sealed["identity"][k]) != canonical(historical["identity"][k])),
        }
    else:
        try:
            inst.verify_producers()
        except ValueError as exc:
            require(str(exc) == "exact UCHC wheel required", "unexpected historical gate failure: " + str(exc))
            historical_gate = "REJECTED_AS_REQUIRED"
        else:
            raise ValueError("historical gate unexpectedly admitted a5")
        # Compute exactly the historical semantic payload with the same public
        # pure instrument functions, but separately qualify producer identity.
        p = inst.load("EPICYCLE_PROTOCOL.json")
        specs = inst.origin_specs()
        records = inst.origin_records(specs)
        roots = inst.verify_origins({a: records[a][0] for a in inst.AXES}, specs)
        fields = {a: inst.build_views(root) for a, root in roots.items()}
        payload = {
            "schema": "edcm.epicycle-projection-receipt/1",
            "standing": "Stack-local candidate research",
            "axis_order": list(inst.AXES),
            "view_order": list(inst.VIEWS),
            "comparison": p["comparison"],
            "origin_specs": specs,
            "origins": {
                a: {"graph": records[a][0], "fields": {
                    v:inst.field_record(f) for v,f in fields[a].items()}}
                for a in inst.AXES
            },
            "origin_analysis": inst.origin_analysis(fields, p["comparison"]),
            "controls": inst.controls(specs, records, fields),
            "contrasts": inst.contrasts(p, fields),
            "hmmm": p["hmmm"]
        }
        historical_digest = None
        seal_replay = None
    specs = inst.origin_specs()
    objects = inst.origin_records(specs)
    origins = {a: inst.build_views(root) for a,root in inst.verify_origins(
        {a:obj[0] for a,obj in objects.items()}, specs).items()}
    probes = []
    for rounds in PROTOCOL["additional_probes"]:
        record, _ = inst.observation(rounds, origins, {})
        probes.append(record)
    result = {
        "schema": "edcm.uchc-release-qualification-capture/1",
        "role": role,
        "protocol_sha256": sha(PROTOCOL_PATH.read_bytes()),
        "harness_sha256": sha(Path(__file__).read_bytes()),
        "instrument_sha256": sha(Path(inst.__file__).read_bytes()),
        "numeric_runtime": {"python": platform.python_version(), "numpy": metadata.version("numpy"),
                            "mpmath": metadata.version("mpmath"), "platform": platform.system(),
                            "machine": platform.machine(), "openblas_num_threads": os.environ["OPENBLAS_NUM_THREADS"]},
        "producer_checks": producer_checks,
        "wheel_package_member_sha256s": members,
        "geometry_authority": authority,
        "historical_producer_gate": historical_gate,
        "historical_receipt_sha256": historical_digest,
        "historical_seal_comparison": seal_replay,
        "frozen_payload": payload,
        "probes": probes
    }
    result["capture_sha256"] = sha(canonical(result))
    return result


def compare(baseline, candidate):
    context = PROTOCOL["source_context"]
    for result, role in [(baseline,"baseline"),(candidate,"candidate")]:
        require(result["schema"] == "edcm.uchc-release-qualification-capture/1", "capture schema mismatch")
        require(result["role"] == role, "capture role mismatch")
        require(result["protocol_sha256"] == sha(PROTOCOL_PATH.read_bytes()), "protocol drift")
        require(result["harness_sha256"] == sha(Path(__file__).read_bytes()), "harness drift")
        require(result["capture_sha256"] == sha(canonical({k:v for k,v in result.items() if k != "capture_sha256"})),
                "capture digest differs")
        expected = context[f"{role}_uchc"]
        require(result["producer_checks"]["uchc"]["source_identity"] == expected
                and result["producer_checks"]["uchc"]["version"] == expected["version"],
                "capture UCHC identity differs")
        for project in ("edcm","ucns"):
            require(result["producer_checks"][project]["source_identity"] == context[project],
                    "capture dependency identity differs: " + project)
    baseline_members = baseline["wheel_package_member_sha256s"]
    candidate_members = candidate["wheel_package_member_sha256s"]
    common = set(baseline_members) & set(candidate_members)
    changed = sorted(k for k in common if baseline_members[k] != candidate_members[k])
    checks = {
        "same_instrument": (
            baseline["instrument_sha256"] == candidate["instrument_sha256"]
            == HISTORICAL_INSTRUMENT_SHA256
        ),
        "same_runtime": (
            baseline["numeric_runtime"] == candidate["numeric_runtime"]
            and all(
                (str(baseline["numeric_runtime"].get(key)) ==
                 str(PROTOCOL["runtime"][key])) for key in PROTOCOL["runtime"]
            )
        ),
        "same_native_authority": (
            baseline["geometry_authority"] == candidate["geometry_authority"]
            and baseline["geometry_authority"]["commit"] == context["ucns"]
        ),
        "historical_seal_replayed": (
            baseline["historical_receipt_sha256"] == HISTORICAL_RECEIPT_SHA256
            and baseline["historical_seal_comparison"]["receipt_sha256"]
                == HISTORICAL_RECEIPT_SHA256
            and baseline["historical_seal_comparison"]["payload_byte_identical"] is True
            and baseline["historical_seal_comparison"]["full_receipt_byte_identical"] is True
            and baseline["historical_seal_comparison"]["identity_fields_changed"] == []
            and candidate["historical_receipt_sha256"] is None
            and candidate["historical_seal_comparison"] is None
        ),
        "same_edcm_and_ucns": all(baseline["producer_checks"][p] == candidate["producer_checks"][p]
                                 for p in ("edcm","ucns")),
        "historical_gate_preserved": baseline["historical_producer_gate"] == "PASS" and
                                     candidate["historical_producer_gate"] == "REJECTED_AS_REQUIRED",
        "full_payload_byte_identical": canonical(baseline["frozen_payload"]) == canonical(candidate["frozen_payload"]),
        "all_additional_probes_byte_identical": canonical(baseline["probes"]) == canonical(candidate["probes"])
    }
    result = {
        "schema": "edcm.uchc-release-qualification-decision/1",
        "status": "SURVIVED" if all(checks.values()) else "FALSIFIED",
        "checks": checks,
        "protocol_sha256": sha(PROTOCOL_PATH.read_bytes()),
        "harness_sha256": sha(Path(__file__).read_bytes()),
        "capture_sha256s": {r["role"]:r["capture_sha256"] for r in (baseline,candidate)},
        "historical_receipt_sha256": baseline["historical_receipt_sha256"],
        "historical_seal_comparison": baseline["historical_seal_comparison"],
        "frozen_payload_sha256s": {r["role"]:sha(canonical(r["frozen_payload"])) for r in (baseline,candidate)},
        "probe_sha256s": {r["role"]:sha(canonical(r["probes"])) for r in (baseline,candidate)},
        "package_member_comparison": {
            "baseline": len(baseline_members), "candidate":len(candidate_members),
            "common":len(common), "common_byte_identical": len(common)-len(changed),
            "changed_common_names":changed,
            "added_names": sorted(set(candidate_members)-common),
            "removed_names":sorted(set(baseline_members)-common)
        },
        "nonclaims":PROTOCOL["decision"]["nonclaims"],
        "hmmm": PROTOCOL["hmmm"]
    }
    result["decision_sha256"] = sha(canonical(result))
    return result


def write_fresh_output(path, data):
    """Refuse existing paths and any Git repository, including source checkouts."""
    path = Path(path)
    parent = path.parent.resolve(strict=True)
    probe = subprocess.run(
        ["git", "-C", str(parent), "rev-parse", "--git-dir"],
        capture_output=True, check=False,
    )
    require(probe.returncode != 0, "output must remain outside Git repositories")
    require(not path.exists() and not path.is_symlink(), "output already exists")
    # Exclusive creation also guards against a file appearing after the check.
    with path.open("xb") as target:
        target.write(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="command", required=True)
    capture_mode = modes.add_parser("capture")
    capture_mode.add_argument("role", choices=["baseline", "candidate"])
    capture_mode.add_argument("--output", type=Path, required=True)
    capture_mode.add_argument("--artifact-root", type=Path, required=True)
    comparison_mode = modes.add_parser("compare")
    comparison_mode.add_argument("baseline", type=Path)
    comparison_mode.add_argument("candidate", type=Path)
    comparison_mode.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "capture":
        result = capture(args.role, args.artifact_root)
    else:
        result = compare(
            json.loads(args.baseline.read_bytes()),
            json.loads(args.candidate.read_bytes()),
        )
    write_fresh_output(args.output, canonical(result) + b"\n")
    print(json.dumps({
        k: v for k, v in result.items()
        if k not in {"frozen_payload", "probes", "wheel_package_member_sha256s"}
    }, indent=2))
    return int(args.command == "compare" and result["status"] != "SURVIVED")


if __name__ == "__main__":
    raise SystemExit(main())

# ratios: loc_comments=300:55 imports_exports=13:10 calls_definitions=118:10

# SPDX-License-Identifier: FSL-1.1-ALv2
# === MODULE_BUILD ===
# id: uchc_termux_current_corpus
#   module_name: qualify
#   module_kind: installed-package-consumer
#   summary: exact current Termux inventory, byte recovery, and fixed native witnesses
#   owner: The-Interdependency/stack integration/uchc
#   public_surface: load_contract, source_inventory, recover_file, qualify, compare, CLI
#   storage_boundary: pinned Git objects, installed packages, temporary native fixtures, receipt output
#   network_boundary: none
#   user_data_boundary: public repository source only
#   tests: tests/test_qualify.py and separate installed wheel/source-archive CI
#   rollout: merge Stack gate before UCHC package-workflow adoption
#   rollback: revert integration directory, README link, and dedicated workflow together
#   unresolved: whole-app behavior and native C++ behavior are outside this qualification
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: termux_complete_installed_recovery
#   given: the exact contract, source Git objects, and hash-bound installed package
#   then: every declared Java/C/C++ file recovers exactly, or the entire run fails
# id: termux_native_witness_continuity
#   given: full native mode and unchanged source-owned fixed witness helpers
#   then: original and planted-defect observations match their independently fixed expectations
# id: termux_archive_equivalence
#   given: distinct locked wheel and source-archive runs
#   then: complete deterministic qualification payloads match, or comparison fails
# === END CONTRACTS ===
"""Qualify the installed UCHC package against one exact Termux Git tree.

Run with Python -I. No checkout path is added to sys.path. Corpus input comes
only from Git objects. See README.md for complete setup and qualification usage.
"""
from __future__ import annotations

import argparse
import base64
from collections import Counter
from hashlib import sha256
import importlib
import importlib.metadata
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tomllib


HERE = Path(__file__).resolve().parent
STACK = HERE.parents[2]
HEX40 = re.compile(r"[0-9a-f]{40}\Z")
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
MODULES = {"java": "java_gonol", "c": "c_gonol", "cpp": "cpp_gonol"}


class QualificationError(ValueError):
    """An incomplete or different result cannot be emitted as accepted evidence."""


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")


def digest(value):
    return sha256(value).hexdigest()


def require(condition, message):
    if not condition:
        raise QualificationError(message)


def load_contract(path=HERE / "contract.json"):
    value = json.loads(Path(path).read_text(encoding="utf-8"))
    require(value["schema"] == "uchc.termux-corpus-contract/1", "unsupported corpus contract")
    graph = value["work_graph"]
    require(graph["schema"] == "the-interdependency.stack-manifest" and graph["version"] == "1.0.0",
            "unsupported work graph")
    require(graph["work_graph_sha256"] == digest(wire({
        key: graph[key] for key in ("repositories", "boundaries")})), "work graph digest differs")
    require(graph["boundaries"]["hmmm"] and value["hmmm"], "hmmm must remain visible")
    graph_commits = {row["repository"]: row["commit"] for row in graph["repositories"]}
    source = value["source"]
    require(graph_commits.get(source["repository"]) == source["commit"], "corpus work graph identity differs")
    require(HEX40.fullmatch(source["commit"]) and HEX40.fullmatch(source["tree"]),
            "exact source commit and tree required")
    rows = source["files"]
    require(rows and len(rows) == source["file_count"], "empty or incomplete contract inventory")
    require(digest(wire(rows)) == source["files_sha256"], "contract inventory digest differs")
    require(len({row["path"] for row in rows}) == len(rows), "duplicate contract source path")
    require(dict(Counter(row["language"] for row in rows)) == source["language_counts"],
            "contract language inventory differs")
    require(sum(row["bytes"] for row in rows) == source["source_bytes"], "contract byte total differs")
    for row in rows:
        path = PurePosixPath(row["path"])
        require(not path.is_absolute() and ".." not in path.parts and str(path) == row["path"],
                "invalid source path")
        require(row["mode"] in ("100644", "100755") and HEX40.fullmatch(row["git_blob"])
                and HEX64.fullmatch(row["source_sha256"]), "invalid source object identity")
        require(row["language"] in MODULES and path.suffix in source["extensions"][row["language"]],
                "source language or suffix differs")
    for spec in value["packages"].values():
        require(graph_commits.get(spec["repository"]) == spec["commit"], "package work graph identity differs")
        require(digest(wire(spec["runtime_files"])) == spec["runtime_files_sha256"],
                "package source manifest digest differs")
    return value


def git(checkout, *args):
    return subprocess.check_output(["git", "--no-replace-objects", "-C", str(checkout), *args])


def source_inventory(checkout, contract):
    """Require the full declared tree inventory before constructing any file."""
    expected = contract["source"]
    commit = expected["commit"]
    require(git(checkout, "rev-parse", commit + "^{commit}").decode().strip() == commit,
            "source commit differs")
    require(git(checkout, "rev-parse", commit + "^{tree}").decode().strip() == expected["tree"],
            "source tree differs")
    suffixes = {ext: name for name, exts in expected["extensions"].items() for ext in exts}
    found = []
    for entry in git(checkout, "ls-tree", "-r", "-z", commit).split(b"\0"):
        if not entry:
            continue
        header, raw_path = entry.split(b"\t", 1)
        path = raw_path.decode("utf-8", errors="strict")
        language = suffixes.get(PurePosixPath(path).suffix)
        if language is None:
            continue
        mode, kind, blob = header.decode("ascii").split()
        require(kind == "blob" and mode in ("100644", "100755"),
                f"nonregular source entry: {path}")
        found.append({"path": path, "language": language, "mode": mode, "git_blob": blob})
    projection = [{key: row[key] for key in ("path", "language", "mode", "git_blob")}
                  for row in expected["files"]]
    require(found == projection, "Git source inventory differs: missing, extra, reordered, or changed file")
    return expected["files"]


def source_bytes(checkout, row):
    data = git(checkout, "cat-file", "blob", row["git_blob"])
    require(len(data) == row["bytes"] and digest(data) == row["source_sha256"],
            f"source bytes differ: {row['path']}")
    require(len(data.decode("utf-8", errors="strict")) == row["physical_scalars"],
            f"source scalar count differs: {row['path']}")
    return data


def verify_distribution(name, spec):
    """Bind all runtime files to the producer manifest, RECORD, prefix and imports."""
    distribution = importlib.metadata.distribution(name)
    require(distribution.version == spec["version"], f"installed {name} version differs")
    entries = {str(entry): entry for entry in distribution.files or ()}
    runtime = {key for key in entries if key.endswith((".py", ".json")) and ".dist-info/" not in key}
    require(runtime == set(spec["runtime_files"]), f"installed {name} runtime inventory differs")
    prefix = Path(sys.prefix).resolve()
    for filename, expected in spec["runtime_files"].items():
        entry = entries[filename]
        require(entry.hash is not None and entry.hash.mode == "sha256",
                f"missing RECORD hash: {filename}")
        path = Path(distribution.locate_file(entry)).resolve()
        require(path.is_relative_to(prefix), f"package is outside isolated install: {filename}")
        actual = sha256(path.read_bytes()).digest()
        require(actual.hex() == expected and
                base64.urlsafe_b64encode(actual).rstrip(b"=").decode() == entry.hash.value,
                f"installed file digest differs: {filename}")
    for module_name in spec["public_modules"]:
        module = importlib.import_module(module_name)
        filename = module_name.replace(".", "/")
        filename += "/__init__.py" if filename + "/__init__.py" in entries else ".py"
        require(Path(module.__file__).resolve() == Path(distribution.locate_file(entries[filename])).resolve(),
                f"import is shadowed: {module_name}")
    # Dependencies imported by the public facade must also resolve to checked files.
    roots = {filename.split("/", 1)[0] for filename in spec["runtime_files"]}
    for module_name, module in tuple(sys.modules.items()):
        if module_name.split(".", 1)[0] not in roots or getattr(module, "__file__", None) is None:
            continue
        filename = module_name.replace(".", "/")
        filename += "/__init__.py" if filename + "/__init__.py" in entries else ".py"
        require(filename in spec["runtime_files"] and
                Path(module.__file__).resolve() == Path(distribution.locate_file(entries[filename])).resolve(),
                f"dependency import is shadowed: {module_name}")
    return distribution


def candidate_package(contract, manifest_path, checkout, commit):
    """Check the package-owned source manifest against exact candidate Git objects.

    The producer's pyproject package-dir declaration owns the mapping. The
    consumer independently rejects a partial or changed manifest before trusting
    an installed candidate. This never changes corpus, UCNS or witness locks.
    """
    require(isinstance(commit, str) and HEX40.fullmatch(commit), "candidate requires a full source commit")
    require(git(checkout, "rev-parse", commit + "^{commit}").decode().strip() == commit,
            "candidate source commit differs")
    tree = git(checkout, "rev-parse", commit + "^{tree}").decode().strip()
    project = tomllib.loads(git(checkout, "show", commit + ":pyproject.toml").decode("utf-8"))
    require(project["project"]["name"] == "uchc", "candidate project is not UCHC")
    locations = project["tool"]["setuptools"]["package-dir"]
    require(type(locations) is dict and locations, "candidate package-dir declaration is required")
    for package, location in locations.items():
        require(isinstance(package, str) and re.fullmatch(r"[a-zA-Z_]\w*(?:\.[a-zA-Z_]\w*)*", package),
                "unsupported candidate package name")
        require(isinstance(location, str) and not PurePosixPath(location).is_absolute() and
                ".." not in PurePosixPath(location).parts and str(PurePosixPath(location)) == location,
                "unsupported candidate package location")
    entries = []
    for entry in git(checkout, "ls-tree", "-r", "-z", commit).split(b"\0"):
        if not entry:
            continue
        header, raw_path = entry.split(b"\t", 1)
        path = raw_path.decode("utf-8")
        if path.endswith((".py", ".json")) and "__pycache__" not in PurePosixPath(path).parts:
            entries.append((header.decode("ascii").split(), path))
    expected = {}
    for package, location in locations.items():
        prefix = location + "/"
        for (mode, kind, blob), path in entries:
            if not path.startswith(prefix):
                continue
            require(kind == "blob" and mode in ("100644", "100755"), "nonregular candidate runtime source")
            installed_name = package.replace(".", "/") + "/" + path.removeprefix(prefix)
            require(installed_name not in expected, "overlapping candidate runtime source mapping")
            expected[installed_name] = digest(git(checkout, "cat-file", "blob", blob))
    require(expected and all(name + "/__init__.py" in expected for name in MODULES.values()),
            "candidate is missing a required public language package")
    raw = Path(manifest_path).read_bytes()
    manifest = json.loads(raw)
    require(type(manifest) is dict and set(manifest) == {"version", "files"} and
            manifest["version"] == project["project"]["version"] and manifest["files"] == expected,
            "candidate manifest differs from complete source Git inventory")
    spec = {**contract["packages"]["uchc"], "commit": commit, "version": manifest["version"],
            "runtime_files": expected, "runtime_files_sha256": digest(wire(expected))}
    return spec, {"mode": "source-candidate", "repository": "The-Interdependency/uchc",
                  "commit": commit, "tree": tree, "source_manifest_sha256": digest(raw)}


def installed_apis(contract, artifact, candidate=None):
    """Return only the verified installed public language APIs and archive origin."""
    artifact = Path(artifact)
    artifact_digest = digest(artifact.read_bytes())
    if candidate is None:
        spec = contract["packages"]["uchc"]
        choices = [item for item in spec["artifacts"]
                   if item["sha256"] == artifact_digest and item["filename"] == artifact.name]
        require(len(choices) == 1, "UCHC archive is not the locked wheel or source archive")
        archive = dict(choices[0])
    else:
        spec, _ = candidate
        kind = "wheel" if artifact.name.endswith(".whl") else "sdist" if artifact.name.endswith(".tar.gz") else None
        require(kind is not None and artifact.name.startswith("uchc-" + spec["version"] + ("-" if kind == "wheel" else ".")),
                "candidate archive name/version or format differs")
        archive = {"kind": kind, "filename": artifact.name, "sha256": artifact_digest}
    # Verify the dependency before any UCHC public import can use it.
    verify_distribution("ucns", contract["packages"]["ucns"])
    distribution = verify_distribution("uchc", spec)
    origin = json.loads(distribution.read_text("direct_url.json") or "{}")
    require(origin.get("archive_info", {}).get("hashes", {}).get("sha256") == artifact_digest,
            "installed UCHC archive origin differs")
    apis = {language: importlib.import_module(module) for language, module in MODULES.items()}
    return apis, archive


def recover_file(data, row, api, contract):
    """Recover without supplying original bytes to replay; compare independently."""
    try:
        record = api.construct(data, source_id=row["path"])
        recovered = api.replay(record)
    except Exception as exc:
        raise QualificationError(f"constructor/replay refused {row['path']}: {type(exc).__name__}: {exc}") from exc
    require(type(recovered) is bytes and recovered == data, f"recovered source differs: {row['path']}")
    require(record["profile"] == contract["profiles"][row["language"]] and
            record["ucns_commit"] == contract["packages"]["ucns"]["commit"] and
            record["source_id"] == row["path"] and record["input_bytes"] == len(data) and
            record["source_sha256"] == digest(data), f"constructor identity differs: {row['path']}")
    require(HEX64.fullmatch(record["receipt"]), f"missing construct receipt: {row['path']}")
    if row["language"] == "java":
        require(record["translation"]["status"] == "ok", f"Java translation refused: {row['path']}")
    result = {**row, "profile": record["profile"], "receipt": record["receipt"],
              "recovered_bytes": len(recovered), "recovered_sha256": digest(recovered)}
    return result, recovered


def witness_helper(spec, name):
    path = STACK / spec["helper"]
    require(digest(path.read_bytes()) == spec["helper_sha256"], f"native helper drift: {name}")
    module_spec = importlib.util.spec_from_file_location("termux_fixed_" + name, path)
    module = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(module)
    return module


def native_witnesses(contract, sources, apis, mode):
    """Reuse each owning helper's fixed expectations against current recovered bytes."""
    if mode == "none":
        return {"status": "not_requested", "hmmm": "Native behavior was not checked in this physical-only run."}
    result = {"status": "passed" if mode == "all" else "java_only"}
    for language in ("java", "c") if mode == "all" else ("java",):
        spec = contract["native_witnesses"][language]
        source = sources[spec["source"]]
        require(digest(source) == spec["source_sha256"], f"native source drift: {language}")
        helper = witness_helper(spec, language)
        if language == "java":
            require(helper.SOURCE == spec["source"] and helper.DIGEST == spec["source_sha256"]
                    and source.count(helper.BOUNDARY) == 1, "Java witness identity differs")
            variants = (("original", source, {}), ("inclusive_limit",
                        source.replace(helper.BOUNDARY, b"ucs <= 0x0A0"), {"U+00A0": "0 0"}))
            observations = {}
            for label, data, expected in variants:
                row = {"path": spec["source"], "language": language}
                recovered_row, recovered = recover_file(data, row, apis[language], contract)
                differences = helper.observe(recovered)
                require(differences == expected, f"unexpected Java {label} observations: {differences}")
                observations[label] = {"receipt": recovered_row["receipt"],
                                       "source_sha256": digest(data), "width_disagreements": differences}
            result[language] = {**spec, "width_code_points": len(helper.WIDTHS), "width_overloads": 2,
                                "count_ranges": 3, "count_range_outputs": [2, 1, 1], "results": observations}
        else:
            require(helper.BOOTSTRAP == spec["source"] and helper.BOOTSTRAP_SHA256 == spec["source_sha256"]
                    and source.count(helper.COPY) == 1, "C/JNI witness identity differs")
            java = shutil.which("java")
            require(java is not None, "host JDK 21 required")
            include = Path(os.environ.get("UCHC_JNI_INCLUDE", Path(java).resolve().parents[1] / "include"))
            require((include / "jni.h").is_file() and (include / "linux/jni_md.h").is_file(),
                    "Linux JNI headers required: JDK/include/jni.h and include/linux/jni_md.h, or UCHC_JNI_INCLUDE")
            shifted = source.replace(helper.COPY, helper.COPY[:-1] + b" + 1)")
            row = {"path": spec["source"], "language": language}
            mutant_row, mutant = recover_file(shifted, row, apis[language], contract)
            expected = [helper.BLOB[:n].hex() for n in range(len(helper.BLOB) + 1)]
            shifted_expected = [(helper.BLOB[1:] + b"!")[:n].hex() for n in range(len(helper.BLOB) + 1)]
            observed = helper.observe(source, include, java)
            mutated = helper.observe(mutant, include, java)
            require(observed == expected and mutated == shifted_expected, "unexpected C/JNI prefix observations")
            require(sum(a != b for a, b in zip(observed, mutated, strict=True)) == 6,
                    "C/JNI planted copy defect was not detected in six nonempty cases")
            result[language] = {**spec, "entry": "com.termux.app.TermuxInstaller.getZip",
                               "fixture_blob_hex": helper.BLOB.hex(), "expected_prefixes_hex": expected,
                               "observed_prefixes_hex": observed, "shifted_copy_prefixes_hex": mutated,
                               "mutation_source_sha256": digest(shifted), "mutation_receipt": mutant_row["receipt"]}
    if mode == "java":
        result["hmmm"] = "C/JNI behavior was not checked in this Java-only diagnostic run."
    return result


def qualify(checkout, contract, apis, mode="none", candidate=None):
    require(mode in ("none", "java", "all"), "unknown qualification mode")
    rows = source_inventory(checkout, contract)
    outputs, witness_sources = [], {}
    witnesses = {spec["source"] for spec in contract["native_witnesses"].values()}
    for row in rows:
        original = source_bytes(checkout, row)
        output, recovered = recover_file(original, row, apis[row["language"]], contract)
        outputs.append(output)
        if row["path"] in witnesses:
            witness_sources[row["path"]] = recovered
    require(len(outputs) == contract["source"]["file_count"], "not every source was recovered")
    languages = {}
    for language in MODULES:
        selected = [row for row in outputs if row["language"] == language]
        languages[language] = {"profile": contract["profiles"][language], "files": len(selected),
                               "source_bytes": sum(row["bytes"] for row in selected),
                               "physical_scalars": sum(row["physical_scalars"] for row in selected),
                               "recovered_bytes": sum(row["recovered_bytes"] for row in selected)}
    native = native_witnesses(contract, witness_sources, apis, mode)
    packages = {name: {key: spec[key] for key in ("commit", "version", "runtime_files_sha256")}
                for name, spec in contract["packages"].items()}
    verification = {"mode": "frozen-a11"}
    graph = contract["work_graph"]
    if candidate is not None:
        spec, verification = candidate
        packages["uchc"] = {key: spec[key] for key in ("commit", "version", "runtime_files_sha256")}
        graph = json.loads(json.dumps(graph))
        for participant in graph["repositories"]:
            if participant["repository"] == "The-Interdependency/uchc":
                participant["commit"] = spec["commit"]
                participant["relation"] = "Explicit source candidate; installed archives verified against complete Git-bound producer manifest"
        graph["work_graph_sha256"] = digest(wire({key: graph[key] for key in ("repositories", "boundaries")}))
        verification = {**verification, "work_graph": graph}
    return {"scope": "physical-and-fixed-native" if mode == "all" else "physical-source",
            "status": "passed", "repository": contract["source"]["repository"],
            "commit": contract["source"]["commit"], "tree": contract["source"]["tree"],
            "work_graph_sha256": graph["work_graph_sha256"],
            "contract_sha256": digest(wire(contract)),
            "packages": packages, "package_verification": verification,
            "files": outputs, "file_count": len(outputs), "languages": languages,
            "source_bytes": sum(row["bytes"] for row in outputs),
            "recovered_bytes": sum(row["recovered_bytes"] for row in outputs),
            "ordered_file_receipts_sha256": digest(wire(outputs)),
            "native_witnesses": native, "hmmm": contract["hmmm"]}


def observations(payload):
    """Retain every source/native observation while separating package provenance."""
    return {key: value for key, value in payload.items()
            if key not in ("package_verification", "packages", "work_graph_sha256")}


def compare(current, previous, contract=None):
    """Require complete payload equality and the two distinct locked archive kinds."""
    contract = load_contract() if contract is None else contract
    for receipt in (current, previous):
        require(receipt["schema"] == "uchc.termux-corpus-receipt/1", "unsupported receipt")
        mode = receipt["qualification"]["package_verification"]["mode"]
        require(mode in ("frozen-a11", "source-candidate"), "unknown package verification mode")
        if mode == "frozen-a11":
            require(receipt["archive"] in contract["packages"]["uchc"]["artifacts"], "receipt archive is not locked")
        else:
            require(HEX64.fullmatch(receipt["archive"]["sha256"]), "invalid candidate archive digest")
        require(receipt["qualification_sha256"] == digest(wire(receipt["qualification"])),
                "receipt payload digest differs")
        require(receipt["observations_sha256"] == digest(wire(observations(receipt["qualification"]))),
                "receipt observations digest differs")
    require({current["archive"]["kind"], previous["archive"]["kind"]} == {"wheel", "sdist"},
            "comparison requires one wheel and one source-archive run")
    require(current["archive"]["sha256"] != previous["archive"]["sha256"], "archive origins must differ")
    require(current["qualification"] == previous["qualification"], "wheel/source-archive qualification differs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    parser.add_argument("--artifact", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--compare", type=Path, help="require the other archive's complete qualification payload")
    parser.add_argument("--candidate-manifest", type=Path, help="explicit candidate: package-owned complete source manifest")
    parser.add_argument("--candidate-source", type=Path, help="explicit candidate: UCHC Git object checkout")
    parser.add_argument("--candidate-commit", help="explicit candidate: exact full UCHC source revision")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--native-witnesses", action="store_true", help="require both JVM width and C/JNI witnesses")
    modes.add_argument("--java-witness-only", action="store_true", help="diagnostic mode; C/JNI remains unqualified")
    args = parser.parse_args()
    try:
        require(bool(sys.flags.isolated), "run the installed consumer with Python -I")
        require(sys.version_info[:2] == (3, 12), "this qualification is pinned to CPython 3.12")
        contract = load_contract()
        candidate_args = (args.candidate_manifest, args.candidate_source, args.candidate_commit)
        require(all(item is None for item in candidate_args) or all(item is not None for item in candidate_args),
                "candidate mode requires manifest, source checkout and full commit together")
        candidate = None if args.candidate_manifest is None else candidate_package(contract, *candidate_args)
        apis, archive = installed_apis(contract, args.artifact, candidate)
        mode = "all" if args.native_witnesses else "java" if args.java_witness_only else "none"
        payload = qualify(args.checkout, contract, apis, mode, candidate)
        receipt = {"schema": "uchc.termux-corpus-receipt/1", "archive": archive,
                   "qualification": payload, "qualification_sha256": digest(wire(payload)),
                   "observations_sha256": digest(wire(observations(payload)))}
        if args.compare is not None:
            compare(receipt, json.loads(args.compare.read_text(encoding="utf-8")), contract)
        # No partial output is written on constructor, compiler, or comparison failure.
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps({"archive": archive["kind"], "scope": payload["scope"],
                          "package_verification": payload["package_verification"]["mode"],
                          "files": payload["file_count"], "source_bytes": payload["source_bytes"],
                          "qualification_sha256": receipt["qualification_sha256"]}, sort_keys=True))
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError) as exc:
        print(f"Termux qualification refused: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

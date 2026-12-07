# ratios: loc_comments=330:25 imports_exports=14:14 calls_definitions=167:17
"""Qualify the admitted scorer as standalone processes in both directions.

Run with CPython, Cargo and the declared UCHC/UCNS inputs:
    python research/rust-gonol/qualify_program.py /path/to/pinned/identify_rules.py
The original source is an external oracle, not copied into the Rust target.
Malformed JSON parser details and out-of-profile domains are checked separately.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from qualify_decision import OWNER_REVISION, PYTHON_HASH, pinned_bytes
from qualify_filters import case, matrix_studies, study
from rust_gonol import construct, replay
from rust_gonol.program_translation import python_to_rust, rust_to_python


ROOT = Path(__file__).resolve().parent
CARGO_FILES = ROOT / "rust_gonol" / "program-cargo"
STATUS = {"IDENTIFIED": 0, "FALSIFIED": 1, "UNRESOLVED": 3}
FIELDS = ("status", "reason", "discovery_trace", "discovery_survivors",
          "validation_survivors", "validation_failures", "discovery_observations",
          "discovery_contexts", "discovery_signatures", "validation_contexts", "repeat_invariant")


def wire(value):
    return json.dumps(value, ensure_ascii=True, separators=(",", ":")).encode("ascii")


def digest(value):
    return sha256(wire(value)).hexdigest()


def row(case_id, remaining, eliminated):
    return {"case": case_id, "remaining": remaining, "eliminated": eliminated}


def failure(case_id, name, predicted, observed):
    return {"case": case_id, "hypothesis": name, "predicted": predicted, "observed": observed}


def expected(status, reason, trace, discovery, validation, failures,
             raw_count, context_count, signature_count, validation_count, invariant=True):
    return dict(zip(FIELDS, (status, reason, trace, discovery, validation, failures,
                            raw_count, context_count, signature_count, validation_count,
                            invariant), strict=True))


def golden_studies():
    # Independent obligations: each complete expected report is specified here
    # rather than obtained by executing either implementation.
    names = ["a", "b"]
    d0 = case(names, "discovery", "d", "Y", 0)
    d1 = case(names, "discovery", "d", "Y", 1)
    d3 = case(names, "discovery", "d", "Y", 3)
    v0 = case(names, "validation", "v", "Y", 0)
    v1 = case(names, "validation", "v", "Y", 1)
    yield "discovery-falsified", study(names, [d0]), expected(
        "FALSIFIED", "No candidate fits discovery.", [row("d", 0, names)],
        [], [], [], 1, 1, 1, 0)
    yield "validation-falsified", study(names, [d1, v0]), expected(
        "FALSIFIED", "Validation contradicted every discovery survivor.", [row("d", 1, ["b"])],
        ["a"], [], [failure("v", "a", "N", "Y")], 1, 1, 1, 1)
    yield "sole-candidate", study(["a"], [
        case(["a"], "discovery", "d", "Y", 1),
        case(["a"], "validation", "v", "Y", 1)]), expected(
        "UNRESOLVED", "The sole declared rule fits, but no rival was tested.", [row("d", 1, [])],
        ["a"], ["a"], [], 1, 1, 1, 1)
    yield "ambiguous-discovery", study(names, [d3, v1]), expected(
        "UNRESOLVED", "Discovery did not distinguish a single candidate.", [row("d", 2, [])],
        names, ["a"], [failure("v", "b", "N", "Y")], 1, 1, 1, 1)
    yield "absent-holdout", study(names, [d1]), expected(
        "UNRESOLVED", "No held-out observations were supplied.", [row("d", 1, ["b"])],
        ["a"], ["a"], [], 1, 1, 1, 0)
    yield "identified", study(names, [d1, v1]), expected(
        "IDENTIFIED", "One discovery candidate matched all held-out observations.", [row("d", 1, ["b"])],
        ["a"], ["a"], [], 1, 1, 1, 1)

    # Raw repeats and signature-equivalent context IDs count differently.
    # The prediction map has opposite order to hypothesis declaration.
    names = ["β", "a", "e\u0301", "é"]
    d = case(names, "discovery", "d", "Y", 7)
    v2 = case(names, "validation", "v2", "Y", 4)
    v1 = case(names, "validation", "v1", "N", 6)
    yield "ordered-repeats", study(names, [
        v2, d, v1, dict(d, extra="irrelevant"), dict(v2, extra=17),
        dict(d, id="d2"), dict(v2, id="v3")]), expected(
        "UNRESOLVED", "Discovery did not distinguish a single candidate.",
        [row("d", 3, ["é"]), row("d2", 3, [])],
        names[:3], ["e\u0301"], [
            failure("v2", "β", "N", "Y"), failure("v2", "a", "N", "Y"),
            failure("v1", "β", "Y", "N"),
            failure("v3", "β", "N", "Y"), failure("v3", "a", "N", "Y")],
        3, 2, 1, 3)

    # No normalization: composed/decomposed spellings are distinct labels.
    # Supplementary scalars and embedded NULs survive JSON and native transfer.
    names = ["e\u0301", "é", "😀"]
    discovery_id, validation_id = "d\0😀", "v\u2028"
    outcomes = ["✓", "\0"]
    def unicode_row(key, split, predictions):
        return {"id": key, "split": split, "observed": outcomes[0],
                "predictions": dict(zip(reversed(names), predictions, strict=True))}
    d = unicode_row(discovery_id, "discovery", ["\0", "\0", "✓"])
    v = unicode_row(validation_id, "validation", ["✓", "\0", "✓"])
    yield "unicode-scalars", {"hypotheses": names, "outcomes": outcomes, "cases": [d, v]}, expected(
        "IDENTIFIED", "One discovery candidate matched all held-out observations.",
        [row(discovery_id, 1, ["é", "😀"])], ["e\u0301"], ["e\u0301"], [],
        1, 1, 1, 1)

    # Two distinct discovery signatures and progressive elimination.
    names = ["a", "b", "c"]
    yield "successive-elimination", study(names, [
        case(names, "discovery", "1", "Y", 7),
        case(names, "discovery", "2", "N", 3),
        case(names, "discovery", "3", "Y", 1),
        case(names, "validation", "4", "N", 1)]), expected(
        "IDENTIFIED", "One discovery candidate matched all held-out observations.",
        [row("1", 3, []), row("2", 2, ["c"]), row("3", 1, ["b"])],
        ["a"], ["a"], [], 3, 3, 3, 1)


def invalid_studies():
    names = ["a", "b"]
    good = case(names, "discovery", "d", "Y", 1)
    base = study(names, [good])
    yield "not-object", wire([]), "expected a study object"
    yield "missing-names", wire({}), "hypotheses must be a nonempty list of distinct names"
    yield "duplicate-names", wire(dict(base, hypotheses=["a", "a"])), "hypotheses must be a nonempty list of distinct names"
    yield "unicode-whitespace-name", wire(dict(base, hypotheses=["\u2003"])), "hypotheses must be a nonempty list of distinct names"
    yield "python-whitespace-name", wire(dict(base, hypotheses=["\u001c"])), "hypotheses must be a nonempty list of distinct names"
    yield "outcomes-type", wire(dict(base, outcomes="Y")), "outcomes must be a nonempty list of distinct names"
    yield "missing-cases", wire(dict(base, cases=[])), "cases must be a nonempty list"
    yield "case-type", wire(dict(base, cases=[None])), "each case must be an object"
    yield "case-id", wire(dict(base, cases=[dict(good, id="\u00a0")])), "each case needs an id and discovery or validation split"
    yield "case-split", wire(dict(base, cases=[dict(good, split=[])])), "each case needs an id and discovery or validation split"
    yield "prediction-keys", wire(dict(base, cases=[dict(good, predictions={"a": "Y"})])), "d: require one prediction per declared hypothesis"
    yield "prediction-value", wire(dict(base, cases=[dict(good, predictions={"a": "Y", "b": 1})])), "d: observations and predictions must use declared outcome labels"
    yield "observation-value", wire(dict(base, cases=[dict(good, observed="unknown")])), "d: observations and predictions must use declared outcome labels"
    yield "mixed-split-repeat", wire(dict(base, cases=[good, dict(good, split="validation")])), "d: a context cannot be both discovery and validation"
    yield "conflicting-repeat", wire(dict(base, cases=[good, dict(good, observed="N")])), "d: conflicting repeat"
    yield "no-discovery", wire(dict(base, cases=[dict(good, split="validation")])), "at least one discovery case is required"
    yield "duplicate-json-member", b'{"hypotheses":[],"hypotheses":[]}', "duplicate JSON field: hypotheses"
    yield "duplicate-nested-member", b'{"extra":{"a":1,"a":2}}', "duplicate JSON field: a"
    # Syntax/encoding diagnostic text belongs to the respective parser.
    yield "invalid-utf8", b'{"bad":"\xff"}', None
    yield "malformed-json", b'{"missing":', None


def out_of_profile_studies():
    # The owner accepts these, while strict-scalar JSON translation rejects them.
    study_with_surrogate = study(["\ud800"], [case(["\ud800"], "discovery", "d", "Y", 1)])
    yield "lone-surrogate", wire(study_with_surrogate)
    clean = study(["a"], [case(["a"], "discovery", "d", "Y", 1)])
    for word in (b"NaN", b"Infinity", b"-Infinity", b"1e400"):
        yield word.decode("ascii"), wire(clean)[:-1] + b',"unused":' + word + b'}'
    yield "depth-101", wire(clean)[:-1] + b',"unused":' + b"[" * 100 + b"0" + b"]" * 100 + b"}"


def _pairs(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate field in observed report")
    return result


def observe(command, directory, payload=None, *, file=False, args=None):
    # Native execution must not rely on a Python executable on PATH; reverse
    # Python runs isolated with an absolute interpreter and no forge on sys.path.
    environment = dict(os.environ)
    environment.pop("PYTHONPATH", None)
    environment["PATH"] = str(directory)
    if args is None:
        args = ["-"]
        if file:
            path = directory / "study.json"
            path.write_bytes(payload)
            args = [str(path)]
            payload = None
    result = subprocess.run([*command, *args], input=payload, cwd=directory,
                            env=environment, capture_output=True, timeout=15)
    stdout, stderr = result.stdout, result.stderr
    if result.returncode in (0, 1, 3):
        if stderr or not stdout:
            raise ValueError("successful report must have stdout and empty stderr")
        report = json.loads(stdout, object_pairs_hook=_pairs)
        if not isinstance(report, dict) or tuple(report) != FIELDS or STATUS.get(report.get("status")) != result.returncode:
            raise ValueError("observed report keys or status/exit code differ")
        if stdout != (json.dumps(report, indent=2) + "\n").encode("ascii"):
            raise ValueError("observed stdout bytes differ from Python JSON format")
        return {"exit": result.returncode, "report": report, "stderr": ""}
    if result.returncode != 2 or stdout or not stderr:
        raise ValueError(f"unexpected process result: {result.returncode}, {stdout!r}, {stderr!r}")
    return {"exit": 2, "report": None, "stderr": stderr.decode("utf-8", errors="backslashreplace")}


def agrees(left, right):
    # JSON object order in this public report is fixed; nested report fields,
    # all arrays, strings, numbers and Boolean types are observed exactly.
    return wire(left) == wire(right)


def rejected(observation, message=None):
    return (observation["exit"] == 2 and observation["report"] is None
            and (observation["stderr"] == f"Invalid study: {message}\n"
                 if message is not None else observation["stderr"].startswith("Invalid study: ")))


def replace_once(text, before, after):
    if text.count(before) != 1:
        raise ValueError(f"expected one mutation site: {before!r}")
    return text.replace(before, after)


PYTHON_EDITS = {
    "filter": ('== case["observed"] for case in cases', '!= case["observed"] for case in cases'),
    "trace": ('if case["predictions"][name] == case["observed"]:',
              'if case["predictions"][name] != case["observed"]:'),
    "decision": ("elif len(candidates) > 1:", "elif len(candidates) > 2:"),
}
RUST_EDITS = {
    "filter": ("cases.iter().all(|case|\n        case.predictions[name].as_str() == case.observed.as_str()",
               "cases.iter().all(|case|\n        case.predictions[name].as_str() != case.observed.as_str()"),
    "trace": ("// BEGIN TRACE_PREDICATE\ncase.predictions[name].as_str() == case.observed.as_str()",
              "// BEGIN TRACE_PREDICATE\ncase.predictions[name].as_str() != case.observed.as_str()"),
    "decision": ("else if candidates > 1", "else if candidates > 2"),
}


def build_targets(directory, rust, target_dir):
    raw = rust.encode("utf-8")
    record = construct(raw, source_id="translated_scorer_program.rs")
    recovered = replay(record, original=raw)
    reverse = rust_to_python(recovered.decode("utf-8"))
    if python_to_rust(reverse) != rust:
        raise ValueError("reverse then forward did not reproduce the canonical Rust program")
    project = directory / "native"
    project.mkdir(parents=True)
    for name in ("Cargo.toml", "Cargo.lock"):
        shutil.copyfile(CARGO_FILES / name, project / name)
    (project / "main.rs").write_bytes(recovered)
    environment = dict(os.environ, CARGO_TARGET_DIR=str(target_dir))
    cargo = os.environ.get("CARGO", "cargo")
    subprocess.run([cargo, "build", "--locked", "--manifest-path", str(project / "Cargo.toml")],
                   env=environment, check=True, stdout=subprocess.DEVNULL)
    import tomllib
    package = tomllib.loads((project / "Cargo.toml").read_text())["package"]["name"]
    executable = target_dir / "debug" / package
    if not executable.is_file():
        raise ValueError("native executable was not built")
    reverse_path = directory / "reverse.py"
    reverse_path.write_text(reverse, encoding="utf-8")
    IDs = {"rust_source_sha256": sha256(raw).hexdigest(), "physical_receipt": record["receipt"],
           "reverse_python_sha256": sha256(reverse.encode("utf-8")).hexdigest(),
           "reforward_matches_rust": True}
    return [str(executable)], [sys.executable, "-I", str(reverse_path)], IDs


def _refusal(translator, source, old, new):
    modified = replace_once(source, old, new)
    try:
        translator(modified)
    except ValueError as exc:
        return str(exc)
    raise ValueError("unsupported source change was admitted")


def qualify(reference):
    source = pinned_bytes(reference, PYTHON_HASH).decode("utf-8")
    rust_source = python_to_rust(source)
    goldens = list(golden_studies())
    valid = [(name, wire(data)) for name, data, _ in goldens]
    valid += [(name, wire(data)) for name, data in matrix_studies()]
    if len({name for name, _ in valid}) != len(valid):
        raise ValueError("duplicate valid witness ID")
    invalid = list(invalid_studies())
    refusals = list(out_of_profile_studies())
    disagreements, observations, controls, outside = [], [], {}, {}
    with TemporaryDirectory(prefix="scorer-program-") as tmp:
        work = Path(tmp)
        owner_path = work / "owner.py"
        owner_path.write_text(source, encoding="utf-8")
        owner = [sys.executable, "-I", str(owner_path)]
        baseline = work / "baseline"
        native, reverse, ids = build_targets(baseline, rust_source, work / "target")
        expected_rows = {}
        for name, raw in valid:
            p, r, b = (observe(command, baseline, raw) for command in (owner, native, reverse))
            expected_rows[name] = p
            observations.append([name, p, r, b])
            if not agrees(p, r) or not agrees(p, b):
                disagreements.append(name)
        file_observations = []
        for name, data, obligation in goldens:
            if not agrees(expected_rows[name], {"exit": STATUS[obligation["status"]],
                                                "report": obligation, "stderr": ""}):
                raise ValueError(f"owner disagrees with independent full report {name}")
            # File mode independently exercises the whole input and output path.
            raw = wire(data)
            reports = [observe(command, baseline, raw, file=True) for command in (owner, native, reverse)]
            if not all(agrees(expected_rows[name], report) for report in reports):
                disagreements.append(name + ":file")
            file_observations.append([name, reports])
        invalid_observations = []
        for name, raw, message in invalid:
            reports = [observe(command, baseline, raw) for command in (owner, native, reverse)]
            if not all(rejected(result, message) for result in reports):
                disagreements.append(name + ":invalid")
            invalid_observations.append([name, reports if message else [report["exit"] for report in reports]])
        # Missing file paths are dynamically generated, so compare status and effect.
        reports = [observe(command, baseline, args=[str(baseline / "missing.json")])
                   for command in (owner, native, reverse)]
        if not all(rejected(result) for result in reports):
            disagreements.append("missing-file")
        for name, raw in refusals:
            p, r, b = (observe(command, baseline, raw) for command in (owner, native, reverse))
            explicit = all(result["stderr"].startswith("Invalid study: outside scalar JSON profile:")
                           for result in (r, b))
            if p["exit"] not in (0, 1, 3) or not rejected(r) or not rejected(b) or not explicit:
                disagreements.append(name + ":domain")
            outside[name] = {"owner_exit": p["exit"], "native_exit": r["exit"], "reverse_exit": b["exit"],
                             "refusal_has_explicit_diagnostic": explicit,
                             "input_sha256": sha256(raw).hexdigest(), "owner_report_sha256": digest(p["report"])}
        # Each mutation executes a new native binary and an independently
        # executed reverse translation. The counterpart CPython edit provides
        # an independently implemented oracle even for mutations originating in Rust.
        for slot in PYTHON_EDITS:
            mutant_python = replace_once(source, *PYTHON_EDITS[slot])
            mutant_owner = work / f"{slot}.py"
            mutant_owner.write_text(mutant_python, encoding="utf-8")
            witness = [sys.executable, "-I", str(mutant_owner)]
            for origin in ("python", "rust"):
                altered = (python_to_rust(mutant_python) if origin == "python"
                           else replace_once(rust_source, *RUST_EDITS[slot]))
                mutant_dir = work / f"{origin}-{slot}"
                n, b, identities = build_targets(mutant_dir, altered, work / "target")
                # Goldens suffice to detect the independently selected faults.
                changed = []
                rows = []
                for name, data, _ in goldens:
                    raw = wire(data)
                    p, a, z = (observe(command, mutant_dir, raw) for command in (witness, n, b))
                    rows.append([name, p, a, z])
                    if not agrees(p, a) or not agrees(p, z):
                        raise ValueError(f"{origin}-{slot}: alteration does not transfer for {name}")
                    if not agrees(expected_rows[name], a):
                        changed.append(name)
                if not changed:
                    raise ValueError(f"seeded defect {origin}-{slot} survived every test")
                controls[f"{origin}-{slot}"] = dict(
                    **identities, mutant_python_sha256=sha256(mutant_python.encode("utf-8")).hexdigest(),
                    first_witness=changed[0], witnesses_detecting=len(changed), witness_ids=changed,
                    observations_sha256=digest(rows))

        unsupported = {}
        for origin, translator, text in (("python", python_to_rust, source),
                                         ("rust", rust_to_python, rust_source)):
            unsupported[origin + "-admission"] = _refusal(
                translator, text, "at least one discovery case is required", "changed admission rule")
            unsupported[origin + "-report"] = _refusal(
                translator, text, '"discovery_observations":', '"discovery_observations_changed":')
    return {
        "profile": "rust-gonol.scorer-program-differential/1",
        "python_owner": {"repository": "The-Interdependency/skill-lib", "commit": OWNER_REVISION,
                         "path": "action-calibration/scripts/identify_rules.py", "sha256": PYTHON_HASH},
        "python_version": sys.version.split()[0],
        "rustc": subprocess.check_output([os.environ.get("RUSTC", "rustc"), "--version"], text=True).strip(),
        "cargo": subprocess.check_output([os.environ.get("CARGO", "cargo"), "--version"], text=True).strip(),
        "dependencies": {name: sha256((CARGO_FILES / name).read_bytes()).hexdigest()
                         for name in ("Cargo.toml", "Cargo.lock")},
        "translated_sources": ids,
        "scope": "strict scalar JSON, validated/admission cases, independent file/stdin processes; exact report bytes, key/array order, exit status",
        "hand_derived_studies": [name for name, _, _ in goldens],
        "distinct_golden_decisions": len({(r["status"], r["reason"]) for _, _, r in goldens}),
        "valid_stdin_cases": len(valid), "valid_file_cases": len(goldens),
        "input_sha256": digest([[name, sha256(raw).hexdigest()] for name, raw in valid]),
        "valid_observations_sha256": digest(observations),
        "valid_file_observations_sha256": digest(file_observations),
        "invalid_stdin_cases": len(invalid), "invalid_file_cases": 1,
        "invalid_case_ids": [name for name, _, _ in invalid],
        "invalid_input_sha256": digest([[name, sha256(raw).hexdigest()] for name, raw, _ in invalid]),
        "invalid_observations_sha256": digest(invalid_observations),
        "out_of_profile_controls": outside, "seeded_defects": controls,
        "unsupported_source_refusals": unsupported, "disagreements": disagreements,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scorer", type=Path, help="Exact pinned skill-lib identify_rules.py")
    result = qualify(parser.parse_args().scorer)
    print(json.dumps(result, indent=2, sort_keys=True))
    raise SystemExit(bool(result["disagreements"]))
# ratios: loc_comments=330:25 imports_exports=14:14 calls_definitions=167:17

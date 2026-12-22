"""Recover and qualify complete programs against separate process obligations.

The public path selects the historical interpreter or explicit native-frame
source reduction with virtual inputs. Fixed qualification alone executes
hash-pinned trusted scorer variants under the separate CPython oracle.
Use the check-program / qualify-program CLI commands; reports encode bytes as hex.
"""

from __future__ import annotations

from dataclasses import asdict
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

from .profile import MAX_SOURCE, Unsupported
from .program_cases import cases, check_case, effect_signatures
from .program_runtime import ProcessEnvironment
from .program_semantics import execute_program
from .rule_scorer import EXAMPLE, HASHES, REVISION, SCRIPT, _sources
from .substrate import UnsupportedObservation


# === CONTRACTS ===
# id: program_public_interpretation
#   given: separate process obligations and supplied program bytes
#   then: the explicit source lane produces observations and typed equality decides every case without running target Python under CPython
# id: program_native_qualification_boundary
#   given: the exact pinned scorer and fixed registered variants
#   then: CPython witnesses output bytes and exit status while independent obligations expose each named defect
# id: program_missing_evidence
#   given: absent obligations, unsupported semantics or an unavailable typed observation
#   then: the checking result remains UNRESOLVED rather than successful or a program counterexample
# === END CONTRACTS ===


HERE = Path(__file__).resolve().parent
CONTRACT_SCHEMA = "the-interdependency.python-program-contract"
MAX_CONTRACT_BYTES = 1_048_576
EDITS = {
    "equivalent": ("candidates = survivors\n", "candidates = survivors + []\n"),
    "wrong-status": ('"FALSIFIED": 1', '"FALSIFIED": 0'),
    "omit-duplicate-check": (", object_pairs_hook=_unique_fields", ""),
    "replacement-decoding": ('raw.decode("utf-8")', 'raw.decode("utf-8", errors="replace")'),
    "wrong-output-stream": ("sys.stdout.buffer.write(", "sys.stderr.buffer.write("),
    "omit-newline": ('json.dumps(report, indent=2) + "\\n"', 'json.dumps(report, indent=2) + ""'),
    "successful-input-error": ('parser.exit(2, f"Invalid study: {exc}\\n")',
                               'parser.exit(0, f"Invalid study: {exc}\\n")'),
}
DECISIVE = {
    "wrong-status": "falsified-status",
    "omit-duplicate-check": "duplicate-nested",
    "replacement-decoding": "invalid-utf8",
    "wrong-output-stream": "stdin-identified",
    "omit-newline": "stdin-identified",
    "successful-input-error": "malformed-json",
}


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def wire(value):
    """Keep every byte while producing a deterministic, explicitly typed JSON report."""
    if type(value) is bytes:
        return {"type": "bytes", "hex": value.hex()}
    if type(value) is tuple or type(value) is list:
        return [wire(item) for item in value]
    if type(value) is dict:
        return {key: wire(item) for key, item in value.items()}
    if value is None or type(value) in (str, bool, int, float):
        return value
    raise TypeError(f"report value outside wire profile: {type(value).__name__}")


def _required(condition, message):
    if not condition:
        raise ValueError(message)


def _unique(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError(f"duplicate contract field: {key}")
        value[key] = item
    return value


def _read(path, limit):
    if not Path(path).is_file():
        raise Unsupported("program checks require regular input files")
    with Path(path).open("rb") as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise Unsupported("input exceeds the declared program-check byte profile")
    return raw


def _hex(value, field):
    if type(value) is not str or len(value) % 2 or any(c not in "0123456789abcdef" for c in value):
        raise ValueError(field + " requires lowercase hexadecimal bytes")
    return bytes.fromhex(value)


def _environment(record):
    if type(record) is not dict or set(record) != {"argv", "stdin_hex", "files", "cwd"}:
        raise ValueError("environment requires exactly argv, stdin_hex, files and cwd")
    if type(record["argv"]) is not list or not record["argv"] or any(type(v) is not str for v in record["argv"]):
        raise ValueError("argv requires a nonempty list of strings, including the program name")
    if type(record["files"]) is not dict or any(type(k) is not str for k in record["files"]):
        raise ValueError("files requires a mapping of virtual paths to hexadecimal bytes")
    if type(record["cwd"]) is not str:
        raise ValueError("cwd requires a string")
    return ProcessEnvironment(argv=tuple(record["argv"]), stdin=_hex(record["stdin_hex"], "stdin_hex"),
                              files={path: _hex(value, "file bytes") for path, value in record["files"].items()},
                              cwd=record["cwd"])


def _load_contract(raw):
    contract = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique)
    if type(contract) is not dict or set(contract) != {"schema", "version", "obligation_source", "cases"}:
        raise ValueError("program contract fields are schema, version, obligation_source and cases")
    if contract["schema"] != CONTRACT_SCHEMA or contract["version"] != "1.0.0":
        raise ValueError("unsupported program contract schema/version")
    if type(contract["obligation_source"]) is not str or not contract["obligation_source"].strip():
        raise ValueError("obligation_source must identify the independently owned requirements")
    if type(contract["cases"]) is not list or not contract["cases"]:
        raise ValueError("a program contract requires at least one case")
    seen = set()
    for case in contract["cases"]:
        if type(case) is not dict or set(case) != {"id", "requirement", "environment", "expected"}:
            raise ValueError("each case requires exactly id, requirement, environment and expected")
        if type(case["id"]) is not str or not case["id"].strip() or case["id"] in seen:
            raise ValueError("case IDs must be nonempty and unique")
        seen.add(case["id"])
        if type(case["requirement"]) is not str or not case["requirement"].strip():
            raise ValueError("case requirement must be nonempty")
        _environment(case["environment"])
        expected = case["expected"]
        if type(expected) is not dict or set(expected) != {"exit_code", "stdout_hex", "stderr_hex", "effects"}:
            raise ValueError("expected requires exit_code, stdout_hex, stderr_hex and effects")
        if type(expected["exit_code"]) is not int or not 0 <= expected["exit_code"] <= 255:
            raise ValueError("expected exit_code must be an integer in 0..255")
        _hex(expected["stdout_hex"], "stdout_hex")
        _hex(expected["stderr_hex"], "stderr_hex")
        if type(expected["effects"]) is not list or not expected["effects"] or any(type(v) is not str or not v for v in expected["effects"]):
            raise ValueError("expected effects must be a nonempty sequence of effect signatures")
    return contract


def check_program_sources(engine, contract_path, program_path, workspace):
    """Interpret supplied source; a required refusal never becomes a passing case."""
    native = getattr(engine, "execution", None) == "native-geometry-source-v4"
    if native:
        from .native_geometry.substrate import PROFILE
        from .native_geometry.native_program import NativeProgramRefusal
        from .native_geometry.native_source import SourceError
        refusals = (Unsupported, UnsupportedObservation, NativeProgramRefusal, SourceError)
    else:
        refusals = (Unsupported, UnsupportedObservation)
    try:
        raw = _read(program_path, 4 * MAX_SOURCE + 3)
        declaration = _read(contract_path, MAX_CONTRACT_BYTES)
        contract = _load_contract(declaration)
        target = engine.replay(raw, Path(program_path).name, Path(workspace) / "program")
    except (Unsupported, ValueError, UnicodeError) as error:
        return {"standing": "UNRESOLVED", "reason": str(error), "cases": []}
    report = {"schema": "the-interdependency.python-program-observation", "version": "1.0.0",
              "program_sha256": _sha(raw), "program_receipt": target.receipt,
              "contract_sha256": _sha(declaration), "obligation_source": contract["obligation_source"],
              "execution": "interpreted-program-with-declared-native-library-adapters", "cases": []}
    if native:
        report["execution"] = engine.execution
        report["native_profile"] = engine.profile
    for case in contract["cases"]:
        row = {"id": case["id"], "requirement": case["requirement"], "expected": case["expected"]}
        try:
            if native:
                observed, construction = engine.execute(target, _environment(case["environment"]))
                row["native_construction"] = construction
            else:
                observed = execute_program(target.source, _environment(case["environment"]))
            expected = case["expected"]
            projection = {"exit_code": observed["exit_code"], "stdout_hex": observed["stdout"].hex(),
                          "stderr_hex": observed["stderr"].hex(), "effects": effect_signatures(observed)}
            differences = [name for name in expected if projection[name] != expected[name]]
            if observed["termination"] != {"kind": "exit", "code": expected["exit_code"]}:
                differences.append("termination")
            # JSON schema field order is not a process obligation. Sequence
            # order, byte values and scalar types remain part of the comparison.
            compared = engine.compare(projection, {name: expected[name] for name in projection})
            if not compared.equal:
                differences.append("typed_observation")
            if type(observed["termination"].get("code")) is not int and "termination" not in differences:
                differences.append("termination")
            row.update(standing="FAIL" if differences else "PASS", failures=differences,
                       observed=wire(observed), observation_jaccard=compared.similarity)
        except refusals as error:
            row.update(standing="UNRESOLVED", reason=str(error))
        report["cases"].append(row)
    statuses = {row["standing"] for row in report["cases"]}
    report["standing"] = "FAIL" if "FAIL" in statuses else "PASS" if statuses == {"PASS"} else "UNRESOLVED"
    return report


def _variants(original):
    result = {"original": original}
    for name, (before, after) in EDITS.items():
        _required(original.count(before) == 1, f"ambiguous fixed program edit: {name}")
        result[name] = original.replace(before, after)
    return result


def _native(raw, case, permitted):
    """Execute only fixed hash-verified scorer variants in disposable fixture state.

    This is a trusted qualification lane, not a sandbox for user submissions.
    Native observation covers stdout/stderr/exit; effect tracing is a distinct
    interpreted-lane witness, not a claim of native system-call instrumentation.
    """
    _required(_sha(raw) in permitted, "native execution refused an unregistered source")
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        (root / "identify_rules.py").write_bytes(raw)
        for name, data in case.files.items():
            _required(Path(name).name == name and name not in ("", ".", "..", "identify_rules.py"), "invalid native fixture path")
            (root / name).write_bytes(data)
        environment = {name: os.environ[name] for name in ("PATH", "SYSTEMROOT") if name in os.environ}
        environment.update(LC_ALL="C", LANG="C", COLUMNS="80")
        result = subprocess.run([sys.executable, "-I", "-S", "-X", "utf8=1", "identify_rules.py", *case.argv[1:]],
                                input=case.stdin, capture_output=True, cwd=root, env=environment)
    return {"stdout": result.stdout, "stderr": result.stderr, "exit_code": result.returncode}


def qualify_programs(engine, checkout, workspace):
    """Close the intact scorer boundary against fixed obligations and CPython."""
    _required(platform.python_implementation() == "CPython" and platform.python_version() == "3.12.16",
              "program qualification requires CPython 3.12.16")
    files = _sources(checkout)
    original = files[SCRIPT].decode("utf-8")
    variants = _variants(original)
    permitted = {_sha(source.encode("utf-8")) for source in variants.values()}
    probes = list(cases(json.loads(files[EXAMPLE])))
    _required(len({case.name for case in probes}) == len(probes) > 0, "missing or duplicate program probes")
    root = Path(workspace)
    obligation = engine.replay((HERE / "program_cases.py").read_bytes(), "program_cases.py", root / "obligations")
    report = {"standing": "STACK_LOCAL_QUALIFICATION", "source_revision": REVISION,
              "source_sha256": HASHES, "runtime": platform.python_version(),
              "obligation_receipt": obligation.receipt,
              "execution_boundary": "complete unchanged scorer source, module startup through declared shutdown",
              "native_observation": ["stdout bytes", "stderr bytes", "exit status"],
              "native_invocation": ["CPython 3.12.16", "-I", "-S", "-X", "utf8=1", "identify_rules.py", "declared arguments"],
              "effect_observation": "interpreted event sequence and addresses; payloads retained; no native syscall trace claimed",
              "cases": {case.name: wire(asdict(case)) for case in probes}, "variants": {}}
    report["instrument_sha256"] = {p.name: _sha(p.read_bytes()) for p in sorted(HERE.glob("*.py")) if not p.name.startswith("test_")}
    for name, source in variants.items():
        target = engine.replay(source.encode("utf-8"), SCRIPT, root / name)
        rows = {}
        for case in probes:
            environment = ProcessEnvironment(argv=case.argv, stdin=case.stdin, files=case.files)
            observed = execute_program(target.source, environment)
            native = _native(target.raw, case, permitted)
            actual = {key: observed[key] for key in native}
            agreement = engine.compare(actual, native)
            _required(agreement.equal, f"{name}/{case.name}: interpreter differs from CPython: {wire(actual)} != {wire(native)}")
            failures = check_case(case, observed)
            rows[case.name] = {"standing": "FAIL" if failures else "PASS", "failures": failures,
                               "cpython_exact": agreement.equal, "observed": wire(observed)}
        failures = [key for key, row in rows.items() if row["standing"] == "FAIL"]
        if name in ("original", "equivalent"):
            _required(not failures, f"{name}: independent program obligations failed: {failures}")
        else:
            decisive = DECISIVE[name]
            _required(decisive in failures, f"{name}: seeded defect survived its decisive obligation {decisive}")
        report["variants"][name] = {"source_sha256": _sha(target.raw), "receipt": target.receipt,
                                     "failures": failures, "cases": rows,
                                     "edit": list(EDITS[name]) if name in EDITS else None}
    # Exercise the public checking entry with obligations authored separately
    # from the candidate; this path must never use the native witness lane.
    fixture = HERE / "fixtures" / "byte_echo.py"
    contract = HERE / "fixtures" / "byte_echo.contract.json"
    original_check = check_program_sources(engine, contract, fixture, root / "public-original")
    _required(original_check["standing"] == "PASS", "public program checker rejected the byte-copy contract")
    wrong = root / "wrong_stream.py"
    wrong.write_bytes(fixture.read_bytes().replace(b"sys.stdout.buffer.write", b"sys.stderr.buffer.write"))
    wrong_check = check_program_sources(engine, contract, wrong, root / "public-wrong-stream")
    _required(wrong_check["standing"] == "FAIL", "public program checker lost the output stream obligation")
    report["public_controls"] = {"original": original_check, "wrong_stream": wrong_check}
    return report

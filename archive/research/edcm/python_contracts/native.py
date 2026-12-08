"""Run the pinned skill-lib catalog witnesses against recovered Python source."""

from __future__ import annotations

import hashlib
import importlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import traceback
import unittest


SOURCE_PATH = "skill_lib/mcp_catalog.py"
WITNESS_PATH = "tests/test_mcp_catalog.py"
SOURCE_SHA = "7e70735bf19c4daa81e6fa76be0ac79670a3d8798d1ea6db4a3aabd2ed1d4b65"
WITNESS_SHA = "746a1591b5562d381796338169a27aa71a961f72d6151811dfc97a78529383a1"
# The subprocess can execute exactly these recovered, reviewed programs.
SOURCE_DIGESTS = {
    "original": SOURCE_SHA,
    "rename_helper": "53aac630d7599f9123a4aaf6cde66d7b058ebf1d623b2d13d13c7cfdd24a601f",
    "stale_receipt": "1eb0207d35a860dfcad225297dfcd57f0f053f432f4ae499ff796b0a4d79c2d7",
    "duplicate_roots": "e1b386b5b50aa099777c737a3400c06bedd39d13cbd1f9259e54237b549069e0",
    "drop_co_load": "b1ab4660ff92aecb8eee0bf4763158fa914ae18dd168bf28b65d2dd3039a2f9d",
    "empty_description": "8f9ef2d5a6a973fda2b5db5687f04096e8783f4d50b80a747a0a2a25f89109c1",
    "unrelated_runtime_error": "628a6e1719edf5ba86a0580d195c7aa71c0564869c5cb3d06827732a27136d61",
}
PREFIX = "tests.test_mcp_catalog.CatalogTests.test_"
DISCOVER = "discovery_and_activation_are_exact"
DISCLOSURE = "receipts_and_disclosure_are_snapshot_bound"
CYCLE = "co_load_cycle_is_one_activation"
SCOPE = "scope_refuses_incomplete_closure_without_hidden_identity"
CASES = {PREFIX + name for name in (
    DISCOVER, DISCLOSURE, CYCLE, SCOPE, "invalid_relations_and_paths_refuse",
    "malformed_activation_inputs_refuse", "symlink_and_duplicate_field_refuse",
)}

# For the pinned witness revision, require the first named assertion/call site.
# An import error, skipped case or failure elsewhere cannot kill these controls.
FAULT_SITES = {
    "original": {},
    "rename_helper": {},
    "stale_receipt": {DISCLOSURE: ("FAIL", 62)},
    "duplicate_roots": {DISCOVER: ("FAIL", 40)},
    "drop_co_load": {DISCOVER: ("FAIL", 43), CYCLE: ("FAIL", 98)},
    "empty_description": {},
    "unrelated_runtime_error": {DISCOVER: ("ERROR", 37), SCOPE: ("ERROR", 68)},
}
DESCRIPTION = "Instruction discovery fixture"


def native_variants(source: bytes) -> dict[str, bytes]:
    if hashlib.sha256(source).hexdigest() != SOURCE_SHA:
        raise ValueError("unexpected catalog source revision")
    edits = {
        "rename_helper": (b"_order(", b"_activation_order(", 3),
        "stale_receipt": (b"if retained.get(n) == skill.sha256:", b"if n in retained:", 1),
        "duplicate_roots": (b"sorted({_name(n) for n in roots})", b"sorted(_name(n) for n in roots)", 1),
        "drop_co_load": (
            b"for kind, target in self._skills[owner].edges:",
            b"for kind, target in self._skills[owner].edges:\n                if kind == 'load_with':\n                    continue",
            1,
        ),
        "empty_description": (b'"description": self.description', b'"description": ""', 1),
        "unrelated_runtime_error": (
            b"return [self._skills[name].summary() for name in sorted(self._allowed)]",
            b"raise RuntimeError('seeded discovery runtime error')", 1,
        ),
    }
    result = {"original": source}
    for name, (before, after, count) in edits.items():
        if source.count(before) != count:
            raise ValueError(f"ambiguous control edit: {name}")
        result[name] = source.replace(before, after)
    return result


def _exception(err, witness_filename):
    frames = traceback.extract_tb(err[2])
    frame = next((frame for frame in reversed(frames) if Path(frame.filename).name == witness_filename), None)
    return {
        "type": err[0].__name__, "message": str(err[1]),
        "line": frame.lineno if frame else None,
        "statement": frame.line if frame else None,
    }


class _Result(unittest.TestResult):
    """Keep subtest details under their collected parent witness."""

    def __init__(self, witness_filename="test_mcp_catalog.py"):
        super().__init__()
        self.witness_filename = witness_filename
        self.cases = {}
        self.harness_errors = []

    def startTest(self, test):
        super().startTest(test)
        if test.id() in self.cases:
            self.harness_errors.append(f"duplicate witness identity: {test.id()}")
        self.cases[test.id()] = {"id": test.id(), "status": "INCOMPLETE", "details": []}

    def record(self, test, status, detail=None):
        case = self.cases.get(test.id())
        if case is None:  # unittest represents class/module setup failures separately.
            self.harness_errors.append({"id": test.id(), "status": status, "detail": detail})
            return
        severity = {"INCOMPLETE": -1, "PASS": 0, "SKIP": 1, "FAIL": 2, "ERROR": 3}
        if severity[status] >= severity[case["status"]]:
            case["status"] = status
        if detail is not None:
            case["details"].append(detail)

    def addSuccess(self, test):
        self.record(test, "PASS")

    def addError(self, test, err):
        self.record(test, "ERROR", _exception(err, self.witness_filename))

    def addFailure(self, test, err):
        self.record(test, "FAIL", _exception(err, self.witness_filename))

    def addSubTest(self, test, subtest, err):
        if err:
            kind = "FAIL" if issubclass(err[0], test.failureException) else "ERROR"
            self.record(test, kind, {**_exception(err, self.witness_filename), "subtest": subtest.id()})

    def addSkip(self, test, reason):
        self.record(getattr(test, "test_case", test), "SKIP", {"reason": reason})

    def addExpectedFailure(self, test, err):
        self.record(test, "SKIP", {**_exception(err, self.witness_filename), "reason": "expected failure"})

    def addUnexpectedSuccess(self, test):
        self.record(test, "FAIL", {"reason": "unexpected success"})


def _description_probe(root):
    """Independent observer for the list_skills description promise in README.md:53."""
    from skill_lib.mcp_catalog import SkillCatalog

    skill = root / "demo"
    skill.mkdir()
    (skill / "SKILL.md").write_text("example\n", encoding="utf-8")
    row = {"name": "demo", "description": DESCRIPTION, "path": "demo/SKILL.md"}
    (root / "skills.json").write_text(json.dumps({
        "repo": "The-Interdependency/skill-lib", "version": 1, "skills": [row],
    }), encoding="utf-8")
    actual = SkillCatalog(root).discover()[0].get("description")
    return {"status": "PASS" if actual == DESCRIPTION else "FAIL", "expected": DESCRIPTION, "actual": actual}


def _child(catalog):
    root = Path.cwd()
    sys.path.append(str(root))
    module = importlib.import_module("tests.test_mcp_catalog")
    suite = unittest.defaultTestLoader.loadTestsFromModule(module)
    collected = suite.countTestCases()
    result = _Result()
    suite.run(result)
    reports = list(result.cases.values())
    for row in reports:
        if row["status"] == "INCOMPLETE":
            result.harness_errors.append(f"incomplete witness: {row['id']}")
    if result.harness_errors or len(reports) != collected:
        status = "HARNESS_ERROR"
    elif not collected:
        status = "EMPTY"
    else:
        status = "EXECUTED"
    payload = {"status": status, "discovered": collected, "cases": reports, "harness_errors": result.harness_errors}
    if catalog:
        try:
            payload["description_probe"] = _description_probe(root)
        except Exception:
            payload["description_probe"] = {"status": "ERROR", **_exception(sys.exc_info(), Path(WITNESS_PATH).name)}
    return payload


def _execute(recovered, witness, catalog):
    # These branches and witnesses are trusted experiment fixtures, never a sandbox for submissions.
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        for path, data in ((SOURCE_PATH, recovered), (WITNESS_PATH, witness)):
            target = root / path
            target.parent.mkdir()
            (target.parent / "__init__.py").touch()
            target.write_bytes(data)
        run = subprocess.run(
            [sys.executable, "-I", "-S", "-B", str(Path(__file__).resolve()), "--worker", str(int(catalog))],
            cwd=root, capture_output=True, text=True, check=False,
        )
        if run.returncode:
            return {"status": "HARNESS_ERROR", "discovered": None, "cases": [],
                    "harness_errors": [run.stderr.strip().replace(temp, "<fixture>") or f"worker exit {run.returncode}"]}
        try:
            return json.loads(run.stdout)
        except json.JSONDecodeError:
            return {"status": "HARNESS_ERROR", "discovered": None, "cases": [],
                    "harness_errors": ["invalid worker result", run.stdout.strip(), run.stderr.strip()]}


def run_witnesses(recovered: bytes, witness: bytes) -> dict:
    """Execute the pinned owner witnesses on one of the reviewed recovered variants."""
    if hashlib.sha256(witness).hexdigest() != WITNESS_SHA:
        raise ValueError("native owner witness bytes do not match the pinned skill-lib revision")
    digest = hashlib.sha256(recovered).hexdigest()
    if digest not in SOURCE_DIGESTS.values():
        raise ValueError("recovered catalog is outside the pinned control set")
    return {**_execute(recovered, witness, True), "witness_sha256": WITNESS_SHA,
            "source_sha256": digest}


def assess_native(name: str, report: dict) -> dict:
    """Assess control sensitivity separately from failing, skipped or errored underlying tests."""
    expected = {PREFIX + key: value for key, value in FAULT_SITES[name].items()}
    rows = report["cases"]
    matches = (report["status"] == "EXECUTED" and len(rows) == len(CASES) == report["discovered"]
               and {row["id"] for row in rows} == CASES and report.get("witness_sha256") == WITNESS_SHA
               and report.get("source_sha256") == SOURCE_DIGESTS[name])
    for row in rows:
        status, line = expected.get(row["id"], ("PASS", None))
        matches = matches and row["status"] == status
        if line is not None:
            kind = "AssertionError" if status == "FAIL" else "RuntimeError"
            matches = matches and any(
                detail.get("line") == line and detail.get("type") == kind for detail in row["details"]
            )
    probe = report.get("description_probe", {})
    wanted = {"empty_description": "FAIL", "unrelated_runtime_error": "ERROR"}.get(name, "PASS")
    matches = matches and probe.get("status") == wanted
    if wanted == "FAIL":
        matches = matches and probe.get("actual") == "" and probe.get("expected") == DESCRIPTION

    classification = {
        "original": "BASELINE_PASS", "rename_helper": "REFACTOR_PRESERVED",
        "empty_description": "SURVIVED_OWNER_WITNESSES",
        "unrelated_runtime_error": "EXECUTION_ERROR_CONTROL",
    }.get(name, "KILLED_BY_NAMED_WITNESS")
    return {"standing": classification if matches else "UNEXPECTED_EVIDENCE", "matches_protocol": bool(matches)}


if __name__ == "__main__" and len(sys.argv) == 3 and sys.argv[1] == "--worker":
    print(json.dumps(_child(bool(int(sys.argv[2])))))

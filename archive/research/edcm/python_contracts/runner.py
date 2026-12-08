"""Compare independent obligations with recovered programs and preserve counterexamples."""

from __future__ import annotations

import ast
import hashlib
import json
import platform
import stat
from pathlib import Path
import tempfile

from . import native
from .external_case import external_fixture
from .exhaustive import exhaust_octets
from .oracles import Case, OracleError, collect
from .rule_scorer import qualify_scorer
from .semantics import MAX_SOURCE, MissingEntry, Unsupported, evaluate
from .substrate import PINS, UnsupportedObservation, verify_checkout

HERE = Path(__file__).resolve().parent


def _digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _expectation(case):
    if case.exception is not None:
        return ("raise", case.exception, case.exception_message)
    return ("return", case.expected)


def _outcome(call, args):
    try:
        return ("return", call(*args))
    except MissingEntry as exc:
        return ("missing", exc.args[0])
    except Unsupported:
        raise
    except (ArithmeticError, LookupError, TypeError, ValueError, AttributeError, NameError) as exc:
        return ("raise", type(exc).__name__, str(exc))


def _display(outcome):
    if outcome[0] == "missing":
        return {"kind": "missing", "function": outcome[1]}
    if outcome[0] == "raise":
        return {"kind": "raise", "exception": outcome[1], "message": outcome[2]}
    return {"kind": "return", "type": type(outcome[1]).__name__, "literal": repr(outcome[1])}


def exercise(engine, program, cases, *, reference=None, offset=0):
    rows = []
    for case in cases:
        row = {"function": case.function, "contract_line": case.line + offset,
               "inputs": repr(case.args), "expected": _display(_expectation(case))}
        try:
            actual = _outcome(evaluate, (program, case.function, case.args))
        except Unsupported as exc:
            rows.append({**row, "standing": "UNRESOLVED", "reason": str(exc)})
            continue
        try:
            comparison = engine.compare(actual, _expectation(case))
        except UnsupportedObservation as exc:
            rows.append({**row, "standing": "UNRESOLVED", "reason": str(exc)})
            continue
        row.update(observed=_display(actual), similarity=comparison.similarity,
                   standing="PASS" if comparison.equal else "FAIL")
        if reference is not None:
            control = _outcome(reference[case.function], case.args)
            row["cpython"] = _display(control)
            try:
                row["evaluators_agree"] = engine.compare(actual, control).equal
            except UnsupportedObservation as exc:
                rows.append({**row, "standing": "UNRESOLVED", "reason": str(exc)})
                continue
            if not row["evaluators_agree"]:
                row["standing"] = "EVALUATOR_DIVERGENCE"
        rows.append(row)
    return rows


def _standing(rows):
    statuses = {row["standing"] for row in rows}
    if "EVALUATOR_DIVERGENCE" in statuses:
        return "EVALUATOR_DIVERGENCE"
    if "FAIL" in statuses:
        return "FAIL"
    return "PASS" if statuses == {"PASS"} else "UNRESOLVED"


def check_sources(engine, contract, program, workspace):
    """Read contracts separately; user-supplied source is never executed by CPython."""
    def read_path(path):
        if not stat.S_ISREG(path.stat().st_mode):
            raise ValueError("check inputs must be regular files")
        byte_limit = 4 * MAX_SOURCE + 3
        with path.open("rb") as stream:
            data = stream.read(byte_limit + 1)
        if len(data) > byte_limit:
            raise Unsupported("source file exceeds the check input budget")
        return data

    try:
        contract_bytes = read_path(contract)
        program_bytes = read_path(program)
    except Unsupported as exc:
        return {"standing": "UNRESOLVED", "reason": str(exc), "cases": []}
    witness = engine.replay(contract_bytes, contract.name, workspace / "owner")
    target = engine.replay(program_bytes, program.name, workspace / "program")
    report = {"contract": {"source": contract.name, "receipt": witness.receipt},
              "program": {"source": program.name, "receipt": target.receipt}, "cases": []}
    try:
        if len(witness.source) > MAX_SOURCE or len(target.source) > MAX_SOURCE:
            raise Unsupported("decoded source exceeds the check profile")
        cases = collect(witness.source)
        owners = [n.name for n in ast.parse(witness.source).body
                  if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
                  and not n.name.startswith("_")]
        witnessed = {case.function for case in cases}
        unwitnessed = [name for name in owners if name not in witnessed]
        rows = exercise(engine, target.source, cases)
    except (Unsupported, OracleError, SyntaxError, RecursionError) as exc:
        return {**report, "standing": "UNRESOLVED", "reason": str(exc)}
    standing = _standing(rows)
    if unwitnessed and standing == "PASS":
        standing = "UNRESOLVED"
    report.update(cases=rows, unwitnessed_public_definitions=unwitnessed, standing=standing)
    if not cases:
        report["reason"] = "No source-owned examples were collected."
    return report


def _edit(source, before, after):
    if source.count(before) != 1:
        raise ValueError("ambiguous qualification edit: " + before)
    return source.replace(before, after)


def _required(condition, message):
    if not condition:
        raise RuntimeError(message)


def _trusted_functions(raw, source_id):
    # Only the instrument's fixed fixtures and hash-pinned upstream fragment enter this path.
    scope = {}
    exec(compile(raw, source_id, "exec"), scope)
    return scope


def _family(engine, workspace, source_id, owner, variants, fail_indices, expected_count, offset=0, *, exhaustive=False):
    frozen = engine.replay(owner.encode(), source_id, workspace / "contract")
    cases = collect(frozen.source)
    _required(len(cases) == expected_count > 0, f"{source_id}: incomplete contract collection")
    report = {"source": source_id, "contract_receipt": frozen.receipt, "variants": {}}
    recovered = {}
    for name, source in variants.items():
        target = engine.replay(source.encode(), source_id, workspace / name)
        recovered[name] = target.source
        reference = _trusted_functions(target.raw, source_id)
        rows = exercise(engine, target.source, cases, reference=reference, offset=offset)
        wanted = fail_indices.get(name, [])
        unresolved = [r for r in rows if r["standing"] not in ("PASS", "FAIL") or not r.get("evaluators_agree")]
        _required(not unresolved, f"{source_id}/{name}: unresolved or divergent evaluation {unresolved}")
        bad = [i for i, r in enumerate(rows) if r["standing"] == "FAIL"]
        _required(bad == wanted, f"{source_id}/{name}: expected failures {wanted}, observed {bad}; rows={rows}")
        _required(name == "original" or target.receipt != frozen.receipt, "variant source identity did not change")
        report["variants"][name] = {"receipt": target.receipt, "standing": _standing(rows), "cases": rows}
    if exhaustive:
        report["two_octet_domain"] = exhaust_octets(engine, recovered)
    return report


def _additional_controls(engine, source, spec, workspace, family):
    wrong = _edit(source, spec["implementation"], spec["fault"])
    friendly = _edit(wrong, "['a', 'a', 'b', 'a']", "['b', 'a', 'a', 'a']")
    latent = _edit(source, spec["implementation"], "return [] if prior == ['unseen'] else prior + current")
    variants = {"oracle_drift": friendly, "survivor": latent}
    result = _family(engine, workspace / "extra", "fixtures/sequence.py", source,
                     variants, {"oracle_drift": [0]}, spec["examples"])
    family["variants"].update(result["variants"])
    # Demonstrate that the candidate's own rewritten examples would all pass.
    drifted = exercise(engine, friendly, collect(friendly))
    _required(_standing(drifted) == "PASS", "oracle drift fixture did not validate its own defect")
    # Fresh example is an instrument probe outside the owner's three declared examples.
    extra = Case("append_round", (["unseen"], ["b"]), ["unseen", "b"], None, 0)
    finding, = exercise(engine, latent, [extra], reference=_trusted_functions(latent, "sequence-survivor"))
    finding.pop("contract_line")
    _required(finding["standing"] == "FAIL" and finding["evaluators_agree"], "survivor counterexample missing")
    return {"drifted_expectations_evaluated_on_candidate": _standing(drifted),
            "survivor_counterexample": finding}


def qualify(engine, skill_lib, rule_scorer=None):
    _required(platform.python_implementation() == "CPython" and platform.python_version() == "3.12.16",
              "qualification requires the CPython 3.12.16 reference runtime")
    verify_checkout("skill-lib", skill_lib)
    protocol_bytes = (HERE / "protocol.json").read_bytes()
    protocol = json.loads(protocol_bytes)
    report = {"standing": "STACK_LOCAL_EXPERIMENT", "revisions": PINS, "runtime": platform.python_version(),
              "protocol_sha256": _digest(protocol_bytes), "example_families": {}}
    sources = sorted(p for p in HERE.glob("*.py") if not p.name.startswith("test_"))
    sources += sorted((HERE / "fixtures").glob("*.py"))
    report["instrument_sha256"] = {str(p.relative_to(HERE)): _digest(p.read_bytes()) for p in sources}
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        for name, spec in protocol["fixtures"].items():
            source_id = f"fixtures/{name}.py"
            source = (HERE / source_id).read_text(encoding="utf8")
            variants = {"original": source, "refactor": _edit(source, spec["implementation"], spec["equivalent"]),
                        "mutant": _edit(source, spec["implementation"], spec["fault"])}
            family = _family(engine, root / name, source_id, source, variants,
                             {"mutant": spec["failing_cases"]}, spec["examples"], exhaustive=name == "byte_order")
            report["example_families"][name] = family
            if name == "sequence":
                report["controls"] = _additional_controls(engine, source, spec, root / name, family)
        external = external_fixture()
        family = _family(engine, root / "difflib", external.source_id, external.source, external.variants,
                         {"mutant": [2]}, 4, external.line_offset)
        family.update(upstream_commit=external.revision, upstream_blob=external.git_blob,
                      fragment_sha256=external.source_sha256)
        report["example_families"]["cpython.difflib"] = family

        source = (skill_lib / native.SOURCE_PATH).read_bytes()
        witness = engine.replay((skill_lib / native.WITNESS_PATH).read_bytes(), native.WITNESS_PATH, root / "witness")
        report["native"] = {"witness": native.WITNESS_PATH, "witness_receipt": witness.receipt, "variants": {}}
        for name, raw in native.native_variants(source).items():
            target = engine.replay(raw, native.SOURCE_PATH, root / f"native-{name}")
            run = native.run_witnesses(target.raw, witness.raw)
            probe = run.get("description_probe", {})
            if probe.get("status") in ("PASS", "FAIL"):
                measured = engine.compare(probe["actual"], probe["expected"])
                _required(measured.equal == (probe["status"] == "PASS"), "description outcome mismatch")
                probe["edcm_similarity"] = measured.similarity
            decision = native.assess_native(name, run)
            _required(decision["matches_protocol"], f"{name}: unexpected native evidence {run}")
            report["native"]["variants"][name] = {"receipt": target.receipt, **decision, **run}

        # Run the same fail-closed public checking path as an operator supplying files.
        (root / "owner.py").write_text("def answer():\n    pass\n")
        (root / "program.py").write_text("raise RuntimeError('this input must never execute')\n")
        empty = check_sources(engine, root / "owner.py", root / "program.py", root / "empty")
        _required(empty["standing"] == "UNRESOLVED" and not empty["cases"], "empty evidence passed")
        original = HERE / "fixtures/boundary.py"
        (root / "program.py").write_text(original.read_text().replace(
            "return 0 <= used <= limit", "if False:\n        outside()\n    return 0 <= used <= limit"))
        unsupported = check_sources(engine, original, root / "program.py", root / "unsupported")
        _required(unsupported["cases"] and all(r["standing"] == "UNRESOLVED" for r in unsupported["cases"]),
                  "unsupported syntax was admitted")
        report["controls"].update(empty=empty, unsupported=unsupported)
        if rule_scorer is not None:
            report["rule_scorer"] = qualify_scorer(engine, rule_scorer, root / "rule-scorer")
            from .program_runner import qualify_programs
            report["program_boundary"] = qualify_programs(engine, rule_scorer, root / "program-boundary")
    return report

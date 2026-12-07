"""Qualify exact function spans of the merged skill-lib rule scorer against independent witnesses."""

import ast
from copy import deepcopy
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import runpy
import unittest

from .native import _Result
from .rule_cases import studies
from .semantics import Unsupported, prepare
from .substrate import verify_checkout


REVISION = "32aea61b19aca6c432ac0aa9ff3d5951b1b0eadf"
SCRIPT = "action-calibration/scripts/identify_rules.py"
WITNESS = "tests/test_identify_rules.py"
EXAMPLE = "action-calibration/examples/rule-identification.json"
HASHES = {
    SCRIPT: "6a160a7a96a0eb4d94b366a7de596468b57d05cda5060d1d1cd449f1af18f4da",
    WITNESS: "65e724dbb6fa29e9ae2dbbaa7d64a1bea3ee36d499d2ffdc2d2de6e3d86c9fa9",
    EXAMPLE: "723845e81f83a2eb918896ceed02d369699c5290f817ad261d80bf98935fb77d",
}
CORE = ("_names", "_survivors", "identify", "_unique_fields")
OWNER_TESTS = {
    "test_100_repeats_cannot_replace_the_distinguishing_case",
    "test_discovery_trace_shows_first_occurrence_order_and_actual_eliminations",
    "test_failed_heldout_has_an_observable_counterexample",
    "test_fixture_predictions_and_external_observations",
    "test_leaked_context_conflicting_repeat_and_duplicate_json_key",
    "test_missing_unregistered_and_malformed_values_are_invalid",
    "test_no_discovery_survivor_and_missing_holdout_are_distinct",
    "test_single_declared_rule_can_be_falsified_but_never_distinguished",
    "test_unicode_study_on_ascii_streams",
}


@dataclass(frozen=True)
class Edit:
    before: str
    after: str
    failing_probes: tuple = ()
    # A native test failure counts only at the named independent assertion.
    native_site: tuple | None = None


REPEATS = "test_100_repeats_cannot_replace_the_distinguishing_case"
EDITS = {
    "equivalent": Edit("candidates = survivors\n", "candidates = survivors + []\n"),
    "select_on_holdout": Edit("elif len(candidates) > 1:", "elif len(remaining) > 1:",
                              ("100-repeats",), (REPEATS, 88)),
    "collapse_observations": Edit('"discovery_observations": len(all_discovery)',
                                  '"discovery_observations": len(discovery)', ("100-repeats",), (REPEATS, 84)),
    "erase_failure_rows": Edit('"validation_failures": failures', '"validation_failures": []',
                               ("failed-holdout", "two-by-two-holdouts"), ("test_failed_heldout_has_an_observable_counterexample", 99)),
    "accept_conflict": Edit('raise ValueError(f"{key}: conflicting repeat")', 'pass',
                            ("conflicting-repeat",), ("test_leaked_context_conflicting_repeat_and_duplicate_json_key", 129)),
    "count_ids_as_signatures": Edit('"discovery_signatures": len(signatures)', '"discovery_signatures": len(discovery)',
                                    ("different-ids-same-signature",)),
}


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _require(ok, message):
    if not ok:
        raise ValueError(message)


def _sources(checkout):
    verify_checkout("skill-lib #160", checkout, revision=REVISION)
    files = {path: (checkout / path).read_bytes() for path in HASHES}
    _require({path: _sha(raw) for path, raw in files.items()} == HASHES,
             "unexpected scorer, fixture or witness bytes")
    return files


def core_span(source):
    """Preserve bytes/lines between four consecutive original definitions, without AST rewriting."""
    body = ast.parse(source).body
    indices = [i for i, node in enumerate(body) if isinstance(node, ast.FunctionDef) and node.name in CORE]
    functions = [body[i] for i in indices]
    _require(tuple(fn.name for fn in functions) == CORE and indices == list(range(indices[0], indices[0] + len(CORE)))
             and all(not fn.decorator_list for fn in functions), "ambiguous rule scorer boundary")
    first, last = functions[0].lineno, functions[-1].end_lineno
    return "".join(source.splitlines(keepends=True)[first - 1:last]), [first, last]


def _refusal(source):
    try:
        prepare(source, "identify")
    except Unsupported as exc:
        return str(exc)
    raise AssertionError("unsupported scorer source was admitted")


DIRECT_CALLS = {
    "test_100_repeats_cannot_replace_the_distinguishing_case": 1,
    "test_discovery_trace_shows_first_occurrence_order_and_actual_eliminations": 2,
    "test_leaked_context_conflicting_repeat_and_duplicate_json_key": 2,
    "test_missing_unregistered_and_malformed_values_are_invalid": 6,
    "test_no_discovery_survivor_and_missing_holdout_are_distinct": 2,
    "test_single_declared_rule_can_be_falsified_but_never_distinguished": 2,
}


def _owner_run(root, name, edit, core):
    # Only the hash-verified witness and fixture, pinned source and the fixed edits
    # above are staged here. Its subprocess calls exercise the real file and stdin CLI.
    namespace = runpy.run_path(str(root / WITNESS), run_name="rule_scorer_owner")
    case_type = namespace["RuleIdentificationTest"]
    native_identify = namespace["identify"]
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(case_type)
    result = _Result(Path(WITNESS).name)
    suite.run(result)
    rows = {test_id.rsplit(".", 1)[-1]: row for test_id, row in result.cases.items()}
    _require(set(rows) == OWNER_TESTS and result.testsRun == len(OWNER_TESTS) and not result.harness_errors,
             f"{name}: incomplete owner witness collection")
    failures = []
    for identity, row in rows.items():
        if row["status"] == "PASS":
            continue
        _require(row["status"] == "FAIL", f"{name}/{identity}: {row}")
        for detail in row["details"]:
            _require(detail["type"] == "AssertionError", f"unattributed owner failure: {row}")
            failures.append((identity, detail["line"]))
    expected = [edit.native_site] if edit and edit.native_site else []
    _require(failures == expected, f"{name}: native witness failures {failures} != {expected}")
    # The six owner methods below call identify() directly. Run their original
    # assertions again with only that binding replaced. Embedded CLI calls stay native.
    interpreted = prepare(core, "identify")
    direct = _Result(Path(WITNESS).name)
    calls = {}
    for method, count in DIRECT_CALLS.items():
        calls[method] = 0

        def score(study):
            calls[method] += 1
            return interpreted((study,))

        case_type.setUp.__globals__["identify"] = score
        test = case_type(method)
        test.run(direct)
        row = direct.cases.get(test.id())
        _require(row == rows[method] and calls[method] == count and not direct.harness_errors,
                 f"{name}/{method}: interpreted owner witness disagrees: {row}, calls={calls[method]}")
    return native_identify, rows, calls


def _outcome(fn, args):
    try:
        return ("return", fn(*deepcopy(args)))
    except (ValueError, TypeError, LookupError, ArithmeticError, NameError, AttributeError) as exc:
        return ("raise", type(exc).__name__, str(exc))


def _obligation(probe, outcome):
    if probe.fields is not None:
        expected = ("return", probe.fields)
        if probe.whole_return or outcome[0] != "return" or type(outcome[1]) is not dict:
            return outcome, expected
        projected = {key: outcome[1][key] for key in probe.fields if key in outcome[1]}
        return ("return", projected), expected
    # The owner may require just an exception class, or also a substring.
    expected = ("raise", "ValueError")
    if probe.error_text is not None:
        expected += (True,)
    if outcome[0] != "raise":
        return outcome, expected
    observed = outcome[:2]
    if probe.error_text is not None:
        observed += (probe.error_text in outcome[2],)
    return observed, expected


def _run_probes(engine, source, native_identify, native_hook, probes):
    calls = {name: prepare(source, name) for name in ("identify", "_unique_fields")}
    references = {"identify": native_identify, "_unique_fields": native_hook}
    results = {}
    for probe in probes:
        execute = calls[probe.function]
        actual = _outcome(lambda *args: execute(args), probe.args)
        runtime = _outcome(references[probe.function], probe.args)
        comparison = engine.compare(actual, runtime)
        _require(comparison.equal, f"{probe.name}: evaluator {actual!r} differs from CPython {runtime!r}")
        observed, expected = _obligation(probe, actual)
        obligation = engine.compare(observed, expected)
        results[probe.name] = {"standing": "PASS" if obligation.equal else "FAIL", "outcome": actual,
                               "obligation_jaccard": obligation.similarity, "cpython_exact": comparison.equal}
    return results


def qualify_scorer(engine, checkout, workspace):
    files = _sources(checkout)
    witness = engine.replay(files[WITNESS], WITNESS, workspace / "witness")
    example = json.loads(files[EXAMPLE])
    probes = list(studies(example))
    _require(len({p.name for p in probes}) == len(probes), "duplicate scorer probe")
    report = {"stack_base": "ee6b86ad0309d4f4e7906faca8ece815764de95e",
              "parent_evaluator_merge": "67951c10a34c1a96ee7a73223186a6b56c9719bd",
              "revision": REVISION, "source_sha256": HASHES, "witness_receipt": witness.receipt,
              "core_definitions": CORE, "native_boundary": "full script and unchanged upstream unittest/CLI",
              "interpreted_owner_boundary": "only direct identify calls rebound; embedded subprocesses remain native",
              "probes": {p.name: {"function": p.function, "arguments": p.args, "owner_assertion_line": p.line,
                         "whole_return": p.whole_return, "expected": p.fields if p.fields is not None else {"raises": "ValueError", "contains": p.error_text}}
                         for p in probes}, "variants": {}}
    fixed = workspace / "native"
    for path, raw in ((WITNESS, witness.raw), (EXAMPLE, files[EXAMPLE])):
        (fixed / path).parent.mkdir(parents=True, exist_ok=True)
        (fixed / path).write_bytes(raw)
    (fixed / SCRIPT).parent.mkdir(parents=True, exist_ok=True)
    original = files[SCRIPT].decode("utf-8")
    for name, edit in {"original": None, **EDITS}.items():
        source = original
        if edit:
            _require(original.count(edit.before) == 1, f"ambiguous fixed edit: {name}")
            source = original.replace(edit.before, edit.after)
        target = engine.replay(source.encode(), SCRIPT, workspace / name)
        core, span = core_span(target.source)
        if name == "original":
            report["whole_module_refusal"] = _refusal(target.source)
        (fixed / SCRIPT).write_bytes(target.raw)
        native_identify, owner_rows, direct = _owner_run(fixed, name, edit, core)
        native_hook = native_identify.__globals__["_unique_fields"]
        rows = _run_probes(engine, core, native_identify, native_hook, probes)
        failed = [key for key, row in rows.items() if row["standing"] == "FAIL"]
        expected = list(edit.failing_probes) if edit else []
        _require(failed == expected, f"{name}: behavioral failures {failed} != {expected}")
        for key in failed:
            _require(rows[key]["outcome"][0] == "return", f"{name}/{key}: incidental exception at kill site")
        original_rows = rows if name == "original" else report["variants"]["original"]["results"]
        changed = [key for key in rows if not engine.compare(rows[key]["outcome"], original_rows[key]["outcome"]).equal]
        _require(name != "equivalent" or not changed, f"refactor changed complete outcomes: {changed}")
        report["variants"][name] = {"edit": [edit.before, edit.after] if edit else None,
            "changed_outputs_vs_original": changed, "source_sha256": _sha(target.raw), "receipt": target.receipt,
            "source_lines": span, "core_sha256": _sha(core.encode()), "owner_tests": owner_rows,
            "interpreted_owner_calls": direct, "results": rows}
    # An uncalled unsupported operation inside the declared boundary invalidates admission.
    dead = original.replace("    hypotheses = _names(", "    if False:\n        return open('outside')\n    hypotheses = _names(")
    _require(dead != original, "absent refusal edit")
    target = engine.replay(dead.encode(), SCRIPT, workspace / "dead_branch")
    core, span = core_span(target.source)
    report["dead_branch"] = {"receipt": target.receipt, "source_sha256": _sha(target.raw), "source_lines": span,
                             "core_sha256": _sha(core.encode()), "refusal": _refusal(core)}
    return report

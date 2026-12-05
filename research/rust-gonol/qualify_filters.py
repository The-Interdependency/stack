# ratios: loc_comments=240:8 imports_exports=14:16 calls_definitions=118:22
"""Compare the pinned scorer, compiled Rust and independently executed reverse Python.

Only the ordered filters are translated. Study admission, repeat checking and
context grouping have already occurred at the translation input boundary.
"""
import argparse
import ast
from hashlib import sha256
import io
from itertools import product
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from qualify_decision import OWNER_REVISION, PYTHON_HASH, payload_digest, pinned_bytes
from rust_gonol import construct, replay
from rust_gonol.filter_translation import python_to_rust, rust_to_python


WITNESS = Path(__file__).resolve().parent / "fixtures" / "filter_witness.rs"
FIELDS = ("case", "hypothesis", "predicted", "observed")
OBSERVABLES = ("discovery_survivors", "validation_survivors", "validation_failures")


def case(names, split, case_id, observed, match_mask):
    other = "N" if observed == "Y" else "Y"
    predictions = {name: observed if match_mask & (1 << i) else other
                   for i, name in reversed(list(enumerate(names)))}
    return dict(id=case_id, split=split, observed=observed, predictions=predictions)


def study(names, cases):
    return {"hypotheses": names, "outcomes": ["Y", "N"], "cases": cases}


def golden_studies():
    names = ["β", "a", "e\u0301", "é"]
    discovery = case(names, "discovery", "d", "Y", 7)
    first = case(names, "validation", "v2", "Y", 4)
    second = case(names, "validation", "v1", "N", 6)
    repeated = study(names, [first, discovery, second, discovery.copy(), first.copy(),
                             dict(discovery, id="d2"), dict(first, id="v3")])
    yield "repeats-and-order", repeated, {
        "discovery_survivors": ["β", "a", "e\u0301"], "validation_survivors": ["e\u0301"],
        "validation_failures": [
            dict(case="v2", hypothesis="β", predicted="N", observed="Y"),
            dict(case="v2", hypothesis="a", predicted="N", observed="Y"),
            dict(case="v1", hypothesis="β", predicted="Y", observed="N"),
            dict(case="v3", hypothesis="β", predicted="N", observed="Y"),
            dict(case="v3", hypothesis="a", predicted="N", observed="Y"),
        ],
        "discovery_observations": 3, "discovery_contexts": 2, "discovery_signatures": 1,
        "validation_contexts": 3, "repeat_invariant": True,
    }
    yield "successive-discovery-eliminations", study(names, [
        case(names, "discovery", "d1", "N", 7), case(names, "discovery", "d2", "Y", 6),
        case(names, "validation", "v", "N", 4),
    ]), {
        "discovery_survivors": ["a", "e\u0301"], "validation_survivors": ["e\u0301"],
        "validation_failures": [dict(case="v", hypothesis="a", predicted="Y", observed="N")],
    }
    yield "empty-holdout", study(names, [case(names, "discovery", "1", "N", 15)]), {
        "discovery_survivors": names, "validation_survivors": names, "validation_failures": [],
    }
    yield "empty-discovery-survivors", study(names, [
        case(names, "discovery", "1", "Y", 0), first]), {
        "discovery_survivors": [], "validation_survivors": [], "validation_failures": [],
    }


def matrix_studies():
    labels = ["z", "a"]
    for names in (labels, labels[::-1]):
        for masks in product(range(4), repeat=3):
            cases = [case(names, "discovery", "d", "Y", masks[0]),
                     case(names, "validation", "v1", "N", masks[1]),
                     case(names, "validation", "v2", "Y", masks[2])]
            yield f"{names[0]}-{masks[0]}{masks[1]}{masks[2]}", study(names, cases)


def admitted_inputs(study):
    # The oracle already accepted every repeat. Retain first-seen context order.
    unique = {case["id"]: case for case in study["cases"]}
    return (study["hypotheses"],
            [c for c in unique.values() if c["split"] == "discovery"],
            [c for c in unique.values() if c["split"] == "validation"])


class UnsupportedRustLabel(ValueError):
    """A Python label cannot be transferred unchanged into a Rust String."""


def write_studies(inputs):
    stream = io.BytesIO()

    def count(n):
        stream.write(n.to_bytes(4, "big"))

    def label(value, role):
        try:
            encoded = value.encode("utf-8")
        except UnicodeEncodeError as exc:
            scalar = ord(value[exc.start])
            raise UnsupportedRustLabel(
                f"{role} contains U+{scalar:04X} at index {exc.start}; Rust String requires Unicode scalar values"
            ) from exc
        count(len(encoded))
        stream.write(encoded)

    for names, discovery, validation in inputs:
        count(len(names))
        for name in names:
            label(name, "hypothesis name")
        for cases in (discovery, validation):
            count(len(cases))
            for c in cases:
                label(c["id"], "case ID")
                label(c["observed"], "observed outcome")
                for name in names:
                    label(c["predictions"][name], "prediction")
    return stream.getvalue()


def read_reports(data, size):
    stream = io.BytesIO(data)

    def read(n):
        raw = stream.read(n)
        if len(raw) != n:
            raise ValueError("truncated native report")
        return raw

    def count():
        return int.from_bytes(read(4), "big")

    def label():
        return read(count()).decode("utf-8")

    reports = []
    for _ in range(size):
        discovery = [label() for _ in range(count())]
        validation = [label() for _ in range(count())]
        failures = [{field: label() for field in FIELDS} for _ in range(count())]
        reports.append(dict(zip(OBSERVABLES, [discovery, validation, failures], strict=True)))
    if stream.read(1):
        raise ValueError("extra native report data")
    return reports


def compiled_reports(compiler, rust, inputs):
    request = write_studies(inputs)
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work / "filters.rs").write_text(rust, encoding="utf-8")
        (work / "main.rs").write_bytes(WITNESS.read_bytes())
        subprocess.run([compiler, "--edition=2021", "main.rs", "-o", "witness"], cwd=work, check=True)
        data = subprocess.check_output([work / "witness"], input=request)
    return read_reports(data, len(inputs))


def python_functions(source, filename):
    scope = {"__name__": "qualification"}
    exec(compile(source, filename, "exec"), scope)
    return scope


def source_kernels(source):
    # Let CPython compile the actual assigned expression without translating it.
    identify, = [f for f in ast.parse(source).body
                 if isinstance(f, ast.FunctionDef) and f.name == "identify"]
    value, = [s.value for s in identify.body if isinstance(s, ast.Assign)
              and isinstance(s.targets[0], ast.Name) and s.targets[0].id == "failures"]
    expression = compile(ast.Expression(value), "identify_rules.py", "eval")
    functions = python_functions(source, "identify_rules.py")

    def failures(candidates, validation):
        return eval(expression, {"candidates": candidates, "validation": validation})

    return {"_survivors": functions["_survivors"], "failures": failures}


def python_reports(functions, inputs):
    reports = []
    for names, discovery, validation in inputs:
        candidates = functions["_survivors"](names, discovery)
        reports.append({"discovery_survivors": candidates,
                        "validation_survivors": functions["_survivors"](candidates, validation),
                        "validation_failures": functions["failures"](candidates, validation)})
    return reports


def observe(rust, compiler, inputs):
    raw = rust.encode("utf-8")
    record = construct(raw, source_id="translated_scorer_filters.rs")
    recovered = replay(record, original=raw).decode("utf-8")
    reverse = rust_to_python(recovered)
    identity = {"rust_source_sha256": sha256(raw).hexdigest(),
                "physical_receipt": record["receipt"],
                "reverse_python_sha256": sha256(reverse.encode("utf-8")).hexdigest()}
    functions = python_functions(reverse, "recovered_filters.py")
    return identity, compiled_reports(compiler, recovered, inputs), python_reports(functions, inputs)


def replace_once(text, before, after):
    if text.count(before) != 1:
        raise ValueError(f"control requires one occurrence of {before!r}")
    return text.replace(before, after)


def surrogate_control(owner, rust):
    name = "\ud800"
    source = study([name], [case([name], "discovery", "d", "Y", 1)])
    wire = json.dumps(source, ensure_ascii=True)
    decoded = json.loads(wire)
    survivors = owner["identify"](decoded)["discovery_survivors"]
    if survivors != [name]:
        raise ValueError("expected CPython to preserve the surrogate hypothesis")
    try:
        # A refusal must still succeed when no compiler is available.
        with TemporaryDirectory() as tmp:
            compiled_reports(Path(tmp) / "absent-rustc", rust, [admitted_inputs(decoded)])
    except UnsupportedRustLabel as exc:
        return {"escaped_study": wire, "python_discovery_survivors": survivors,
                "native_transfer": "refused-before-compilation", "reason": str(exc)}
    raise ValueError("transfer accepted a lone surrogate in a hypothesis name")


def qualify(reference):
    owner_source = pinned_bytes(reference, PYTHON_HASH).decode("utf-8")
    owner = python_functions(owner_source, reference.name)
    goldens = list(golden_studies())
    studies = [(name, study) for name, study, _ in goldens] + list(matrix_studies())
    oracle = [owner["identify"](study) for _, study in studies]
    for (name, _, expected), actual in zip(goldens, oracle):
        if any(actual[field] != value for field, value in expected.items()):
            raise ValueError(f"pinned scorer differs from hand-derived obligation {name}")

    expected = [{field: report[field] for field in OBSERVABLES} for report in oracle]
    inputs = [admitted_inputs(study) for _, study in studies]
    names = [name for name, _ in studies]
    compiler = os.environ.get("RUSTC", "rustc")
    rust = python_to_rust(owner_source)
    identity, native, reverse = observe(rust, compiler, inputs)
    rows = list(zip(names, expected, native, reverse, strict=True))
    differences = [dict(case=name, expected=e, native=n, reverse=r)
                   for name, e, n, r in rows if not e == n == r]
    python_mutant = replace_once(owner_source, '== case["observed"] for case in cases',
                                 '!= case["observed"] for case in cases')
    name_major = replace_once(owner_source, "for c in validation for name in candidates",
                              "for name in candidates for c in validation")
    swapped_fields = replace_once(rust, "case.predictions[name].clone(), case.observed.clone()",
                                  "case.observed.clone(), case.predictions[name].clone()")
    controls = {}
    for name, changed_rust, changed_python in [
        ("python-origin-survivor-inequality", python_to_rust(python_mutant), python_mutant),
        ("python-origin-name-major-failures", python_to_rust(name_major), name_major),
        ("rust-origin-failure-equality", replace_once(rust, "!=", "=="), None),
        ("rust-origin-swapped-counterexample-values", swapped_fields, None),
    ]:
        ids, changed_native, changed_reverse = observe(changed_rust, compiler, inputs)
        mismatches = [case for case, e, n in zip(names, expected, changed_native, strict=True)
                      if e != n]
        if changed_native != changed_reverse or not mismatches:
            raise ValueError(f"native/reverse agreement or defect detection failed for {name}")
        if changed_python is not None:
            if python_reports(source_kernels(changed_python), inputs) != changed_native:
                raise ValueError(f"native translation disagrees with the altered Python source for {name}")
            ids["python_source_sha256"] = sha256(changed_python.encode("utf-8")).hexdigest()
        controls[name] = dict(**ids, studies_detecting=len(mismatches), first_witness=mismatches[0])

    return {
        "profile": "rust-gonol.scorer-filter-differential/1",
        "python_owner": dict(commit=OWNER_REVISION, sha256=PYTHON_HASH,
                             repository="The-Interdependency/skill-lib",
                             path="action-calibration/scripts/identify_rules.py"),
        "python_version": sys.version.split()[0],
        "rustc": subprocess.check_output([compiler, "--version"], text=True).strip(),
        "witness_sha256": sha256(WITNESS.read_bytes()).hexdigest(),
        "translated_sources": identity, "observables": OBSERVABLES,
        "hand_derived_studies": [name for name, _, _ in goldens],
        "matrix": "both name orders; all 4 two-name match masks on each of 3 cases",
        "studies": len(rows), "exact_agreements": len(rows) - len(differences),
        "studies_sha256": payload_digest(studies), "observations_sha256": payload_digest(rows),
        "differences": differences, "defect_controls": controls,
        "domain_control": surrogate_control(owner, rust),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scorer", type=Path, help="Exact pinned skill-lib identify_rules.py")
    report = qualify(parser.parse_args().scorer)
    print(json.dumps(report, indent=2, sort_keys=True))
    raise SystemExit(bool(report["differences"]))
# ratios: loc_comments=240:8 imports_exports=14:16 calls_definitions=118:22

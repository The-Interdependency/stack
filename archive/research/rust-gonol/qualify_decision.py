# ratios: loc_comments=32:90 imports_exports=12:6 calls_definitions=48:6
"""Compare the pinned CPython branch, the decision evaluator and compiled Rust.

Run qualify_decision.py /path/to/pinned/identify_rules.py > decision.json.
The document contains the complete count grid's digest and each disagreement.
Exit 1 indicates an observed disagreement. An unusable input or missing compiler
raises an error before a successful report can be produced.
"""
import argparse
import ast
from hashlib import sha256
from itertools import product
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

from rust_gonol import construct, evaluate_decision, replay


ROOT = Path(__file__).resolve().parent
FIXTURE = ROOT / "fixtures" / "scorer_decision.rs"
RUST_HASH = "64da038e275a76be491c74dcfa26ebdb6af0a73fb5b1b3dadd3192e91e40f9d4"
PYTHON_HASH = "6a160a7a96a0eb4d94b366a7de596468b57d05cda5060d1d1cd449f1af18f4da"
OWNER_REVISION = "32aea61b19aca6c432ac0aa9ff3d5951b1b0eadf"
COUNTS = ("hypotheses", "candidates", "remaining", "validation")
HARNESS = """mod decision;
fn main() {
    println!("{}", usize::BITS);
    for h in 0..4 {
        for c in 0..4 {
            for r in 0..4 {
                for v in 0..4 {
                    let (status, reason) = decision::decide(h, c, r, v);
                    println!("{} {} {} {}\\t{}\\t{}", h, c, r, v, status, reason);
                }
            }
        }
    }
}
"""


def pinned_bytes(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Unexpected source digest for {path.name}")
    return raw


def source_decision(reference):
    source = pinned_bytes(reference, PYTHON_HASH)
    function, = [node for node in ast.parse(source).body
                 if isinstance(node, ast.FunctionDef) and node.name == "identify"]
    branch = function.body[-2]
    if not isinstance(branch, ast.If):
        raise ValueError("Expected the pinned scorer's decision before its return")
    return compile(ast.Module(body=[branch], type_ignores=[]), "identify_rules.py", "exec")


def observe_python(decision, counts):
    # Each named source variable is a collection. Only its length and truth
    # value are used inside the pinned decision branch.
    context = {name: [None] * count for name, count in zip(COUNTS, counts, strict=True)}
    exec(decision, {"__builtins__": {"len": len}}, context)
    return context["status"], context["reason"]


def compiled_rows(compiler, source):
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work / "decision.rs").write_bytes(source)
        (work / "main.rs").write_text(HARNESS, encoding="ascii")
        subprocess.run([compiler, "--edition=2021", "main.rs", "-o", "decisions"],
                       cwd=work, check=True)
        output = subprocess.check_output([str(work / "decisions")], encoding="utf-8")
    width, *lines = output.splitlines()
    results = {}
    for line in lines:
        fields, status, reason = line.split("\t")
        counts = tuple(map(int, fields.split()))
        if counts in results:
            raise ValueError(f"Duplicate compiled observation for {counts}")
        results[counts] = (status, reason)
    return int(width), results


def payload_digest(value):
    payload = json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return sha256(payload).hexdigest()


def qualify(reference):
    decision = source_decision(reference)
    raw = pinned_bytes(FIXTURE, RUST_HASH)
    compiler = os.environ.get("RUSTC", "rustc")
    cfg = subprocess.check_output([compiler, "--print", "cfg"], text=True)
    width, = re.findall(r'^target_pointer_width="(\d+)"$', cfg, re.MULTILINE)
    width = int(width)
    record = construct(raw, source_id=FIXTURE.name, decision=True, usize_bits=width)
    recovered = replay(record, original=raw)
    native_width, native = compiled_rows(compiler, recovered)
    grid = list(product(range(4), repeat=4))
    if set(native) != set(grid) or native_width != width:
        raise ValueError("Rust observation inventory or target width differs")
    rows = []
    failures = []
    for counts in grid:
        expected = observe_python(decision, counts)
        interpreted = evaluate_decision(record, list(counts))
        row = {"counts": counts, "python": expected, "evaluated": interpreted, "native": native[counts]}
        rows.append(row)
        if not expected == interpreted == native[counts]:
            failures.append(row)
    return {
        "profile": "rust-gonol.scorer-decision-differential/1",
        "python_owner": {"repository": "The-Interdependency/skill-lib", "commit": OWNER_REVISION,
                         "path": "action-calibration/scripts/identify_rules.py", "sha256": PYTHON_HASH},
        "rust_source_sha256": RUST_HASH,
        "uchc_rust_decision_receipt": record["receipt"],
        "python_version": sys.version.split()[0],
        "rustc": subprocess.check_output([compiler, "--version"], text=True).strip(),
        "usize_bits": width,
        "grid": {"ordered_counts": COUNTS, "values_per_count": list(range(4))},
        "cases": len(rows),
        "distinct_python_results": len({row["python"] for row in rows}),
        "exact_agreements": len(rows) - len(failures),
        "observation_sha256": payload_digest(rows),
        "failures": failures,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scorer", type=Path, help="Exact pinned skill-lib identify_rules.py")
    report = qualify(parser.parse_args().scorer)
    print(json.dumps(report, indent=2, sort_keys=True))
    raise SystemExit(bool(report["failures"]))
# ratios: loc_comments=32:90 imports_exports=12:6 calls_definitions=48:6

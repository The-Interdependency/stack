# ratios: loc_comments=322:103 imports_exports=14:18 calls_definitions=152:18
"""Qualify reusable ordered typed functions as independent executable processes.

The reference is CPython executing the original fixture functions under an
isolated interpreter. Neither translation is permitted to import the forge or
the original code at runtime. Native builds use the existing locked Cargo
manifest; --python-only is explicitly partial evidence, never a native pass.
"""
import argparse
from copy import deepcopy
from hashlib import sha256
from itertools import product
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from rust_gonol import construct, replay
from rust_gonol.ordered_ir import recover_semantic, semantic_bytes, semantic_receipt
from rust_gonol.ordered_program import _RS_MARKER, python_to_rust, read_python, read_rust, rust_to_python


ROOT = Path(__file__).resolve().parent
FIXTURES = ROOT / "fixtures" / "ordered_programs"
CARGO_FILES = ROOT / "rust_gonol" / "program-cargo"
MAX_UINT = (1 << 64) - 1
PROGRAMS = ("route_labels", "count_band", "toggle_flags")
PYTHON_EDITS = {
    "route_labels": ("value == first", "value != first"),
    "count_band": ("amount >= lower", "amount > lower"),
}
RUST_EDITS = {
    "route_labels": ("(value.clone() == first.clone())", "(value.clone() != first.clone())"),
    "count_band": ("(amount.clone() >= lower.clone())", "(amount.clone() > lower.clone())"),
}
ORACLE = """import json, pathlib, runpy, sys
args = json.loads(sys.stdin.buffer.read() if sys.argv[2] == "-" else pathlib.Path(sys.argv[2]).read_bytes())
result = runpy.run_path(sys.argv[1])["solve"](*args)
sys.stdout.buffer.write((json.dumps(result, ensure_ascii=True) + "\\n").encode("ascii"))
"""


def wire(value):
    return json.dumps(value, ensure_ascii=True, separators=(",", ":")).encode("ascii")


def digest(value):
    return sha256(wire(value)).hexdigest()


def source(name):
    if name not in PROGRAMS:
        raise ValueError("unknown qualification fixture")
    return (FIXTURES / f"{name}.py").read_text(encoding="utf-8")


def goldens(name):
    # Hand-derived expectations are independent even of the CPython oracle.
    if name == "route_labels":
        return [
            ("empty", [[], "a", "b", True], []),
            ("disabled", [["a", "b", "a"], "a", "b", False], []),
            ("order-and-repeats", [["b", "x", "a", "b", "a"], "a", "b", True], ["b", "a", "b", "a"]),
            ("unicode-exact", [["e\u0301", "é", "e\u0301", "😀", "é"], "é", "😀", True], ["é", "😀", "é"]),
            ("control-data", [["\0", "\n", "\0"], "\0", "\n", True], ["\0", "\n", "\0"]),
            ("blocked", [["a", "blocked", "a"], "blocked", "a", True], ["a", "a"]),
            ("escaped-source-literal", [["☃", "☃\n", "☃"], "☃", "☃\n", True], ["☃", "☃"]),
        ]
    if name == "count_band":
        return [
            ("empty", [[], 0, MAX_UINT], 0),
            ("inclusive", [[0, 1, 2, 2, 3, MAX_UINT], 1, 2], 3),
            ("reversed-band", [[1, 2, 3], 3, 1], 0),
            ("max-u64", [[MAX_UINT, 0, MAX_UINT - 1, MAX_UINT], MAX_UINT, MAX_UINT], 2),
            ("zero-lower", [[0, 1, 2], 0, 0], 1),
        ]
    if name == "toggle_flags":
        return [
            ("empty", [[], False], [False]),
            ("unchanged", [[False, True, False, True], False], [False, False, True, False, True]),
            ("inverted", [[False, True, False, True], True], [False, True, False, True, False]),
        ]
    raise ValueError("unknown fixture")


def matrix(name):
    if name == "route_labels":
        sequences = [[], ["a"], ["b", "a"], ["a", "c", "a", "b"]]
        for index, (values, first, second, enabled) in enumerate(product(sequences, ["a", "b"], ["a", "c"], [False, True])):
            yield f"grid-{index}", [values, first, second, enabled]
    elif name == "count_band":
        sequences = [[], [0], [2, 0, 1, 2]]
        for index, (values, lower, upper) in enumerate(product(sequences, range(3), range(3))):
            yield f"grid-{index}", [values, lower, upper]
    elif name == "toggle_flags":
        # Every Boolean vector through length three, including multiplicity.
        index = 0
        for length in range(4):
            for flags in product([False, True], repeat=length):
                for invert in [False, True]:
                    yield f"grid-{index}", [list(flags), invert]
                    index += 1
    else:
        raise ValueError("unknown fixture")


def invalid_inputs(name):
    common = [
        ("not-array", b"{}"),
        ("missing-arguments", b"[]"),
        ("malformed-json", b"["),
        ("malformed-utf8", b'["\xff"]'),
    ]
    by_program = {
        "route_labels": [
            ("wrong-list-member", b"[[1],\"a\",\"b\",true]"),
            ("wrong-string-type", b'[[],true,"b",true]'),
            ("wrong-bool-type", b'[[],"a","b",1]'),
            ("extra-argument", b'[[],"a","b",true,false]'),
            ("lone-surrogate-input", b'[["\\ud800"],"a","b",true]'),
        ],
        "count_band": [
            ("negative-u64", b"[[-1],0,1]"),
            ("negative-zero-lexeme", b"[[-0],0,1]"),
            ("oversized-u64", b"[[18446744073709551616],0,1]"),
            ("bool-is-not-int", b"[[true],0,1]"),
            ("float-is-not-int", b"[[1.0],0,1]"),
            ("nonstandard-json", b"[[NaN],0,1]"),
            ("wrong-bound-type", b"[[],false,1]"),
        ],
        "toggle_flags": [
            ("wrong-list-member", b"[[0],true]"),
            ("wrong-invert-type", b"[[true],null]"),
        ],
    }
    return common + by_program[name]


def replace_once(text, before, after):
    if text.count(before) != 1:
        raise ValueError(f"expected one mutation site: {before!r}")
    return text.replace(before, after)


def observe(command, directory, data=None, *, mode="-", path=None):
    """Observe the independent process, including its exit/stdout/stderr contract."""
    if mode == "file":
        path = directory / "arguments.json"
        path.write_bytes(data)
        data = None
    argument = str(path) if path is not None else "-"
    environment = dict(os.environ)
    environment.pop("PYTHONPATH", None)
    environment["PATH"] = str(directory)
    process = subprocess.run(
        [*command, argument], input=data, cwd=directory, env=environment,
        capture_output=True, timeout=15,
    )
    if process.returncode == 0:
        if process.stderr or not process.stdout.endswith(b"\n") or process.stdout.count(b"\n") != 1:
            raise ValueError("successful program violated the single JSON-line response contract")
        value = json.loads(process.stdout.decode("utf-8"))
        # Wire form preserves the distinction between int and bool and list order.
        wire(value)
        return {"exit": 0, "value": value}
    if process.returncode != 2 or process.stdout or not process.stderr:
        raise ValueError(f"bad rejection behavior: {process.returncode} {process.stdout!r} {process.stderr!r}")
    # Runtime-specific OS/parser diagnostic wording is not an equivalence claim.
    return {"exit": 2, "diagnostic": True}


def build_targets(directory, rust, target_dir, native, python_reference=None, *, canonical=None):
    raw = rust.encode("utf-8")
    record = construct(raw, source_id="translated_ordered.rs")
    recovered = replay(record, original=raw)
    reverse = rust_to_python(recovered.decode("utf-8"))
    reforward = python_to_rust(reverse)
    if reforward != (rust if canonical is None else canonical):
        raise ValueError("reverse-generated Python did not reproduce canonical Rust")
    python_ir = read_python(python_reference) if python_reference is not None else read_rust(rust)
    rust_ir = read_rust(recovered.decode("utf-8"))
    reverse_ir = read_python(reverse)
    if not semantic_bytes(python_ir) == semantic_bytes(rust_ir) == semantic_bytes(reverse_ir):
        raise ValueError("source readers did not retain the same typed construction")
    semantic = semantic_receipt(python_ir)
    native_semantic = semantic_receipt(rust_ir)
    if semantic_bytes(recover_semantic(semantic)) != semantic_bytes(python_ir):
        raise ValueError("original typed program did not recover from closed geometry")
    if semantic_bytes(recover_semantic(native_semantic)) != semantic_bytes(reverse_ir):
        raise ValueError("native typed program did not recover from closed geometry")
    if semantic != native_semantic:
        raise ValueError("closed semantics did not replay identically across languages")
    directory.mkdir()
    reverse_path = directory / "reverse.py"
    reverse_path.write_text(reverse, encoding="utf-8")
    commands = {"reverse": [sys.executable, "-I", str(reverse_path)]}
    if native:
        project = directory / "native"
        project.mkdir()
        for name in ("Cargo.toml", "Cargo.lock"):
            shutil.copyfile(CARGO_FILES / name, project / name)
        (project / "main.rs").write_bytes(recovered)
        environment = dict(os.environ, CARGO_TARGET_DIR=str(target_dir))
        subprocess.run([os.environ.get("CARGO", "cargo"), "build", "--locked",
                        "--manifest-path", str(project / "Cargo.toml")],
                       check=True, env=environment, stdout=subprocess.DEVNULL)
        executable = target_dir / "debug" / "rust-gonol-scorer"
        if not executable.is_file():
            raise ValueError("native executable was not built")
        commands["native"] = [str(executable)]
    identity = {
        "rust_sha256": sha256(raw).hexdigest(),
        "physical_receipt": record["receipt"],
        "reverse_python_sha256": sha256(reverse.encode("utf-8")).hexdigest(),
        "reforward_matches_rust": reforward == rust,
        "reforward_sha256": sha256(reforward.encode("utf-8")).hexdigest(),
        "recovered_from_geometry": True,
        "semantic_tree_sha256": semantic["tree_sha256"],
        "semantic_closed_receipt": semantic["closed_receipt"],
        "semantic_record_sha256": digest(semantic["closed"]),
    }
    return commands, identity


def refusal_sources():
    """One independent bad program per supported-profile boundary."""
    return {
        "import": "import math\ndef solve(x: int) -> int:\n    return x\n",
        "untyped-parameter": "def solve(x) -> int:\n    return x\n",
        "unsupported-type": "def solve(x: float) -> float:\n    return x\n",
        "missing-annotation": "def solve(x: int) -> int:\n    y = x\n    return y\n",
        "non-ascii-identifier-spelling": "def solve(ℓ: int) -> int:\n    return ℓ\n",
        "ambiguous-empty-list-comparison": "def solve(x: list[int]) -> bool:\n    return x == []\n",
        "negative-literal": "def solve(x: int) -> int:\n    return -1\n",
        "oversized-literal": f"def solve(x: int) -> int:\n    return {MAX_UINT + 1}\n",
        "nonterminal-return": "def solve(x: int) -> int:\n    return x\n    x = 1\n",
        "unbound-read": "def solve(x: int) -> int:\n    return y\n",
        "wrong-return-type": "def solve(x: int) -> bool:\n    return x\n",
        "alias-mutation": "def solve(x: list[str]) -> list[str]:\n    y: list[str] = x\n    y.append(\"extra\")\n    return x\n",
        "return-list-alias": "def solve(x: list[int]) -> list[int]:\n    return x\n",
        "parameter-mutation": "def solve(x: list[int]) -> list[int]:\n    x.append(1)\n    return x\n",
        "iterated-list-mutation": "def solve(x: int) -> list[int]:\n    result: list[int] = [x]\n    for item in result:\n        result.append(item)\n    return result\n",
        "block-leak": "def solve(x: bool) -> int:\n    if x:\n        y: int = 1\n    return y\n",
        "loop-leak": "def solve(x: list[int]) -> int:\n    for y in x:\n        local: int = y\n    return y\n",
        "recursive-arity": "def solve(x: bool) -> bool:\n    return solve()\n",
        "undefined-call": "def solve(x: int) -> int:\n    return absent(x)\n",
        "forward-type": "def first(x: bool) -> int:\n    return later(x)\ndef later(x: int) -> int:\n    return x\n",
        "unsupported-arithmetic": "def solve(x: int) -> int:\n    return x + 1\n",
    }


def assert_refusal(translator, content):
    try:
        translator(content)
    except ValueError as exc:
        if not str(exc):
            raise ValueError("refusal has no diagnostic") from exc
        return str(exc)
    raise ValueError("unsupported source change was admitted")


def all_observations(commands, work, name, source_text):
    reference_path = work / "original.py"
    reference_path.write_text(source_text, encoding="utf-8")
    oracle_path = work / "oracle.py"
    oracle_path.write_text(ORACLE, encoding="utf-8")
    owner = [sys.executable, "-I", str(oracle_path), str(reference_path)]
    gold = goldens(name)
    all_cases = [(key, args) for key, args, _ in gold] + list(matrix(name))
    if len({key for key, _ in all_cases}) != len(all_cases):
        raise ValueError("duplicate case key")
    rows = []
    expected = {}
    for key, args in all_cases:
        raw = wire(args)
        expected[key] = observe(owner, work, raw)
        results = {which: observe(command, work, raw) for which, command in commands.items()}
        if any(wire(result) != wire(expected[key]) for result in results.values()):
            raise ValueError(f"{name}/{key}: behavioral disagreement {results!r} != {expected[key]!r}")
        rows.append([key, expected[key], results])
    files = []
    for key, args, value in gold:
        expected_report = {"exit": 0, "value": value}
        if wire(expected[key]) != wire(expected_report):
            raise ValueError(f"{name}/{key}: CPython disagrees with hand-derived obligation")
        reports = {"owner": observe(owner, work, wire(args), mode="file")}
        reports.update({which: observe(command, work, wire(args), mode="file") for which, command in commands.items()})
        if any(wire(result) != wire(expected_report) for result in reports.values()):
            raise ValueError(f"{name}/{key}: file-mode disagreement")
        files.append([key, reports])
    invalid = []
    for key, data in invalid_inputs(name):
        statuses = {which: observe(command, work, data) for which, command in commands.items()}
        if any(result["exit"] != 2 for result in statuses.values()):
            raise ValueError(f"{name}/{key}: admitted invalid input")
        invalid.append([key, sha256(data).hexdigest(), statuses])
    absent = {which: observe(command, work, path=work / "absent.json")
              for which, command in commands.items()}
    if any(result["exit"] != 2 for result in absent.values()):
        raise ValueError(f"{name}: admitted missing file")
    return expected, {
        "valid_stdin_cases": len(all_cases),
        "valid_file_cases": len(gold),
        "invalid_stdin_cases": len(invalid),
        "invalid_file_cases": 1,
        "goldens": [key for key, _, _ in gold],
        "input_sha256": digest(all_cases),
        "valid_observations_sha256": digest(rows),
        "file_observations_sha256": digest(files),
        "invalid_input_sha256": digest([case[:2] for case in invalid]),
        "invalid_observations_sha256": digest(invalid),
        "missing_file_observations_sha256": digest(absent),
    }


def mutation_results(work, target_dir, name, original, baseline_rust, expected, native):
    changed_python = replace_once(original, *PYTHON_EDITS[name])
    oracle_path = work / "mutant_original.py"
    oracle_path.write_text(changed_python, encoding="utf-8")
    runner = work / "mutant_oracle.py"
    runner.write_text(ORACLE, encoding="utf-8")
    owner = [sys.executable, "-I", str(runner), str(oracle_path)]
    changed = {}
    for origin in ("python", "rust"):
        rust = (python_to_rust(changed_python) if origin == "python"
                else replace_once(baseline_rust, *RUST_EDITS[name]))
        directory = work / ("mutant-" + origin)
        commands, identity = build_targets(directory, rust, target_dir, native, changed_python)
        observations, witnesses = [], []
        for key, args, _ in goldens(name):
            reference = observe(owner, directory, wire(args))
            reports = {which: observe(command, directory, wire(args)) for which, command in commands.items()}
            if any(wire(result) != wire(reference) for result in reports.values()):
                raise ValueError(f"{name}/{origin}/{key}: altered semantics did not transfer")
            if wire(reference) != wire(expected[key]):
                witnesses.append(key)
            observations.append([key, reference, reports])
        if not witnesses:
            raise ValueError(f"{name}/{origin}: seeded defect survived all goldens")
        changed[origin] = {
            **identity,
            "counterpart_source_sha256": sha256(changed_python.encode("utf-8")).hexdigest(),
            "detected": witnesses,
            "observation_sha256": digest(observations),
        }
    return changed


def semantic_corruptions(record):
    """Keep the exact participants but falsify the tree hash or their order."""
    wrong_hash = deepcopy(record)
    wrong_hash["tree_sha256"] = "0" * 64
    wrong_order = deepcopy(record)
    graph = wrong_order["closed"]["graph"]
    node = next(node for node in graph["nodes"] if node["receipt"] == graph["root"])
    participants = node["construction"]["participants"]
    participants[1], participants[2] = participants[2], participants[1]
    return {"tree-digest": wrong_hash, "geometry-order": wrong_order}


def rust_origin_source():
    """A separately authored function, with noncanonical Rust spacing."""
    return (FIXTURES / "count_flags.rs").read_text(encoding="utf-8")


def rust_origin_cases():
    return [
        ("empty", [[], True], 0),
        ("false-repeats", [[False, True, False], False], 2),
        ("all-true", [[True, True], True], 2),
        ("none-true", [[False], True], 0),
    ]


def qualify_rust_origin(directory, target_dir, native):
    original = rust_origin_source()
    canonical = python_to_rust(rust_to_python(original))
    _, marker, adapter = canonical.partition(_RS_MARKER)
    if not marker:
        raise ValueError("canonical Rust lacks its generated ABI")
    executable_source = original + marker + adapter
    if executable_source == canonical:
        raise ValueError("Rust source fixture was unexpectedly canonical")
    commands, identity = build_targets(directory, executable_source, target_dir, native,
                                       canonical=canonical)
    rows = []
    for key, args, value in rust_origin_cases():
        expected = {"exit": 0, "value": value}
        results = {which: observe(command, directory, wire(args))
                   for which, command in commands.items()}
        if not all(wire(result) == wire(expected) for result in results.values()):
            raise ValueError(f"Rust-origin fixture disagrees with hand-derived {key}")
        rows.append([key, expected, results])
    return {
        **identity,
        "original_rust_source_sha256": sha256(original.encode("utf-8")).hexdigest(),
        "noncanonical_source_preserved": True,
        "hand_derived_stdin_cases": len(rows),
        "input_sha256": digest(rust_origin_cases()),
        "observations_sha256": digest(rows),
    }


def qualify(*, native=True):
    """Return only observed qualification results; a disagreement raises."""
    results, refusals = {}, {}
    with TemporaryDirectory(prefix="ordered-program-") as tmp:
        root = Path(tmp)
        for name in PROGRAMS:
            original = source(name)
            rust = python_to_rust(original)
            directory = root / name
            commands, identity = build_targets(directory, rust, root / "target", native, original)
            expected, observed = all_observations(commands, directory, name, original)
            results[name] = {
                "source_sha256": sha256(original.encode("utf-8")).hexdigest(),
                **identity, **observed,
            }
            if name in PYTHON_EDITS:
                results[name]["seeded_defects"] = mutation_results(
                    directory, root / "target", name, original, rust, expected, native,
                )
        rust_origin = qualify_rust_origin(root / "rust-origin", root / "target", native)
        semantic_controls = semantic_corruptions(semantic_receipt(read_python(source("route_labels"))))
        geometry_refusals = {key: assert_refusal(recover_semantic, record)
                             for key, record in semantic_controls.items()}
        for key, bad in refusal_sources().items():
            refusals[key] = assert_refusal(python_to_rust, bad)
        rust = python_to_rust(source("route_labels"))
        reverse = rust_to_python(rust)
        refusals["python-adapter-mutation"] = assert_refusal(
            python_to_rust, replace_once(reverse, "_builtins.SystemExit(2)", "_builtins.SystemExit(3)"),
        )
        refusals["rust-adapter-mutation"] = assert_refusal(
            rust_to_python, replace_once(rust, "std::process::exit(2)", "std::process::exit(3)"),
        )
        refusals["rust-trailing-source"] = assert_refusal(rust_to_python, rust + "\nfn extra() {}\n")
        refusals["rust-unsupported-op"] = assert_refusal(
            rust_to_python, replace_once(rust, *("(value.clone() == first.clone())",
                                                "(value.clone() + first.clone())")),
        )
    receipt = {
        "profile": "rust-gonol.ordered-program-differential/1",
        "state": "SURVIVED" if native else "UNRESOLVED_NATIVE",
        "native_observed": native,
        "python_version": sys.version.split()[0],
        "dependencies": {name: sha256((CARGO_FILES / name).read_bytes()).hexdigest()
                         for name in ("Cargo.toml", "Cargo.lock")},
        "programs": results,
        "independently_authored_rust": rust_origin,
        "semantic_corruption_refusals": geometry_refusals,
        "explicit_source_refusals": refusals,
        "disagreements": [],
    }
    if native:
        receipt["rustc"] = subprocess.check_output([os.environ.get("RUSTC", "rustc"), "--version"], text=True).strip()
        receipt["cargo"] = subprocess.check_output([os.environ.get("CARGO", "cargo"), "--version"], text=True).strip()
    return receipt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--python-only", action="store_true", help="Mark native execution unresolved; run Python reverse and replay only")
    args = parser.parse_args()
    print(json.dumps(qualify(native=not args.python_only), ensure_ascii=True, indent=2, sort_keys=True))
# ratios: loc_comments=322:103 imports_exports=14:18 calls_definitions=152:18

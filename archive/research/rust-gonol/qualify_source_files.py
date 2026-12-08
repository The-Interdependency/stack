# ratios: loc_comments=283:30 imports_exports=12:11 calls_definitions=138:14
"""Qualify source files through the public translator and ordinary language tools.

python qualify_source_files.py /path/to/pinned/identify_rules.py [--cpp-checkout STACK_AT_PIN] [--build-dir NEW_DIRECTORY]
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from qualify_decision import OWNER_REVISION, PYTHON_HASH, pinned_bytes
from qualify_program import CARGO_FILES, STATUS, agrees, golden_studies, observe, replace_once, wire


ROOT = Path(__file__).resolve().parent
FIXTURES = ROOT / "fixtures" / "source_files"
CPP_PRODUCER = {
    "repository": "The-Interdependency/stack", "commit": "21a07cafac50483d04be9d301d20277a3b94d521",
    "path": "research/cpp-gonol/cpp_gonol/ordered.py",
    "sha256": "8b86b2a859b298f7c12fcf8a0d4d7489f5ad56a9904ede4705b143b7908cd6cb",
}
# The table independently specifies answers for Python <, Python <=, Rust >= and Rust >.
MAX_U64 = (1 << 64) - 1
CASES = (
    ("empty", 3, [], (0, 0, 0, 0)),
    ("threshold", 3, [3], (0, 1, 1, 0)),
    ("mixed", 3, [7, 2, 3, 5, 0, 3], (2, 4, 4, 2)),
    ("zero", 0, [0, 1, 0], (0, 2, 3, 1)),
    ("word-limit", MAX_U64, [MAX_U64 - 1, MAX_U64], (1, 2, 1, 0)),
)
MODULES = (
    ("shortfalls.py", "count_shortfalls", "reading < target", "reading <= target"),
    ("quorum.rs", "count_at_or_above", ">= minimum.clone()", "> minimum.clone()"),
)


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


class FileForge:
    def __init__(self, cpp_checkout):
        checkout = (cpp_checkout or ROOT.parents[1]).resolve()
        path = checkout / CPP_PRODUCER["path"]
        pin = CPP_PRODUCER["commit"]
        hint = f"pass --cpp-checkout pointing to a Stack checkout of {pin}"
        require(path.is_file() and sha256(path.read_bytes()).hexdigest() == CPP_PRODUCER["sha256"],
                f"C++ codec differs from the pinned bytes; {hint}")
        if cpp_checkout is not None:
            revision = subprocess.run(["git", "-C", str(checkout), "rev-parse", "--verify", "HEAD"],
                                      capture_output=True, text=True)
            require(revision.returncode == 0 and revision.stdout.strip() == pin, f"incorrect C++ producer commit; {hint}")
        self.environment = os.environ.copy()
        dependencies = [str(Path(value).resolve()) for value in os.environ.get("PYTHONPATH", "").split(os.pathsep) if value]
        self.environment["PYTHONPATH"] = os.pathsep.join([str(ROOT), str(path.parents[1]), *dependencies])
        # Verify module resolution under the same interpreter and import path as every subsequent CLI call.
        probe = subprocess.check_output([sys.executable, "-P", "-c",
                                         "import cpp_gonol.ordered as codec; print(codec.__file__)"],
                                        env=self.environment, text=True)
        require(Path(probe.strip()).resolve() == path.resolve(), "forge imported a different C++ codec")

    def run(self, *args, cwd=None):
        return subprocess.run([sys.executable, "-P", "-m", "rust_gonol", *args],
                              capture_output=True, cwd=cwd, env=self.environment, timeout=180)

    def translate(self, source, target):
        proc = self.run("translate", source, target)
        require(proc.returncode == 0, f"could not translate {source.name}: {proc.stderr.decode()}")
        root = proc.stdout.decode("ascii").strip()
        require(re.fullmatch("[a-f0-9]{64}", root) and target.is_file(), "missing file or semantic receipt")
        return root


def round_trip(forge, directory, name, source, *, target_stem="program"):
    suffix = Path(name).suffix
    other = ".rs" if suffix == ".py" else ".py"
    paths = [directory / "original" / name, directory / "translated" / (target_stem + other),
             directory / "recovered" / (target_stem + suffix)]
    for path in paths:
        path.parent.mkdir(parents=True)
    paths[0].write_bytes(source)
    root = forge.translate(paths[0], paths[1])
    require(forge.translate(paths[1], paths[2]) == root, "directions have different semantic roots")
    return paths, {"closed_receipt": root, "files": {
        str(path.relative_to(directory)): sha256(path.read_bytes()).hexdigest() for path in paths}}


def detached_witness(forge, example, name, profile, baseline, temporary):
    origin = example / "original" / name
    source_language, target_language, extension = ("python", "rust", ".rs") if origin.suffix == ".py" else ("rust", "python", ".py")
    graph_path = example / "semantic.json"
    closed = forge.run("close-native", profile, source_language, origin, graph_path)
    root = baseline["closed_receipt"].encode()
    require(closed.returncode == 0 and closed.stdout.strip() == root, "file and saved graph differ")
    # Run emit-native in a fresh directory whose only input is the saved graph.
    stage = temporary / ("detached-" + example.name)
    stage.mkdir()
    graph = stage / "semantic.json"
    shutil.copyfile(graph_path, graph)
    output = stage / ("emitted" + extension)
    emitted = forge.run("emit-native", target_language, graph.name, output.name, cwd=stage)
    stem = "main" if profile == "scorer" else "program"
    artifact = example / "translated" / (stem + extension)
    require(emitted.returncode == 0 and emitted.stdout.strip() == root
            and output.read_bytes() == artifact.read_bytes(), "detached graph emission differs from file translation")
    record = json.loads(graph.read_bytes())
    record["closed"]["graph"]["nodes"][0]["construction"]["radius"] = [1, 2]
    graph.write_bytes(wire(record))
    bad = stage / ("corrupt" + extension)
    refusal = forge.run("emit-native", target_language, graph.name, bad.name, cwd=stage)
    reason = "CONSTRUCTION_RECEIPT_MISMATCH"
    require(refusal.returncode != 0 and not refusal.stdout and reason.encode() in refusal.stderr
            and not bad.exists(), "damaged geometric construction emitted a target")
    return {"saved_graph_sha256": sha256(graph_path.read_bytes()).hexdigest(), "matched_file_bytes": True,
            "damaged_node_radius": [1, 2], "damaged_graph_refusal": reason}


def named_runner(path, symbol):
    if path.suffix == ".cpp":
        driver = path.with_name("run.cpp")
        driver.write_text(
            f'#include "{path.name}"\n#include <iostream>\n#include <string>\n\n'
            "int main(int argc, char** argv) {\n"
            "    if (argc < 2) return 2;\n"
            "    const std::uint64_t threshold = std::stoull(argv[1]);\n"
            "    std::vector<std::uint64_t> values;\n"
            "    for (int i = 2; i < argc; ++i) values.push_back(std::stoull(argv[i]));\n"
            f'    std::cout << ordered_functions::{symbol}(values, threshold) << "\\n";\n}}\n', encoding="utf-8")
        binary = path.with_name("run")
        subprocess.run([os.environ.get("CXX", "c++"), "-std=c++23", "-pedantic-errors", str(driver),
                        "-o", str(binary)], check=True)
        return [str(binary)]
    if path.suffix == ".py":
        driver = path.with_name("run.py")
        driver.write_text(
            "import runpy\nimport sys\nfrom pathlib import Path\n\n"
            f"entry = runpy.run_path(str(Path(__file__).with_name({path.name!r})))[{symbol!r}]\n"
            "print(entry([int(value) for value in sys.argv[2:]], int(sys.argv[1])))\n",
            encoding="utf-8")
        return [sys.executable, "-I", str(driver)]
    driver = path.with_name("run.rs")
    driver.write_text(
        f'include!("{path.name}");\n\nfn main() {{\n'
        "    let mut args = std::env::args().skip(1).map(|arg| arg.parse::<usize>().unwrap());\n"
        '    let threshold = args.next().expect("expected a threshold");\n'
        f'    println!("{{}}", {symbol}(args.collect(), threshold));\n}}\n', encoding="utf-8")
    binary = path.with_name("run")
    subprocess.run([os.environ.get("RUSTC", "rustc"), "--edition=2021", "-Awarnings", "-C", "strip=symbols",
                    str(driver), "-o", str(binary)], check=True)
    return [str(binary)]


def module_cases(forge, directory, name, source, symbol, column):
    paths, result = round_trip(forge, directory, name, source)
    cpp = directory / "cpp" / "program.cpp"
    cpp.parent.mkdir()
    restored = directory / "cpp_recovered" / ("program" + paths[0].suffix)
    restored.parent.mkdir()
    root = result["closed_receipt"]
    require(forge.translate(paths[0], cpp) == root and forge.translate(cpp, restored) == root,
            "C++ source round trip changed the semantic root")
    for path in (cpp, restored):
        paths.append(path)
        result["files"][str(path.relative_to(directory))] = sha256(path.read_bytes()).hexdigest()
    runners = [named_runner(path, symbol) for path in paths]
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    env["PATH"] = str(directory)
    observations = {}
    cpp_transcript = []
    for label, threshold, values, answers in CASES:
        args = list(map(str, (threshold, *values)))
        for path, runner in zip(paths, runners, strict=True):
            proc = subprocess.run([*runner, *args], capture_output=True, cwd=path.parent, env=env, timeout=15)
            require((proc.returncode, proc.stdout, proc.stderr) == (0, f"{answers[column]}\n".encode(), b""),
                    f"{path.parent.name}/{path.name} failed {label}: {proc.stdout!r} {proc.stderr!r}")
            if path == cpp:
                cpp_transcript.append([label, proc.returncode, proc.stdout.decode("ascii"), proc.stderr.decode("ascii")])
        observations[label] = answers[column]
    return dict(result, outputs=observations, cpp_executable={
        "path": "cpp/run", "driver": "cpp/run.cpp", "dialect": "C++23",
        "driver_sha256": sha256(cpp.with_name("run.cpp").read_bytes()).hexdigest(),
        "case_exit_stdout_stderr_sha256": sha256(wire(cpp_transcript)).hexdigest()})


def scorer_runner(path, cache):
    if path.suffix == ".py":
        return [sys.executable, "-I", str(path)]
    for name in ("Cargo.toml", "Cargo.lock"):
        shutil.copyfile(CARGO_FILES / name, path.with_name(name))
    require(path.name == "main.rs", "scorer Cargo manifest requires main.rs")
    # Projects share a package name. Give each an empty target directory so no
    # prior native binary can satisfy a rebuild of a different source file.
    build = cache / path.parent.relative_to(cache.parent)
    subprocess.run([os.environ.get("CARGO", "cargo"), "build", "--locked", "--release", "--manifest-path",
                    str(path.with_name("Cargo.toml"))], env=dict(os.environ, CARGO_TARGET_DIR=str(build)), check=True)
    binary = path.with_name("scorer")
    shutil.copy2(build / "release" / "rust-gonol-scorer", binary)
    return [str(binary)]


def scorer_cases(forge, directory, name, source, goldens, cache, *, file_witness=False):
    paths, result = round_trip(forge, directory, name, source, target_stem="main")
    runners = [scorer_runner(path, cache) for path in paths]
    observations = {}
    for label, data, report in goldens:
        raw = wire(data)
        expected = {"exit": STATUS[report["status"]], "report": report, "stderr": ""}
        modes = (False, True) if file_witness and label == "repeated-identical" else (False,)
        for file_mode in modes:
            for path, runner in zip(paths, runners, strict=True):
                actual = observe(runner, path.parent, raw, file=file_mode)
                require(agrees(expected, actual), f"wrong complete scorer result for {label}: {actual!r}")
        observations[label] = sha256(wire(expected)).hexdigest()
    return paths[1], dict(result, full_observation_sha256=observations)


def refusal_witnesses(forge, directory):
    witnesses = {}
    for name, text, suffix, language in (
            ("dynamic.py", "def evaluate(text: str) -> int:\n    return eval(text)\n", ".rs", "python"),
            ("interior.rs", "fn size(v: Vec<usize>) -> usize { return v.capacity(); }\n", ".py", "rust"),
            ("capacity.cpp", "#include <cstdint>\n#include <vector>\nnamespace ordered_functions {\n"
             "std::uint64_t size(std::vector<std::uint64_t> v) { return v.capacity(); }\n}\n", ".rs", "cpp")):
        origin, target = directory / name, directory / (Path(name).stem + "-refused" + suffix)
        origin.write_text(text, encoding="utf-8")
        proc = forge.run("translate", origin, target)
        diagnostic = f"no admitted {language} source profile"
        require(proc.returncode != 0 and diagnostic.encode() in proc.stderr
                and not proc.stdout and not target.exists(), f"{name} did not fail closed")
        witnesses[name] = {"exit": proc.returncode, "diagnostic": diagnostic, "output_created": False}
    return witnesses


def qualification(reference, examples, temporary, cpp_checkout=None):
    forge = FileForge(cpp_checkout)
    owner = pinned_bytes(reference, PYTHON_HASH)
    receipt = {"schema": "uchc-source-files/2", "cpp_ordered_codec": CPP_PRODUCER, "owner": {
        "repository": "The-Interdependency/skill-lib", "commit": OWNER_REVISION,
        "path": "action-calibration/scripts/identify_rules.py", "sha256": PYTHON_HASH},
        "named_module_inputs": {label: [threshold, *values] for label, threshold, values, _ in CASES}}
    named = {}
    for idx, (name, symbol, old, new) in enumerate(MODULES):
        src = (FIXTURES / name).read_bytes()
        key = Path(name).stem
        base = module_cases(forge, examples / key, name, src, symbol, idx * 2)
        edit = replace_once(src.decode(), old, new).encode()
        mutant = module_cases(forge, temporary / key, name, edit, symbol, idx * 2 + 1)
        require(base["closed_receipt"] != mutant["closed_receipt"], "comparison edit did not move the root")
        require(base["outputs"] != mutant["outputs"], "comparison edit was not detected")
        base["detached_recovery"] = detached_witness(forge, examples / key, name, "ordered", base, temporary)
        named[key] = {"entry": symbol, "baseline": base, "source_edit": [old, new], "mutant": mutant}
    receipt["named_modules"] = named

    goldens = list(golden_studies())
    _, data, original = next(row for row in goldens if row[0] == "identified")
    repeated = dict(data, cases=[data["cases"][0], *data["cases"]])
    goldens.append(("repeated-identical", repeated, dict(original, discovery_observations=2)))
    cache = temporary / "cargo-target"
    native_path, baseline = scorer_cases(forge, examples / "scorer", "identify_rules.py", owner, goldens, cache,
                                         file_witness=True)
    baseline["detached_recovery"] = detached_witness(forge, examples / "scorer", "identify_rules.py", "scorer", baseline, temporary)
    (examples / "scorer" / "repeated.json").write_bytes(wire(repeated) + b"\n")
    edits = (("python", "identify_rules.py", owner.decode(), "repeated-identical", "discovery_observations",
              '"discovery_observations": len(all_discovery)', '"discovery_observations": len(discovery)', 1),
             ("rust", "main.rs", native_path.read_text(encoding="utf-8"), "ordered-repeats", "discovery_signatures",
              '"discovery_signatures": signatures.len()', '"discovery_signatures": validation.len()', 3))
    seeded = {}
    roots = {baseline["closed_receipt"]}
    for lang, name, text, witness, field, before, after, changed in edits:
        label, data, report = next(row for row in goldens if row[0] == witness)
        require(changed != report[field], "scorer mutation has no expected effect")
        edited = replace_once(text, before, after).encode()
        _, result = scorer_cases(forge, temporary / lang, name, edited, [(label, data, dict(report, **{field: changed}))], cache)
        require(result["closed_receipt"] not in roots, "distinct scorer edits recovered the same semantic root")
        roots.add(result["closed_receipt"])
        seeded[lang] = dict(result, witness=witness, field=field, original=report[field], changed=changed,
                            source_edit=[before, after])
    receipt["scorer"] = {"baseline": baseline, "seeded_defects": seeded,
                         "repeated_study_file_and_stdin": True}
    receipt["refusals"] = refusal_witnesses(forge, temporary)
    return receipt


README = """# Translated source files

Each example has `original`, `translated` and `recovered` directories. Both named examples
also have `cpp` and `cpp_recovered` directories. All runners received the same inputs as
their original and had to produce the independently specified outputs.
Commands below assume a 64-bit Unix host and the working directory of this README.

```sh
python3 -I shortfalls/original/run.py 3 7 2 3 5 0 3
rustc --edition=2021 shortfalls/translated/run.rs -o /tmp/shortfalls
/tmp/shortfalls 3 7 2 3 5 0 3
rustc --edition=2021 quorum/original/run.rs -o /tmp/quorum
/tmp/quorum 3 7 2 3 5 0 3
python3 -I quorum/translated/run.py 3 7 2 3 5 0 3
c++ -std=c++23 -pedantic-errors shortfalls/cpp/run.cpp -o /tmp/shortfalls-cpp
/tmp/shortfalls-cpp 3 7 2 3 5 0 3
c++ -std=c++23 -pedantic-errors quorum/cpp/run.cpp -o /tmp/quorum-cpp
/tmp/quorum-cpp 3 7 2 3 5 0 3
cargo build --release --locked --manifest-path scorer/translated/Cargo.toml
scorer/translated/target/release/rust-gonol-scorer scorer/repeated.json
python3 -I scorer/recovered/main.py scorer/repeated.json
```

The named function files use small, separate argument drivers, `run.py`, `run.rs` and `run.cpp`.
Their first argument is the threshold. Subsequent arguments are the values to count.
Each argument must be a decimal integer from 0 through 18446744073709551615.
The complete scorer accepts a study filename or `-` for stdin. In all three
scorer directories `study.json` contains the same repeated-observation witness.
`scorer/translated/scorer` and the native named drivers are prebuilt for the qualification host.

The scorer source belongs to The-Interdependency/skill-lib, revision
`32aea61b19aca6c432ac0aa9ff3d5951b1b0eadf`, path
`action-calibration/scripts/identify_rules.py` (MPL-2.0).
Each `semantic.json` is the source-free graph verified by a separate emission run.
See `source-files.json` for source digests, semantic roots and observed defect witnesses.
"""


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("reference", type=Path, help="exact skill-lib identify_rules.py")
    cli.add_argument("--cpp-checkout", type=Path, help="Stack checkout at the C++ ordered codec producer commit")
    cli.add_argument("--build-dir", type=Path, help="retain runnable examples in a new directory")
    args = cli.parse_args()
    with TemporaryDirectory(prefix="uchc-source-files-") as work:
        temp = Path(work)
        examples = temp / "examples"
        if args.build_dir and args.build_dir.exists():
            cli.error("--build-dir already exists")
        receipt = qualification(args.reference, examples, temp, args.cpp_checkout)
        evidence = json.dumps(receipt, indent=2, ensure_ascii=True) + "\n"
        if args.build_dir:
            (examples / "README.md").write_text(README, encoding="utf-8")
            (examples / "source-files.json").write_text(evidence, encoding="utf-8")
            shutil.copyfile(ROOT.parents[1] / "LICENSE", examples / "LICENSE")
            shutil.copytree(examples, args.build_dir)
        sys.stdout.write(evidence)


if __name__ == "__main__":
    main()
# ratios: loc_comments=283:30 imports_exports=12:11 calls_definitions=138:14

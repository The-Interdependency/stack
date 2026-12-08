# ratios: loc_comments=93:230 imports_exports=13:15 calls_definitions=129:15
"""Build and compare fixed native witnesses of the shared UCHC semantic construction.

Usage: python qualify_native.py [--build-dir NEW_DIRECTORY]
The optional directory retains the standalone programs, their complete build
sources, and compiler commands. Every program takes ASCII decimal argv; no
language adapter serializes inputs on behalf of another implementation.
"""
import argparse
from hashlib import sha256
from itertools import product
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from rust_gonol import native_record, ordered_ir
from rust_gonol.native_program import close, emit

HERE = Path(__file__).resolve().parent
SOURCES = {
    "record": HERE.parent / "c-gonol/fixtures/native_record/within.c",
    "ordered": HERE.parent / "cpp-gonol/fixtures/ordered/select_values.cpp",
}
LANGUAGES = {"record": ("c", "cpp", "python", "rust"),
             "ordered": ("cpp", "python", "rust")}
GEOMETRY = {"record": native_record, "ordered": ordered_ir}
MAX = 2**64 - 1

# The decoding code belongs only to these two fixture entry points. It knows
# their input and output types but contains no implementation of either solve.
C_WORD = """
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <inttypes.h>

static uint64_t word(const char *s) {
    if (!*s || (*s == '0' && s[1])) exit(2);
    uint64_t value = 0;
    for (; *s; ++s) {
        if (*s < '0' || *s > '9') exit(2);
        unsigned digit = (unsigned)(*s - '0');
        if (value > (UINT64_MAX - digit) / 10) exit(2);
        value = value * 10 + digit;
    }
    return value;
}
"""
C_RECORD = """
int main(int argc, char **argv) {
    if (argc != 5) return 2;
    uint64_t low = word(argv[1]), high = word(argv[2]), enabled = word(argv[3]);
    if (enabled > 1) return 2;
    struct Reading reading = {low, high, enabled == 1};
    printf("%d\\n", (int)solve(reading, word(argv[4])));
    return 0;
}
"""
CPP_ORDERED = """
int main(int argc, char **argv) {
    if (argc < 3) return 2;
    auto minimum = word(argv[1]);
    auto enabled = word(argv[2]);
    if (enabled > 1) return 2;
    std::vector<std::uint64_t> values;
    for (int i = 3; i < argc; ++i) values.push_back(word(argv[i]));
    auto result = solve(values, minimum, enabled == 1);
    putchar('[');
    for (std::size_t i = 0; i < result.size(); ++i) {
        if (i) putchar(',');
        printf("%" PRIu64, result[i]);
    }
    puts("]");
}
"""
RUST_WORD = """
fn fixture_words() -> Vec<u64> {
    std::env::args_os().skip(1).map(|arg| {
        let text = arg.to_str().unwrap_or_else(|| std::process::exit(2));
        if text.is_empty() || (text.len() > 1 && text.starts_with('0')) ||
                !text.bytes().all(|byte| byte.is_ascii_digit()) {
            std::process::exit(2);
        }
        text.parse::<u64>().unwrap_or_else(|_| std::process::exit(2))
    }).collect()
}
"""
RUST_RECORD = """
fn main() {
    let words = fixture_words();
    if words.len() != 4 || words[2] > 1 { std::process::exit(2); }
    let reading = Reading { low: words[0], high: words[1], enabled: words[2] == 1 };
    println!("{}", u8::from(solve(reading, words[3])));
}
"""
RUST_ORDERED = """
fn main() {
    let words = fixture_words();
    if words.len() < 2 || words[1] > 1 { std::process::exit(2); }
    let values = words[2..].iter().map(|&n| n as usize).collect();
    let result = solve(values, words[0] as usize, words[1] == 1);
    let text: Vec<_> = result.iter().map(|n| n.to_string()).collect();
    println!("[{}]", text.join(","));
}
"""
PYTHON_WORD = """
import sys
import json

def fixture_word(text):
    if (not text.isascii() or not text.isdecimal() or len(text) > 20
        or (len(text) > 1 and text.startswith("0")) or int(text) >= 2**64):
        raise SystemExit(2)
    return int(text)

words = [fixture_word(arg) for arg in sys.argv[1:]]
"""
PYTHON_RECORD = """
if len(words) != 4 or words[2] > 1:
    raise SystemExit(2)
print(int(solve(Reading(words[0], words[1], bool(words[2])), words[3])))
"""
PYTHON_ORDERED = """
if len(words) < 2 or words[1] > 1:
    raise SystemExit(2)
print(json.dumps(solve(words[2:], words[0], bool(words[1])), separators=(",", ":")))
"""
DRIVERS = {
    ("record", "c"): C_WORD + C_RECORD, ("record", "cpp"): C_WORD + C_RECORD,
    ("record", "python"): PYTHON_WORD + PYTHON_RECORD, ("record", "rust"): RUST_WORD + RUST_RECORD,
    ("ordered", "cpp"): C_WORD + CPP_ORDERED, ("ordered", "rust"): RUST_WORD + RUST_ORDERED,
    ("ordered", "python"): PYTHON_WORD + PYTHON_ORDERED,
}
SUFFIX = {"c": ".c", "cpp": ".cpp", "rust": ".rs", "python": ".py"}
COMPILERS = {"c": ("CC", "cc", "-std=c17"), "cpp": ("CXX", "c++", "-std=c++23"),
             "rust": ("RUSTC", "rustc", "--edition=2021")}


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode("ascii")).hexdigest()


def source_hash(value):
    return sha256(value.encode("utf-8")).hexdigest()


def record_cases():
    # Hand-derived boundary cases. Fields and arguments retain distinct roles.
    yield "closed-lower", [3, 5, 1, 3], 1
    yield "open-upper", [3, 5, 1, 5], 0
    yield "disabled-interior", [3, 5, 0, 4], 0
    yield "reversed", [5, 3, 1, 4], 0
    yield "zero-width", [0, 0, 1, 0], 0
    yield "one-below-u64-max", [MAX - 1, MAX, 1, MAX - 1], 1
    yield "u64-max", [MAX - 1, MAX, 1, MAX], 0
    for i, (low, high, enabled, probe) in enumerate(product((0, 2, MAX), (1, 2, MAX), (0, 1), (0, 1, 2, MAX))):
        yield f"grid-{i}", [low, high, enabled, probe], int(bool(enabled) and low <= probe < high)


def ordered_cases():
    yield "empty", [0, 1], []
    yield "order-and-multiplicity", [3, 1, 6, 1, 3, 6, 2, 4], [6, 3, 6, 4]
    yield "disabled", [0, 0, 1, 0, 1], []
    yield "matches-at-max", [MAX, 1, MAX, MAX - 1, MAX], [MAX, MAX]
    yield "none", [MAX, 1, 0, 1], []
    for i, (seq, minimum, enabled) in enumerate(product(((), (0,), (2, 1, 2, MAX)), (0, 1, 2, MAX), (0, 1))):
        yield f"grid-{i}", [minimum, enabled, *seq], [n for n in seq if enabled and n >= minimum]


def invalid_cases(profile):
    good = ["1", "9", "1", "5"] if profile == "record" else ["1", "1", "9"]
    for key, bad in (("negative", "-1"), ("overflow", str(MAX + 1)), ("leading-zero", "01"),
                     ("sign", "+1"), ("empty", ""), ("trailing-junk", "3x"), ("space", " 3")):
        yield key, [bad, *good[1:]]
    flag = 2 if profile == "record" else 1
    yield "boolean", [*good[:flag], "2", *good[flag + 1:]]
    yield "missing", good[:1]
    if profile == "record":
        yield "extra", [*good, "0"]


def build(directory, profile, language, module):
    directory.mkdir()
    source = module + "\n" + DRIVERS[profile, language]
    file = directory / ("solve" + SUFFIX[language])
    file.write_text(source, encoding="utf-8")
    identity = {"module_sha256": source_hash(module), "executable_source_sha256": source_hash(source)}
    if language == "python":
        identity["run"] = ["python3", "-I", file.name]
        return [sys.executable, "-I", str(file)], identity
    env_name, default, standard = COMPILERS[language]
    compiler = os.environ.get(env_name, default)
    flags = ["-pedantic-errors"] if language in ("c", "cpp") else []
    command = [compiler, standard, *flags, file.name, "-o", "solve"]
    subprocess.run(command, cwd=directory, check=True)
    identity["build"] = [default, *command[1:]]
    identity["run"] = ["./solve"]
    return [str(directory / "solve")], identity


def expect_refusal(operation, value):
    try:
        operation(value)
    except ValueError as exc:
        if not str(exc):
            raise RuntimeError("empty refusal reason") from exc
        return str(exc)
    raise RuntimeError("invalid candidate was admitted")


def replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"fixture has no unique mutation site for {old!r}")
    return source.replace(old, new, 1)


def recover(profile, source):
    geometry = GEOMETRY[profile]
    graph = close(source, source_language=LANGUAGES[profile][0], profile=profile)
    # A JSON-only boundary excludes live parser objects or an IR side channel.
    saved = json.dumps(graph, sort_keys=True, separators=(",", ":"))
    recovered = geometry.recover_semantic(json.loads(saved))
    if sha256(geometry.semantic_bytes(recovered)).hexdigest() != graph["tree_sha256"]:
        raise ValueError("geometry-only replay changed the typed module")
    return {"tree_sha256": graph["tree_sha256"], "closed_receipt": graph["closed_receipt"],
            "graph_sha256": source_hash(saved)}, graph


def build_suite(directory, profile, source, graph):
    directory.mkdir()
    origin = LANGUAGES[profile][0]
    graph_path = directory / "semantic.json"
    graph_path.write_text(json.dumps(graph, sort_keys=True, separators=(",", ":")), encoding="ascii")
    detached = json.loads(graph_path.read_bytes())
    targets = {"original-" + origin: (origin, source)}
    for language in LANGUAGES[profile]:
        module = emit(detached, target_language=language)
        reclosed = close(module, source_language=language, profile=profile)
        if reclosed != detached:
            raise ValueError(f"{language} source failed to reclose to the common graph")
        targets[language] = (language, module)
    commands, builds = {}, {}
    for key, (language, module) in targets.items():
        commands[key], builds[key] = build(directory / key, profile, language, module)
    return commands, builds


def observe(commands, case, argv, expected, status=0):
    wanted_stdout = "" if status else json.dumps(expected, separators=(",", ":")) + "\n"
    results = {}
    for key, command in commands.items():
        run = subprocess.run([*command, *argv], capture_output=True)
        if run.returncode != status or run.stdout != wanted_stdout.encode("ascii"):
            raise ValueError(f"{key}/{case} argv={argv!r} observed {run.returncode} "
                             f"{run.stdout!r} {run.stderr!r}, expected {status} {wanted_stdout!r}")
        results[key] = [run.returncode, run.stdout.decode("ascii")]
    return results


EDITS = {
    "record": ("probe < reading.high", "probe <= reading.high", "open-upper", 1),
    "ordered": ("value >= minimum", "value > minimum", "order-and-multiplicity", [6, 6, 4]),
}


TARGET_EDITS = {
    "record": ("rust", "reading.low <= probe", "reading.high <= probe", "closed-lower", 0),
    "ordered": ("python", "selected.append(value)", "selected.append(minimum)",
                "order-and-multiplicity", [3, 3, 3, 3]),
}


def target_defect(directory, profile, graph, valid):
    language, old, new, witness, altered = TARGET_EDITS[profile]
    baseline = emit(graph, target_language=language)
    mutant = replace_once(baseline, old, new)
    cmd, build_info = build(directory, profile, language, mutant)
    _, argv, expected, peers = next(row for row in valid if row[0] == witness)
    if expected == altered:
        raise ValueError("target-only mutation has no distinguishing output")
    observed = observe({language: cmd}, witness, argv, altered)
    return {"target": language, "from": old, "to": new, "case": witness, "argv": argv,
            "expected": expected, "baseline_observations": peers, "observed_mutant": observed,
            "baseline_module_sha256": source_hash(baseline), "mutant_build": build_info}


def qualify_profile(directory, profile):
    source_path = SOURCES[profile]
    source = source_path.read_bytes().decode("ascii")
    identity, graph = recover(profile, source)
    commands, builds = build_suite(directory / profile, profile, source, graph)
    cases = list(record_cases() if profile == "record" else ordered_cases())
    valid, invalid = [], []
    for key, args, expected in cases:
        argv = list(map(str, args))
        valid.append([key, argv, expected, observe(commands, key, argv, expected)])
    for key, argv in invalid_cases(profile):
        invalid.append([key, argv, observe(commands, key, argv, None, status=2)])

    old, new, witness, changed_result = EDITS[profile]
    changed = replace_once(source, old, new)
    mutated_identity, changed_graph = recover(profile, changed)
    if identity["closed_receipt"] == mutated_identity["closed_receipt"]:
        raise ValueError("seeded semantic edit retained its original identity")
    mutants, mutant_builds = build_suite(directory / (profile + "-mutant"), profile, changed, changed_graph)
    _, argv, expected, _ = next(row for row in valid if row[0] == witness)
    if expected == changed_result:
        raise ValueError("seeded defect has no distinguishing output")
    actual = observe(mutants, witness, argv, changed_result)

    tamper = json.loads(json.dumps(graph))
    nodes = tamper["closed"]["graph"]["nodes"]
    root = next(n["construction"] for n in nodes if n["receipt"] == tamper["closed_receipt"])
    parts = root["participants"]
    parts[1], parts[2] = parts[2], parts[1]
    refusals = {"reordered-root-participants": expect_refusal(GEOMETRY[profile].recover_semantic, tamper)}
    unsupported = {
        "record": [("arithmetic", old, "probe + reading.high"), ("field-missing", old, "probe < reading.unknown")],
        "ordered": [("arithmetic", old, "value + minimum"), ("foreign-call", old, "accept(value, minimum)")],
    }[profile]
    origin = LANGUAGES[profile][0]
    for label, before, after in unsupported:
        bad = replace_once(source, before, after)
        refusals[label] = expect_refusal(
            lambda s: close(s, source_language=origin, profile=profile), bad)
    return {
        "fixture": str(source_path.relative_to(HERE.parent.parent)),
        "source_sha256": source_hash(source), "semantic": identity, "builds": builds,
        "identical_reclosed_graph_from": list(LANGUAGES[profile]),
        "valid_cases": len(valid), "refused_argv_cases": len(invalid),
        "valid_observations_sha256": digest(valid), "invalid_observations_sha256": digest(invalid),
        "semantic_refusals": refusals,
        "target_only_defect": target_defect(directory / (profile + "-target-mutant"), profile, graph, valid),
        "seeded_defect": {"from": old, "to": new, "source_sha256": source_hash(changed),
                          "semantic": mutated_identity, "builds": mutant_builds, "case": witness,
                          "argv": argv, "expected": expected, "observed_mutants": actual},
    }


def qualify(directory):
    print(sys.version, file=sys.stderr)
    for variable, default, _ in COMPILERS.values():
        compiler = os.environ.get(variable, default)
        result = subprocess.run([compiler, "--version"], check=True, capture_output=True)
        print(result.stdout.decode().splitlines()[0], file=sys.stderr)
    return {"profile": "stack.native-semantic-qualification/1",
            "input": "identical canonical unsigned decimal argv, bool 0 or 1",
            "programs": {profile: qualify_profile(directory, profile) for profile in SOURCES},
            "dependencies": json.loads((HERE / "BASE.json").read_text())["inputs"][:2],
            "disagreements": [], "state": "SURVIVED"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build-dir", type=Path, help="retain standalone executable source and builds under a new directory")
    options = parser.parse_args()
    if options.build_dir is None:
        with TemporaryDirectory(prefix="native-semantic-") as tmp:
            result = qualify(Path(tmp))
    else:
        destination = options.build_dir.resolve()
        destination.mkdir()
        result = qualify(destination)
    print(json.dumps(result, sort_keys=True, indent=2))
# ratios: loc_comments=93:230 imports_exports=13:15 calls_definitions=129:15

# ratios: loc_comments=113:6 imports_exports=8:6 calls_definitions=31:6
"""Compare native expression evaluation using fixed effectful source fixtures.

Run python qualify_evaluation_order.py [--language c] [--output evidence.json].
The default run requires all eight toolchains. Hand-written probes exercise language
semantics independently of any translator; the production codec has separate tests.
"""
import argparse
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


FIXTURES = Path(__file__).resolve().parent / "fixtures" / "evaluation_order"
SOURCES = {
    "c": "probe.c", "cpp": "probe.c", "fortran": "probe.f90", "java": "OrderProbe.java",
    "python": "probe.py", "ruby": "probe.rb", "rust": "probe.rs", "typescript": "probe.ts",
}
INPUTS = ((2, 7, 4), (5, 3, -2))
CASES = ("arguments", "precedence", "grouped", "subtract", "subtract_right", "and_skip", "and_take", "or_skip",
         "or_take", "assignment", "value_first", "sequenced", "guarded", "swapped", "eager")


def run(command):
    result = subprocess.run(command, capture_output=True, text=True, timeout=90)
    if result.returncode:
        raise ValueError(f"{command!r} exited {result.returncode}: {result.stderr}")
    return result.stdout


def launchers(language, work):
    src = FIXTURES / SOURCES[language]
    if language in ("c", "cpp", "fortran", "rust"):
        compiler, std = {
            "c": ("gcc", ["-std=c17"]), "cpp": ("g++", ["-std=c++23", "-x", "c++"]),
            "fortran": ("gfortran", ["-std=f2018"]), "rust": ("rustc", ["--edition=2021"]),
        }[language]
        commands = {}
        for level in (0, 2):
            flags = ["-C", f"opt-level={level}"] if language == "rust" else [f"-O{level}"]
            binary = work / f"{language}-{level}"
            run([compiler, *std, *flags, src, "-o", binary])
            commands[f"O{level}"] = [binary]
        return [run([compiler, "--version"]).splitlines()[0]], commands
    if language == "java":
        run(["javac", "--source", "21", "--target", "21", "-d", work, src])
        versions = [run([tool, "--version"]).splitlines()[0] for tool in ("javac", "java")]
        return versions, {"jvm": ["java", "-cp", work, "OrderProbe"]}
    if language == "typescript":
        run(["tsc", "--strict", "--noEmitOnError", "--target", "ES2022", "--module", "commonjs",
             "--outDir", work, src])
        versions = [run([tool, "--version"]).strip() for tool in ("tsc", "node")]
        return versions, {"node": ["node", work / "probe.js"]}
    runtime = sys.executable if language == "python" else "ruby"
    return [run([runtime, "--version"]).strip()], {"interpreter": [runtime, src]}


def expected(language, values):
    a, b, c = values
    positive = int(c > 0)
    unordered = language in ("c", "cpp", "fortran")
    operands = {"".join(p) for p in permutations("ABC")} if unordered else {"ABC"}
    assignment = {"IV", "VI"} if language in ("c", "fortran") else (
        {"VI"} if language in ("python", "rust", "cpp") else {"IV"})
    optional_rhs = {"", "X"} if language == "fortran" else {""}
    return {
        "arguments": ({"LR", "RL"} if unordered else {"LR"}, 10 * a + b),
        "precedence": (operands, a + b * c),
        "grouped": (operands, (a + b) * c),
        "subtract": (operands, (a - b) - c), "subtract_right": (operands, a - (b - c)),
        "and_skip": (optional_rhs, 0), "and_take": ({"X"}, positive),
        "or_skip": (optional_rhs, 1), "or_take": ({"X"}, positive),
        "assignment": (assignment, b), "value_first": ({"VI"}, b),
        "sequenced": ({"LR"}, 10 * a + b),
        "guarded": ({"X"} if a < b else {""}, int(a < b and c > 0)),
        "swapped": ({"RL"}, 10 * a + b), "eager": ({"X"}, 0),
    }


def sample(language, command, values):
    oracle = expected(language, values)
    results = {}
    for case in CASES:
        observed = run([*command, case, *map(str, values)])
        traces, value = oracle[case]
        permitted = {f"{trace}:{value}\n" for trace in traces}
        if observed not in permitted:
            raise ValueError(f"{language} {case} {values}: {observed!r} outside {sorted(permitted)!r}")
        results[case] = observed.rstrip("\n")
    # Both seeded defects retain the numeric result. Each must fail by its effects.
    for mutant, reference in (("swapped", "sequenced"), ("eager", "and_skip")):
        correct_trace = "LR" if reference == "sequenced" else ""
        correct = f"{correct_trace}:{oracle[reference][1]}"
        if results[mutant] == correct:
            raise ValueError(f"{language}: control {mutant!r} escaped the target-order oracle")
    return results


def qualify(languages):
    rows = {}
    with TemporaryDirectory() as temp:
        for language in languages:
            work = Path(temp) / language
            work.mkdir()
            versions, commands = launchers(language, work)
            rows[language] = {
                "toolchain": versions,
                "source_sha256": sha256((FIXTURES / SOURCES[language]).read_bytes()).hexdigest(),
                "observations": {
                    mode: [sample(language, command, values) for values in INPUTS]
                    for mode, command in commands.items()
                },
            }
    return {"schema": "native-evaluation-order/1",
            "qualifier_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
            "inputs": INPUTS, "languages": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--language", choices=sorted(SOURCES), action="append",
                        help="repeat to select languages; default is all eight")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = json.dumps(qualify(dict.fromkeys(args.language or SOURCES)), indent=2) + "\n"
    if args.output:
        args.output.write_text(result, encoding="utf-8")
    else:
        print(result, end="")


if __name__ == "__main__":
    main()
# ratios: loc_comments=113:6 imports_exports=8:6 calls_definitions=31:6

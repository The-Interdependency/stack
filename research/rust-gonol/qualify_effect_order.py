# ratios: loc_comments=134:8 imports_exports=11:6 calls_definitions=61:6
"""Translate, compile and execute each directed language pair using a binary process oracle.

Run with the pinned UCNS and UCHC packages, native toolchains on PATH, and an
optional --build-dir NEW_PATH to keep the generated sources and detached graph.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from qualify_stream_files import build as build_existing
from qualify_stream_files import invoke, require
from uchc_construction import ordered_tree
from verify_order_producers import verify_producers


RESEARCH = Path(__file__).resolve().parents[1]
FIXTURE = RESEARCH / "rust-gonol/fixtures/effect_order/packet.py"
OWNER_FIXTURES = {
    "c": RESEARCH / "c-gonol/fixtures/effect_order/packet.c",
    "cpp": RESEARCH / "cpp-gonol/fixtures/effect_order/packet.cpp",
    "java": RESEARCH / "java-gonol/fixtures/effect_order/Packet.java",
    "typescript": RESEARCH / "typescript-gonol/fixtures/effect_order/packet.ts",
}
EXTENSIONS = {"c": ".c", "cpp": ".cpp", "fortran": ".f90", "java": ".java", "python": ".py",
              "ruby": ".rb", "rust": ".rs", "typescript": ".ts"}
SAMPLES = (b"", b"\x80", b"\x00\xff", bytes([10, 3, 9]), b"\xff\x00\x01extra",
           b"\x05\x05\x00", bytes([0, 128, 255]))


def forge(*args):
    owners = [str(RESEARCH / (name + "-gonol")) for name in ("rust", "c", "cpp", "java", "typescript")]
    paths = [*owners, str(RESEARCH.parent), os.environ.get("PYTHONPATH", "")]
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(filter(None, paths))}
    return invoke([sys.executable, "-P", "-m", "rust_gonol", *args], env=env).stdout.decode().strip()


def build(source, language):
    if language == "java":
        invoke(["javac", "-source", "21", "-target", "21", "-encoding", "UTF-8", "-proc:none",
                "-d", source.parent, source])
        return ["java", "-cp", str(source.parent), "ByteProgram"]
    if language in ("python", "rust", "typescript"):
        return build_existing(source, language)
    if language == "ruby":
        return ["ruby", str(source)]
    compiler, standard = {"c": ("gcc", "-std=c17"), "cpp": ("g++", "-std=c++23"),
                          "fortran": ("gfortran", "-std=f2018")}[language]
    executable = source.parent / "program"
    invoke([compiler, standard, "-pedantic-errors", "-O2", source, "-o", executable],
           directory=source.parent)
    return [str(executable)]


def expected(data, swapped):
    a, b, c = (data + bytes(3))[:3]
    if swapped:
        return bytes((a, b, c, (b - c) % 256))
    return bytes((a, b, (a - b) % 256, c))


def check_source(source, language, swapped, executables):
    # Identical compiler inputs may share a binary. Every route still runs all inputs.
    key = language, source.read_bytes()
    if key not in executables:
        executables[key] = build(source, language)
    command = executables[key]
    for data in SAMPLES:
        observed = invoke(command, data=data, directory=source.parent)
        wanted = expected(data, swapped)
        require(observed.stdout == wanted and not observed.stderr,
                f"{source} on {data.hex()}: expected {wanted.hex()}, got {observed.stdout.hex()}, {observed.stderr!r}")


def translate_packet(directory, source, swapped):
    graph = directory / "packet.json"
    root = forge("close-native", "effect-order", "python", source, graph)
    executables = {}
    origins = {"python": source}
    authored = {"python": sha256(source.read_bytes()).hexdigest()}
    check_source(source, "python", swapped, executables)
    for language, suffix in EXTENSIONS.items():
        if language == "python":
            continue
        stage = directory / language
        stage.mkdir()
        origin = stage / ("packet" + suffix)
        require(forge("emit-native", language, graph, origin) == root, "detached graph identity changed")
        check_source(origin, language, swapped, executables)
        if not swapped:
            # Each language's fixed binary ABI surrounds a separately written
            # algorithm. Re-read and run it in addition to the generated source.
            # Isolate the compiled class or binary from the generated source.
            isolated = stage / "source"
            isolated.mkdir()
            original = isolated / ("authored" + suffix)
            original.write_bytes(OWNER_FIXTURES.get(language, FIXTURE.with_suffix(suffix)).read_bytes())
            require(forge("close-native", "effect-order", language, original, stage / "authored.json")
                    == root, f"{language} source produced a different order")
            authored[language] = sha256(original.read_bytes()).hexdigest()
            check_source(original, language, swapped, executables)
            origin = original
        origins[language] = origin

    routes = []
    for origin, path in origins.items():
        for target, suffix in EXTENSIONS.items():
            if target == origin:
                continue
            stage = directory / f"{origin}-to-{target}"
            stage.mkdir()
            output = stage / ("packet" + suffix)
            require(forge("translate", path, output) == root, f"{stage.name} changed the graph")
            check_source(output, target, swapped, executables)
            routes.append(stage.name)
    return {"closed_receipt": root, "authored_sources_sha256": authored,
            "directed_routes": sorted(routes), "native_runs_on_translated_routes": len(routes) * len(SAMPLES),
            "native_bins_or_scripts": len(executables),
            "expected_stdout_by_input_hex": {data.hex(): expected(data, swapped).hex() for data in SAMPLES}}


def qualify(directory):
    evidence = Path(__file__).resolve().parent / "evidence/evaluation-order-producers.json"
    manifest = evidence.read_bytes()
    root = evidence.parents[3]
    migration = evidence.with_name("ordered-tree-migration.json").read_bytes()
    verify_producers(manifest, migration, lambda path: (root / path).read_bytes(),
                     Path(ordered_tree.__file__).read_bytes())
    program = FIXTURE.read_text(encoding="utf-8")
    first, second = "put(diff(put(take()), put(take())))\n", "put(take())\n"
    require(program.count(first + second) == 1, "cannot locate the two effectful statements")
    results = {}
    for name, swapped in (("original", False), ("reordered", True)):
        stage = directory / name
        stage.mkdir()
        source = stage / "packet.py"
        source.write_text(program.replace(first + second, second + first) if swapped else program,
                          encoding="utf-8")
        results[name] = translate_packet(stage, source, swapped)
    require(results["original"]["closed_receipt"] != results["reordered"]["closed_receipt"],
            "statement permutation retained the same graph")
    require(expected(bytes([10, 3, 9]), False) != expected(bytes([10, 3, 9]), True),
            "the native oracle cannot distinguish the mutation")
    return {"profile": "uchc.effect-order/1", "source_fixture": FIXTURE.name,
            "producer_manifest_sha256": sha256(manifest).hexdigest(), **results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build-dir", type=Path)
    args = parser.parse_args()
    if args.build_dir:
        args.build_dir.mkdir(parents=True, exist_ok=False)
        result = qualify(args.build_dir.resolve())
    else:
        with TemporaryDirectory() as tmp:
            result = qualify(Path(tmp))
    print(json.dumps(result, indent=2))
# ratios: loc_comments=134:8 imports_exports=11:6 calls_definitions=61:6

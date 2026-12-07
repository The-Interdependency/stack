# ratios: loc_comments=222:26 imports_exports=10:14 calls_definitions=111:14
"""Replay four independently authored byte filters via the public file command.

Run with Python 3.12, the pinned geometry, javac 21, rustc 1.85.0, tsc 5.9.3
and Node 24. --build-dir NEW_DIR retains the tested sources and native outputs.
"""
import argparse
from hashlib import sha256
from importlib.util import find_spec
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
FIXTURES = ROOT / "fixtures" / "stream_matrix"
ORIGINS = {"java": "Tag.java", "typescript": "tag.ts", "python": "tag.py", "rust": "tag.rs"}
CODEC_PINS = {
    "java": ("7c769ec6eaaf328b047dd37578018934d229ca82",
             "33f38ed3d42d948f24bceb79f0c605a293df01bbfff9cf54f7ced86ee765e9cc"),
    "typescript": ("1814de12067ae517381c2aeeaeff4cf6b9721db5",
                   "a1b0fd86d87dec23a083a69d720d492231ddafe10ef3df73c94a28d7ec4a41bd"),
}
INPUTS = {"empty": b"", "mixed": b"AaQqZa\x00\xff\x80\n", "all-bytes": bytes(range(256)),
          "repeated": b"\xffaA\x00Z" * 32768}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def invoke(args, *, directory=None, data=None, env=None, check=True):
    result = subprocess.run(args, input=data, cwd=directory, env=env,
                            capture_output=True, timeout=120)
    if check and result.returncode:
        raise ValueError(f"{args} exited {result.returncode}: {result.stderr.decode(errors='replace')}")
    return result


def oracle(data, variant):
    # Construct each output independently of the readers, shared graph and writers.
    result = bytearray()
    for byte in data:
        if variant == "python-upper-octet":
            upper = byte - 32 if 97 <= byte <= 122 else byte
            result.append(128 if upper == 255 else upper)
            continue
        if variant == "java-order" and byte == 97:
            byte = 81
        if 65 <= byte <= 90:
            byte += 32
        if variant != "java-order" and byte == 97:
            byte = 255 if variant == "typescript-operand" else 81
        result.append(byte)
    return bytes(result)


def build(source, lang):
    directory = source.parent
    if lang == "python":
        return [sys.executable, "-I", str(source)]
    if lang == "java":
        invoke(["javac", "-source", "21", "-target", "21", "-encoding", "UTF-8", "-proc:none",
                "-d", str(directory), str(source)])
        entry, = directory.glob("*.class")
        return ["java", "-cp", str(directory), entry.stem]
    if lang == "typescript":
        invoke(["tsc", "--strict", "--target", "ES2022", "--module", "commonjs",
                "--outDir", str(directory / "js"), str(source)])
        script = directory / "js" / (source.stem + ".js")
        commonjs = script.with_suffix(".cjs")
        script.rename(commonjs)
        return ["node", str(commonjs)]
    binary = source.with_name("run")
    invoke(["rustc", "--edition=2021", "-C", "strip=symbols", str(source), "-o", str(binary)])
    return [str(binary)]


def behavior(source, lang, variant):
    command = build(source, lang)
    for label, payload in INPUTS.items():
        result = invoke(command, data=payload, directory=source.parent)
        require(result.stdout == oracle(payload, variant) and result.stderr == b"",
                f"{source.name} via {lang} disagrees on {variant}/{label}")
    return digest(source.read_bytes())


def altered(source, mutation):
    if mutation == "python-upper-octet":
        require(source.count("message.lower()") == 1 and source.count("b'a', b'Q'") == 1,
                "Python upper/high-octet seed sites changed")
        return source.replace("message.lower()", "message.upper()").replace("b'a', b'Q'", "b'\\xff', b'\\x80'")
    if mutation == "java-order":
        # Swap whole loops in the independently authored Java fixture.
        parts = source.split("\n\n")
        require(len(parts) == 4 and "value >= 65" in parts[1] and "number == 97" in parts[2],
                "Java seed sites changed")
        return "\n\n".join((parts[0], parts[2], parts[1], parts[3]))
    require(source.count("97 ? 81 : ch") == 1, "TypeScript seed site changed")
    return source.replace("97 ? 81 : ch", "97 ? 255 : ch")


def forge(env, *args, cwd=None, check=True):
    return invoke([sys.executable, "-P", "-m", "rust_gonol", *map(str, args)],
                  env=env, directory=cwd, check=check)


def detached(env, original, lang, stage, expected_root):
    graph = stage / "semantic.json"
    saved = forge(env, "close-native", "stream", lang, original, graph)
    require(saved.stdout == expected_root, "explicit source closure changed the semantic root")
    # Only the saved graph is present in the detached process working directory.
    detached_dir = stage / "detached"
    detached_dir.mkdir()
    copy = detached_dir / "program.json"
    shutil.copyfile(graph, copy)
    for target, filename in ORIGINS.items():
        if target == lang:
            continue
        out = detached_dir / filename
        result = forge(env, "emit-native", target, copy, out, cwd=detached_dir)
        require(result.stdout == expected_root and out.read_bytes() == (stage / target / filename).read_bytes(),
                f"{lang} to {target}: detached emission differs")
        out.unlink()
    record = json.loads(copy.read_bytes())
    radius = record["closed"]["graph"]["nodes"][0]["construction"]["radius"]
    radius[0] += 1
    copy.write_text(json.dumps(record), encoding="utf-8")
    refused = detached_dir / "invalid.py"
    result = forge(env, "emit-native", "python", copy, refused, cwd=detached_dir, check=False)
    require(result.returncode and b"CONSTRUCTION_RECEIPT_MISMATCH" in result.stderr
            and not refused.exists(), "corrupt radius produced source or lost its diagnostic")
    shutil.rmtree(detached_dir)
    return digest(graph.read_bytes())


def exercise(env, stage, lang, variant):
    directory = stage / "original"
    directory.mkdir(parents=True)
    original = directory / ORIGINS[lang]
    fixture = FIXTURES / original.name
    if variant == "baseline":
        shutil.copyfile(fixture, original)
    else:
        original.write_text(altered(fixture.read_text(encoding="utf-8"), variant), encoding="utf-8")
    source_hash = behavior(original, lang, variant)
    roots = set()
    translated = {}
    for target, filename in ORIGINS.items():
        if target == lang:
            continue
        destination = stage / target / filename
        destination.parent.mkdir()
        result = forge(env, "translate", original, destination)
        roots.add(result.stdout)
        translated[target] = behavior(destination, target, variant)
    require(len(roots) == 1, f"{lang} source closed differently for different targets")
    root, = roots
    graph_hash = detached(env, original, lang, stage, root)
    return {"source_sha256": source_hash, "root": root.decode("ascii").strip(),
            "emitted_sha256": translated, "detached_graph_sha256": graph_hash}


def refusals(env, directory):
    # Both seeds are valid native source and cause an additional output effect.
    controls = {"java": ("System.out.flush();", "System.out.write(1); System.out.flush();"),
                "typescript": ("fs.writeFileSync(1, input);", "fs.writeFileSync(1, input); fs.writeFileSync(1, input);")}
    directory.mkdir()
    results = {}
    for lang, (old, new) in controls.items():
        filename = ORIGINS[lang]
        source = (FIXTURES / filename).read_text(encoding="utf-8")
        require(source.count(old) == 1, "unsupported-effect seed site changed")
        rejected = directory / filename
        rejected.write_text(source.replace(old, new), encoding="utf-8")
        command = build(rejected, lang)
        result = invoke(command, data=b"A", directory=directory)
        expected = b"Q\x01" if lang == "java" else b"QQ"
        require(result.stdout == expected and not result.stderr, "extra native effect was unobserved")
        dest = directory / "rejected.py"
        result = forge(env, "translate", rejected, dest, check=False)
        reason = f"no admitted {lang} source profile"
        require(result.returncode and reason.encode() in result.stderr and not dest.exists(),
                f"{lang} extra output was not explicitly refused")
        results[lang] = {"source_sha256": digest(rejected.read_bytes()), "observed_hex": expected.hex(),
                         "refusal": reason}
    return results


def qualification(directory):
    versions = ((["javac", "-version"], "javac 21"), (["node", "--version"], "v24."),
                (["rustc", "--version"], "rustc 1.85.0 "), (["tsc", "--version"], "Version 5.9.3"))
    for args, prefix in versions:
        require(invoke(args).stdout.decode().strip().startswith(prefix), f"requires {prefix}")
    require(sys.version_info[:2] == (3, 12), "requires Python 3.12")
    env = os.environ.copy()
    inherited = [str(Path(item).resolve()) for item in env.get("PYTHONPATH", "").split(os.pathsep) if item]
    env["PYTHONPATH"] = os.pathsep.join([str(ROOT), *inherited])
    producers = {}
    for lang in ("java", "typescript"):
        module = f"{lang}_gonol.byte_stream"
        spec = find_spec(module)
        require(spec is not None and spec.origin, f"missing {module}")
        path = Path(spec.origin).resolve()
        checked = forge_module_origin(env, module)
        require(checked == path, f"child imported a different {lang} codec")
        commit, owner_digest = CODEC_PINS[lang]
        require(digest(path.read_bytes()) == owner_digest,
                f"select the {lang} package from Stack {commit} on PYTHONPATH")
        package_files = {file.name: digest(file.read_bytes()) for file in sorted(path.parent.glob("*.py"))}
        producers[lang] = {"repository": "The-Interdependency/stack", "commit": commit,
                           "path": f"research/{lang}-gonol/{lang}_gonol/byte_stream.py",
                           "sha256": owner_digest, "package_files": package_files}
    rows = {lang: exercise(env, directory / lang, lang, "baseline") for lang in ORIGINS}
    roots = {row["root"] for row in rows.values()}
    require(len(roots) == 1, "the four independently written files closed differently")
    seeds = {}
    mutations = {"java-order": "java", "typescript-operand": "typescript", "python-upper-octet": "python"}
    for name, owner in mutations.items():
        row = exercise(env, directory / name, owner, name)
        require(row["root"] not in roots and oracle(b"Aa", name) != oracle(b"Aa", "baseline"),
                f"{name} failed to distinguish behavior and geometry")
        roots.add(row["root"])
        row["witness_hex"] = {"input": "4161ff", "baseline": oracle(b"Aa\xff", "baseline").hex(),
                              "mutated": oracle(b"Aa\xff", name).hex()}
        seeds[name] = row
    return {"schema": "uchc.byte-stream-file-matrix/1", "profile": "uchc.byte-stream/1",
            "codecs": producers, "inputs": {key: {"size": len(value), "sha256": digest(value),
            "expected_sha256": {case: digest(oracle(value, case)) for case in ("baseline", *seeds)}}
            for key, value in INPUTS.items()}, "baseline": rows, "seeds": seeds,
            "refusals": refusals(env, directory / "refusals")}


def forge_module_origin(env, module):
    result = invoke([sys.executable, "-P", "-c", "from importlib.util import find_spec; "
                     "import sys; print(find_spec(sys.argv[1]).origin)", module], env=env)
    return Path(result.stdout.decode().strip()).resolve()


BUNDLE_GUIDE = """# Four-language byte filters

Each language directory contains its independent original, the three translated
programs, and the source-free UCHC construction used for separate recovery.
From this directory the following four commands all emit `QQq`:

```sh
printf 'AaQ' | java -cp java/original Tag
printf 'AaQ' | node java/typescript/js/tag.cjs
printf 'AaQ' | python3 -I java/python/tag.py
printf 'AaQ' | java/rust/run
```

The Rust binaries target the Linux x86-64 qualification host. The emitted
sources can be rebuilt separately on other supported targets. Java uses JDK 21;
TypeScript uses 5.9.3 with strict ES2022 CommonJS output on Node 24.
The differing seed programs and their expected output hashes are in evidence.json.
"""


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--build-dir", type=Path, help="write a new directory containing the exercised programs")
    args = cli.parse_args()
    if args.build_dir and args.build_dir.exists():
        cli.error("--build-dir must be new")
    with TemporaryDirectory() as temp:
        root = Path(temp)
        receipt = json.dumps(qualification(root), indent=2) + "\n"
        if args.build_dir:
            (root / "README.md").write_text(BUNDLE_GUIDE, encoding="utf-8")
            (root / "evidence.json").write_text(receipt, encoding="utf-8")
            shutil.copyfile(ROOT.parents[1] / "LICENSE", root / "LICENSE")
            shutil.copytree(root, args.build_dir)
        sys.stdout.write(receipt)


if __name__ == "__main__":
    main()
# ratios: loc_comments=222:26 imports_exports=10:14 calls_definitions=111:14

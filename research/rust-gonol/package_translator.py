# ratios: loc_comments=46:235 imports_exports=16:2 calls_definitions=101:7
# === CONTRACTS ===
# id: offline_source_file_distribution
#   given: committed Stack sources and the declared UCHC and UCNS Git objects
#   then: an isolated consumer translates both ways or refuses before creating output
# === END CONTRACTS ===
"""Build and exercise the offline source-file translator from exact Git revisions.

python research/rust-gonol/package_translator.py --ucns _ucns --uchc _uchc --output translator.zip
"""
import argparse
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from verify_order_producers import verify_producers


STACK = Path(__file__).resolve().parents[2]
FORGE = Path("research/rust-gonol")
UCHC_PACKAGES = ("uchc_halving", "uchc_construction")
EFFECT_EXAMPLES = (
    Path("research/c-gonol/fixtures/effect_order/packet.c"),
    Path("research/cpp-gonol/fixtures/effect_order/packet.cpp"),
    FORGE / "fixtures/effect_order/packet.f90",
    Path("research/java-gonol/fixtures/effect_order/Packet.java"),
    FORGE / "fixtures/effect_order/packet.py",
    FORGE / "fixtures/effect_order/packet.rb",
    FORGE / "fixtures/effect_order/packet.rs",
    Path("research/typescript-gonol/fixtures/effect_order/packet.ts"),
)
EXAMPLES = (
    *EFFECT_EXAMPLES,
    FORGE / "fixtures/source_files/normalize.py",
    Path("research/java-gonol/fixtures/stream/Normalize.java"),
    Path("research/typescript-gonol/fixtures/stream/normalize.ts"),
)
PACKAGES = (
    FORGE / "rust_gonol",
    Path("research/c-gonol/c_gonol"),
    Path("research/cpp-gonol/cpp_gonol"),
    Path("research/java-gonol/java_gonol"),
    Path("research/typescript-gonol/typescript_gonol"),
)
LAUNCHER = '''"""Translate a supported source file using the bundled language readers and geometry."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))
from rust_gonol.__main__ import main

if __name__ == "__main__":
    main(["translate", *sys.argv[1:]])
'''
GUIDE = """UCHC source-file translator

Extract this ZIP and open the uchc-source-translator directory. Use Python 3.12
to translate the included stdin/stdout filter in both directions.

    python translate.py examples/normalize.py normalize.rs
    python translate.py normalize.rs recovered.py
    echo 'Hello UCHC' | python recovered.py

The filter prints hello-uchc. The Rust source builds as a standalone executable
on a system with rustc. Run it in a Unix shell with these commands.

    rustc --edition=2021 normalize.rs -o normalize
    echo 'Hello UCHC' | ./normalize

For your own source, run python translate.py INPUT OUTPUT. The extensions select
the languages and the output path must be new. Translation runs offline without
executing the input file. An unsupported operation yields a refusal.

Try Java and TypeScript on the same binary stream. These examples run on
Java 21, or with TypeScript 5.9 and Node.js in a fresh directory.

    python translate.py examples/Normalize.java from-java.ts
    tsc --strict --target ES2022 --module commonjs --outDir build from-java.ts
    mv build/from-java.js build/from-java.cjs
    echo 'Hello UCHC' | node build/from-java.cjs
    python translate.py examples/normalize.ts FromTypeScript.java
    echo 'Hello UCHC' | java FromTypeScript.java

Both print hello-uchc. The Java and TypeScript surfaces cover complete byte
filters with ordered ASCII case conversions and single-byte substitutions.

The packet examples each read three bytes (returning zero at EOF), write the
first two bytes, their difference modulo 256, then the third byte. A read
consumes exactly one byte from the inherited input position; each byte written
is flushed before the next operation. Try the packet example from Python to C.

    python translate.py examples/packet.py packet.c
    cc -std=c17 packet.c -o packet
    printf 'ABC' | ./packet | od -An -tu1

The expected decimal bytes are 65 66 255 67. The effect-order profile accepts
.c, .cpp, .f90, .java, .py, .rb, .rs and .ts with the byte adapters shown in
examples/. The Fortran adapter uses POSIX standard descriptors.

The other source profiles are documented at the Stack source revision.
https://github.com/The-Interdependency/stack/tree/{STACK_REVISION}/research/rust-gonol

To build the translated scalar JSON scorer in Rust, copy
lib/rust_gonol/program-cargo/Cargo.toml, Cargo.lock from the same directory,
and your generated file (as main.rs) into one directory. Run cargo build --locked
there with the locked dependencies available.

Source and license ownership are recorded in provenance.json and licenses/.
"""


def _git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *map(str, args)])


def _snapshot(repo, revision, paths, destination):
    data = _git(repo, "archive", "--format=tar", revision, *paths)
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:") as archive:
        archive.extractall(destination, filter="data")


def _ucns_wheel(snapshot, temp, dest):
    # Keep the real distribution metadata consumed by uchc_halving. Build from
    # the pinned source object, independent of installed or untracked modules.
    subprocess.run([sys.executable, "-m", "pip", "wheel", "--disable-pip-version-check",
                    "--no-deps", "--wheel-dir", str(temp), str(snapshot)], check=True)
    wheel, = temp.glob("ucns-*-py3-none-any.whl")
    with ZipFile(wheel) as archive:
        archive.extractall(dest)


def _zip(root, dest):
    with ZipFile(dest, "w", compression=ZIP_DEFLATED) as archive:
        for path in sorted(root.rglob("*")):
            if path.is_file():
                member = ZipInfo("uchc-source-translator/" + path.relative_to(root).as_posix())
                member.compress_type = ZIP_DEFLATED
                member.create_system = 3
                member.external_attr = 0o100644 << 16
                archive.writestr(member, path.read_bytes())


def _check_delivery(archive, temp, *, uchc_mpl):
    # Exercise the actual deliverable, with no site packages, PYTHONPATH or
    # working-directory imports. Only these fixed inputs are executed as tests.
    outside = temp / "consumer"
    outside.mkdir()
    with ZipFile(archive) as bundle:
        bundle.extractall(outside)
    launcher = outside / "uchc-source-translator" / "translate.py"
    licenses = launcher.parent / "licenses"
    if ((licenses / "LICENSES/MPL-2.0.txt").read_bytes() != uchc_mpl
            or "LICENSES/MPL-2.0.txt" not in (licenses / "UCHC-NOTICE.txt").read_text("utf-8")):
        raise ValueError("offline UCHC source lacks its MPL-2.0 notice and license")
    python = [sys.executable, "-I", "-S"]
    source = outside / "source.py"
    source.write_text("def solve(value: bool) -> bool:\n    return not value\n", encoding="utf-8")
    rust = outside / "target.rs"
    reverse = outside / "reverse.py"
    subprocess.run([*python, str(launcher), str(source), str(rust)], cwd=outside, check=True)
    subprocess.run([*python, str(launcher), str(rust), str(reverse)], cwd=outside, check=True)
    # The parser also checks the emitted Rust. Verify an independently observable
    # result in the returned Python rather than accepting a nonempty file.
    subprocess.run([*python, "-c",
                    "import runpy,sys; f=runpy.run_path(sys.argv[1])['solve'];"
                    "assert f(False) is True and f(True) is False", str(reverse)],
                   cwd=outside, check=True)
    # Reach both independently owned C-family readers and the scorer templates
    # inside the extracted archive; a Python/Rust function alone cannot do this.
    source_c = outside / "reading.c"
    source_c.write_text("#include <stdint.h>\n#include <stdbool.h>\n"
                        "struct Reading { uint64_t low; uint64_t high; bool enabled; };\n"
                        "bool solve(struct Reading reading, uint64_t probe) {\n"
                        "    return reading.enabled && reading.low <= probe && probe < reading.high;\n}\n",
                        encoding="utf-8")
    cpp = outside / "reading.cpp"
    subprocess.run([*python, str(launcher), str(source_c), str(cpp)], cwd=outside, check=True)
    subprocess.run([*python, str(launcher), str(cpp), str(outside / "reading-roundtrip.c")],
                   cwd=outside, check=True)
    scorer = outside / "scorer.py"
    shutil.copyfile(launcher.parent / "lib/rust_gonol/program.py.template", scorer)
    scorer_rs = outside / "scorer.rs"
    subprocess.run([*python, str(launcher), str(scorer), str(scorer_rs)], cwd=outside, check=True)
    subprocess.run([*python, str(launcher), str(scorer_rs), str(outside / "scorer-roundtrip.py")],
                   cwd=outside, check=True)
    # Exercise all packaged stream readers from the installed examples. Check a
    # separately translated program's output, including zero and non-ASCII bytes.
    inputs = bytes(range(256)) + b"Hello UCHC\n"
    expected = inputs.lower().replace(b" ", b"-")
    examples = launcher.parent / "examples"
    for name, suffix in (("normalize.py", ".rs"), ("Normalize.java", ".ts"), ("normalize.ts", ".java")):
        intermediate = outside / (Path(name).stem + suffix)
        final = outside / (name + "-returned.py")
        subprocess.run([*python, str(launcher), str(examples / name), str(intermediate)], cwd=outside, check=True)
        subprocess.run([*python, str(launcher), str(intermediate), str(final)], cwd=outside, check=True)
        result = subprocess.run([*python, str(final)], cwd=outside, check=True, input=inputs, capture_output=True)
        if result.stdout != expected or result.stderr:
            raise ValueError(f"portable example {name} failed its byte-stream comparison")
    # Read the independently authored sources in the archive and exercise every
    # target writer offline. The native-language matrix runs in its own gate.
    packet = examples / "packet.py"
    for example in EFFECT_EXAMPLES:
        if example.suffix == ".py":
            continue
        incoming = outside / ("from_" + example.suffix[1:] + ".py")
        generated = outside / ("to_packet" + example.suffix)
        returned = outside / ("via_" + example.suffix[1:] + ".py")
        for source_path, target in ((examples / example.name, incoming),
                                    (packet, generated), (generated, returned)):
            subprocess.run([*python, str(launcher), str(source_path), str(target)],
                           cwd=outside, capture_output=True, check=True)
        for target in (incoming, returned):
            result = subprocess.run([*python, str(target)], cwd=outside, input=b"ABC",
                                    capture_output=True, check=True)
            if result.stdout != b"AB\xffC" or result.stderr:
                raise ValueError(f"packaged {example.name} changed byte evaluation order")
    invalid = outside / "invalid.py"
    invalid.write_text("raise RuntimeError('input executed')\n", encoding="utf-8")
    refused = outside / "refused.rs"
    result = subprocess.run([*python, str(launcher), str(invalid), str(refused)],
                            cwd=outside, capture_output=True, text=True)
    if result.returncode == 0 or refused.exists() or "no admitted python source profile" not in result.stderr:
        raise ValueError("portable translator failed the unsupported-source check")


def build(ucns, uchc, output):
    head = _git(STACK, "rev-parse", "HEAD").decode().strip()
    if output.exists():
        raise FileExistsError(output)
    with tempfile.TemporaryDirectory(dir=output.parent) as scratch:
        temp = Path(scratch).resolve()
        stack, geom, halving = (temp / name for name in ("stack", "ucns", "uchc"))
        owner_evidence = FORGE / "evidence/scorer-program.json"
        evaluation_pins = FORGE / "evidence/evaluation-order-producers.json"
        migration_pins = evaluation_pins.with_name("ordered-tree-migration.json")
        _snapshot(STACK, head, [*PACKAGES, *EXAMPLES, FORGE / "BASE.json", owner_evidence,
                                evaluation_pins, migration_pins, "LICENSE"], stack)
        manifest = (stack / evaluation_pins).read_bytes()
        migration = (stack / migration_pins).read_bytes()
        pins = {p["repository"]: p["commit"] for p in json.loads((stack / FORGE / "BASE.json").read_bytes())["inputs"]}
        ucns_commit = pins["The-Interdependency/ucns"]
        uchc_commit = pins["The-Interdependency/uchc"]
        _snapshot(ucns, ucns_commit, ["src", "pyproject.toml", "README.md", "LICENSE", "MANIFEST.in"], geom)
        shared_packages = ["shared/" + package for package in UCHC_PACKAGES]
        _snapshot(uchc, uchc_commit, [*shared_packages, "LICENSE", "NOTICE", "LICENSES/MPL-2.0.txt"], halving)
        verify_producers(manifest, migration, lambda path: _git(STACK, "show", f"{head}:{path}"),
                         (halving / "shared/uchc_construction/ordered_tree.py").read_bytes())

        bundle = temp / "bundle"
        lib = bundle / "lib"
        licenses = bundle / "licenses"
        licenses.mkdir(parents=True)
        for source in PACKAGES:
            shutil.copytree(stack / source, lib / source.name)
        for package in UCHC_PACKAGES:
            shutil.copytree(halving / "shared" / package, lib / package)
        (bundle / "examples").mkdir()
        for example in EXAMPLES:
            shutil.copyfile(stack / example, bundle / "examples" / example.name)
        _ucns_wheel(geom, temp, lib)
        for directory, name in ((stack, "Stack"), (geom, "UCNS"), (halving, "UCHC")):
            shutil.copyfile(directory / "LICENSE", licenses / (name + ".txt"))
        shutil.copyfile(halving / "NOTICE", licenses / "UCHC-NOTICE.txt")
        shutil.copytree(halving / "LICENSES", licenses / "LICENSES")
        (bundle / "translate.py").write_text(LAUNCHER, encoding="utf-8")
        (bundle / "README.txt").write_text(GUIDE.replace("{STACK_REVISION}", head), encoding="utf-8")

        scorer = json.loads((stack / owner_evidence).read_bytes())["python_owner"]
        template = "lib/rust_gonol/program.py.template"
        if sha256((bundle / template).read_bytes()).hexdigest() != scorer["sha256"]:
            raise ValueError("bundled scorer differs from the pinned skill-lib owner")
        provenance = {
            "The-Interdependency/stack": {"commit": head, "paths": [p.as_posix() for p in (*PACKAGES, *EXAMPLES)]},
            "The-Interdependency/uchc": {"commit": uchc_commit, "path": "shared/uchc_halving",
                                         "paths": shared_packages},
            "The-Interdependency/ucns": {"commit": ucns_commit, "path": "src/ucns"},
            scorer["repository"]: {
                "commit": scorer["commit"], "path": scorer["path"], "sha256": scorer["sha256"],
                "bundled_as": template, "license": "MPL-2.0 (licenses/Stack.txt)",
            },
        }
        qualification_name = "evaluation-order-producers.json"
        (bundle / qualification_name).write_bytes(manifest)
        (bundle / migration_pins.name).write_bytes(migration)
        provenance["The-Interdependency/stack"]["ordered_tree_migration"] = {
            "file": migration_pins.name, "sha256": sha256(migration).hexdigest()}
        provenance["The-Interdependency/stack"]["evaluation_order_qualification"] = {
            "file": qualification_name, "sha256": sha256(manifest).hexdigest()}
        (bundle / "provenance.json").write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")
        archive = temp / "translator.zip"
        _zip(bundle, archive)
        _check_delivery(archive, temp, uchc_mpl=(halving / "LICENSES/MPL-2.0.txt").read_bytes())
        # Publish only a verified archive. An existing concurrent output wins.
        os.link(archive, output)
        return sha256(archive.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ucns", type=Path, required=True, help="Git checkout containing the pinned UCNS commit")
    parser.add_argument("--uchc", type=Path, required=True, help="Git checkout containing the pinned UCHC commit")
    parser.add_argument("--output", type=Path, required=True, help="new distribution ZIP")
    args = parser.parse_args()
    try:
        digest = build(args.ucns, args.uchc, args.output)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"package_translator: {error}\n")
    print(f"{digest}  {args.output}")


if __name__ == "__main__":
    main()
# ratios: loc_comments=46:235 imports_exports=16:2 calls_definitions=101:7

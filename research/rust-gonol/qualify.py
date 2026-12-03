# ratios: loc_comments=103:7 imports_exports=8:2 calls_definitions=52:3
"""Replay all pinned unicode-width Rust files and witness the recovered library with rustc."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from rust_gonol import construct, replay

REVISION = "79eab0d9fc2060783b43046f9611648dcd35172f"
LIBRARY = {
    "src/lib.rs": "af71fa2d16706a1f15c9d3807829d8308c11ed4d974263ccf5a37d21a8c33982",
    "src/tables.rs": "54753db78d67856fd202b4b072772c8c8a3f3297332a4f7bd77c84966946ea79",
}
# A point's pair gives the narrow and East Asian widths. -1 means None.
SCALARS = {**dict.fromkeys(range(0x20), (-1, -1)), **dict.fromkeys(range(0x20, 0x7f), (1, 1)),
           **dict.fromkeys(range(0x7f, 0xa0), (-1, -1)),
           0xa0: (1, 1), 0xb7: (1, 2), 0x301: (0, 0), 0x2060: (0, 0),
           0x4e2d: (2, 2), 0xfe0f: (0, 0), 0x1f600: (2, 2), 0x20000: (2, 2)}
STRINGS = {"": (0, 0), "abc": (3, 3), "e\u0301": (1, 1), "中": (2, 2), "a·b": (3, 4),
           "🇺🇸": (2, 2), "🏳️‍🌈": (2, 2), "e\u0301中": (3, 3)}
DRIVER = """
use unicode_width::{UnicodeWidthChar, UnicodeWidthStr};

fn width_number(width: Option<usize>) -> i32 {
    width.map_or(-1, |n| n as i32)
}

fn main() {
    for arg in std::env::args().skip(1) {
        let (kind, points) = arg.split_once(':').unwrap();
        let text: String = points.split(',').filter(|s| !s.is_empty())
            .map(|p| char::from_u32(u32::from_str_radix(p, 16).unwrap()).unwrap()).collect();
        if kind == "char" {
            let c = text.chars().next().unwrap();
            println!("{} {}", width_number(c.width()), width_number(c.width_cjk()));
        } else {
            println!("{} {}", text.width(), text.width_cjk());
        }
    }
}
"""


def observe(sources, cases):
    """Compile only the two recovered library files and independently compare outputs."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for path, data in sources.items():
            (root / Path(path).name).write_bytes(data)
        (root / "probe.rs").write_text(DRIVER, encoding="utf-8")
        subprocess.run(["rustc", "--edition=2021", "--crate-name", "unicode_width",
                        "--crate-type=rlib", "--cfg", 'feature="cjk"', "lib.rs"], cwd=root, check=True, stdout=sys.stderr)
        subprocess.run(["rustc", "--edition=2021", "probe.rs", "--extern",
                        "unicode_width=libunicode_width.rlib", "-o", "probe"], cwd=root, check=True, stdout=sys.stderr)
        output = subprocess.check_output([str(root / "probe"), *cases], cwd=root, text=True)
    values = [tuple(map(int, line.split())) for line in output.splitlines()]
    if len(values) != len(cases) or any(len(row) != 2 for row in values):
        raise ValueError("unexpected Rust probe output shape")
    return {name: actual for (name, expected), actual in zip(cases.items(), values, strict=True)
            if actual != expected}


def qualify(checkout):
    """Reconstruct the entire .rs corpus from Git; never invoke the checkout's build scripts."""
    def git(*args):
        return subprocess.check_output(["git", "--no-replace-objects", "-C", str(checkout), *args])

    rows, library = [], {}
    for entry in git("ls-tree", "-rz", REVISION).split(b"\0"):
        if not entry.endswith(b".rs"):
            continue
        header, filename = entry.split(b"\t", 1)
        mode, kind, blob = header.decode("ascii").split()
        path = filename.decode("utf-8")
        if kind != "blob" or mode != "100644":
            raise ValueError(f"expected a regular source file at {path}")
        original = git("cat-file", "blob", blob)
        record = construct(original, source_id=path)
        recovered = replay(record, original=original)
        digest = sha256(recovered).hexdigest()
        if recovered != original:
            raise ValueError(f"Rust source replay failed at {path}")
        rows.append({"path": path, "blob": blob, "bytes": len(original), "source_sha256": digest,
                     "receipt": record["receipt"]})
        if path in LIBRARY:
            if digest != LIBRARY[path]:
                raise ValueError(f"pinned library digest mismatch: {path}")
            library[path] = recovered
        del record
    if library.keys() != LIBRARY.keys():
        raise ValueError("pinned Rust library incomplete")

    cases = {f"char:{p:x}": pair for p, pair in SCALARS.items()}
    cases.update({"str:" + ",".join(format(ord(c), "x") for c in s): pair for s, pair in STRINGS.items()})
    original_diff = observe(library, cases)
    if original_diff:
        raise ValueError(f"unexpected Rust width results: {original_diff}")
    # Mutate only the narrow char entry point, leaving CJK and string controls intact.
    tables = library["src/tables.rs"]
    boundary = rb"else if c >= '\u{A0}'"
    if tables.count(boundary) != 2:
        raise ValueError("pinned narrow/CJK boundary changed")
    mutated = tables.replace(boundary, boundary.replace(b">=", b">"), 1)
    mutant_diff = observe({**library, "src/tables.rs": mutated}, cases)
    if mutant_diff != {"char:a0": (-1, 1)}:
        raise ValueError(f"unexpected mutant disagreements: {mutant_diff}")
    return {"repository": "unicode-rs/unicode-width", "commit": REVISION, "files": rows,
            "source_bytes": sum(row["bytes"] for row in rows),
            "behavior": {"profile": "Rust 2021, cjk feature", "widths_per_input": 2,
                         "scalar_inputs": len(SCALARS), "string_inputs": len(STRINGS),
                         "baseline_disagreements": original_diff,
                         "mutation_table_sha256": sha256(mutated).hexdigest(),
                         "mutation_disagreements": mutant_diff, "negative_width_means": "None"}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    print(json.dumps(qualify(parser.parse_args().checkout), indent=2, sort_keys=True))
# ratios: loc_comments=103:7 imports_exports=8:2 calls_definitions=52:3

# ratios: loc_comments=74:3 imports_exports=6:1 calls_definitions=39:4
"""Compile complete TS originals, emissions and mutants; compare process bytes."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from typescript_gonol.byte_stream import read, write


FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "stream" / "normalize.ts"


class TypeScriptStreams(unittest.TestCase):
    def test_process_bytes_and_seeded_order(self):
        source = FIXTURE.read_text(encoding="utf-8")
        ops = read(source)
        self.assertEqual(ops, (("lower",), ("replace", 32, 45)))

        # Replacing 'a' exposes ordering: 'A' lowercases to 'a' only before replacement.
        mutated = source.replace("=== 32 ? 45", "=== 97 ? 0")
        self.assertNotEqual(read(mutated), ops)
        cases = {
            "original": (source, lambda b: b.lower().replace(b" ", b"-")),
            "emitted": (write(ops), lambda b: b.lower().replace(b" ", b"-")),
            "mutated": (mutated, lambda b: b.lower().replace(b"a", b"\0")),
            "reversed": (write(tuple(reversed(read(mutated)))), lambda b: b.replace(b"a", b"\0").lower()),
            "upper": (write((("replace", 255, 120), ("upper",))), lambda b: b.replace(b"\xff", b"x").upper()),
            "identity": (write(()), lambda b: b),
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Exercise Node's documented CommonJS target regardless of the enclosing directory.
            (root / "package.json").write_text('{"type":"commonjs"}', encoding="utf-8")
            files = []
            for name, (text, _) in cases.items():
                path = root / (name + ".ts")
                path.write_text(text, encoding="utf-8")
                self.assertEqual(read(write(read(text))), read(text))
                files.append(str(path))
            subprocess.run([os.environ.get("TSC", "tsc"), "--target", "ES2022", "--module", "commonjs",
                            "--strict", "--noEmitOnError", "--outDir", "build", *files], cwd=root, check=True)
            for name, (_, expected) in cases.items():
                for data in (b"", bytes(range(256)), b"AA aa--\x00\xff \n" * 8192):
                    with self.subTest(name=name, length=len(data)):
                        result = subprocess.run([os.environ.get("NODE", "node"), f"build/{name}.js"], cwd=root,
                                                input=data, capture_output=True, timeout=20, check=True)
                        self.assertEqual((result.stdout, result.stderr), (expected(data), b""))
        self.assertNotEqual(cases["mutated"][1](b"A"), cases["reversed"][1](b"A"))

    def test_complete_sources_and_callback_bindings(self):
        source = FIXTURE.read_text(encoding="utf-8")
        changes = (
            ("fd: number", "fd: string"), ("readFileSync(0)", "readFileSync(1)"),
            ("writeFileSync(1", "writeFileSync(2"), ("Uint8Array =", "any ="),
            ("payload.map", "payload.filter"), ("=== 32", "== 32"), ("? 45", "? 256"),
            (">= 65", "> 65"), ("<= 90", "<= 91"), ("+ 32", "+ 31"), ("=== 32", "=== 032"),
            (" : ch", " : NaN"), ("ch: number", "other: number"), ("const files", "const eval"),
            ("let payload", "let files"), ("payload = payload.map", "payload.map"),
            (": number =>", ": number\n=>"), ("declare function", "declare\nfunction"),
        )
        for before, after in changes:
            self.assertIn(before, source)
            with self.subTest(after=after), self.assertRaises(ValueError):
                read(source.replace(before, after))
        for text in ("console.log(1);", "export const leaked = payload;", "/*@ts-ignore*/",
                     "/// <reference path='other.ts' />", "// @ts-nocheck"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                read(source + text)

    def test_comment_line_ends_and_geometry_operands(self):
        canonical = write((("replace", 0, 255),))
        for newline in ("\r", "\n", "\r\n", "\u2028", "\u2029"):
            with self.subTest(newline=newline):
                self.assertEqual(read("// first line" + newline + canonical), read(canonical))
                with self.assertRaises(ValueError):
                    read(canonical + "// still a comment" + newline + "console.log(1);")
                with self.assertRaisesRegex(ValueError, "line break before arrow"):
                    read(canonical.replace(": number =>", ": number // comment" + newline + "=>"))
        for bad in ([("lower",)], (("replace", False, 0),), (("replace", -1, 0),),
                    (("replace", 0, 256),), (("reverse",),), (["lower"],)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                write(bad)


if __name__ == "__main__":
    unittest.main()
# ratios: loc_comments=74:3 imports_exports=6:1 calls_definitions=39:4

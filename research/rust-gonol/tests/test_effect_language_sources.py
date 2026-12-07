# ratios: loc_comments=22:134 imports_exports=7:2 calls_definitions=85:9
"""Check hand-written source, native output and source admission for the byte effect graph."""
from pathlib import Path
import subprocess
import tempfile
import unittest

from java_gonol import effect_order as java
from typescript_gonol import effect_order as typescript
from rust_gonol import ruby_effect_order as ruby, fortran_effect_order as fortran


# These bodies are written independently of the emitter. The final write uses
# both earlier return values and proves that subtracting is not commutative.
_BODY = {
    java: """int seen = put(take());
             put(diff(seen, put(take())));\n""",
    typescript: """const seen = put(take());
                   put(diff(seen, put(take())));\n""",
    ruby: """seen = put(take())
put(diff(seen, put(take())))
""",
    fortran: """  integer(c_int) :: byte, seen, next, other, result
  byte = take()
  seen = put(byte)
  next = take()
  other = put(next)
  result = put(diff(seen, other))
""",
}
_GRAPH = (("take",), ("put", 0), ("take",), ("put", 2), ("diff", 1, 3), ("put", 4))
_TOOLS = {
    java: ("src.java", ("javac", "src.java"), ("java", "ByteProgram")),
    typescript: ("src.ts", ("tsc", "--strict", "--noEmitOnError", "--target", "ES2022",
                            "--module", "commonjs", "src.ts"), ("node", "src.js")),
    ruby: ("src.rb", (), ("ruby", "src.rb")),
    fortran: ("src.f90", ("gfortran", "-std=f2018", "-O2", "src.f90", "-o", "src"), ("./src",)),
}


def source(module, body):
    return module._START + body + module._END


class EffectLanguageSourceTests(unittest.TestCase):
    def test_native_source_order_and_independent_graph(self):
        for module, body in _BODY.items():
            with self.subTest(module=module.__name__), tempfile.TemporaryDirectory() as temp:
                path, build, run = _TOOLS[module]
                directory = Path(temp)
                program = source(module, body)
                self.assertEqual(module.read(program), _GRAPH)
                self.assertEqual(module.read(module.write(_GRAPH)), _GRAPH)
                (directory / path).write_text(program, encoding="utf-8")
                if build:
                    subprocess.run(build, cwd=temp, check=True, capture_output=True, timeout=30)
                for data, expected in ((b"", b"\x00\x00\x00"), (b"\xff", b"\xff\x00\xff"),
                                       (b"\x00\xff", b"\x00\xff\x01"), (b"ABcd", b"AB\xff")):
                    result = subprocess.run(run, cwd=temp, input=data, check=True, capture_output=True,
                                            timeout=15)
                    self.assertEqual((result.stdout, result.stderr), (expected, b""))

    def test_all_octets_cross_native_byte_interfaces(self):
        # Consume every input byte, so the signed-byte boundary is exercised
        # for both input and output, including the Fortran POSIX ABI.
        operations = [("literal", 129)]
        for _ in range(256):
            index = len(operations)
            operations.extend((("take",), ("diff", index, 0), ("put", index + 1)))
        data = bytes(range(256))
        expected = bytes((byte - 129) % 256 for byte in data)
        for module, (path, build, run) in _TOOLS.items():
            with self.subTest(module=module.__name__), tempfile.TemporaryDirectory() as temp:
                program = module.write(tuple(operations))
                self.assertEqual(module.read(program), tuple(operations))
                (Path(temp) / path).write_text(program, encoding="utf-8")
                if build:
                    subprocess.run(build, cwd=temp, check=True, capture_output=True, timeout=60)
                result = subprocess.run(run, cwd=temp, input=data, check=True, capture_output=True,
                                        timeout=15)
                self.assertEqual((result.stdout, result.stderr), (expected, b""))

    def test_large_java_keeps_values_and_effects_across_native_method_boundaries(self):
        size = java._BLOCK_SIZE
        # The second read occupies the previous block's last slot. Both
        # observations must remain available to the first subtraction and
        # to the final write several classes later.
        graph = ((("take",),) + (("put", 0),) * (size - 2)
                 + (("take",), ("diff", 0, size - 1), ("put", size))
                 + (("put", 0),) * (9000 - size)
                 + (("put", size),))
        program = java.write(graph)
        self.assertEqual(java.read(program), graph)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "Large.java"
            path.write_text(program, encoding="utf-8")
            subprocess.run(["javac", path.name], cwd=temp, check=True, capture_output=True, timeout=45)
            expected = b"\xf1" * (size - 2) + b"%" + b"\xf1" * (9000 - size) + b"%"
            result = subprocess.run(["java", "-Xss256k", "ByteProgram"], cwd=temp, input=b"\xf1\xcc",
                                    check=True, capture_output=True, timeout=20)
            self.assertEqual((result.stdout, result.stderr), (expected, b""))

        for old, new in (("return new ByteBlock1();", "return null;"),
                         (f"new int[{size}]", "new int[1]"),
                         ("ByteBlock0.values[0]", "ByteBlock9.values[0]")):
            self.assertIn(old, program)
            with self.subTest(mutation=new), self.assertRaises(ValueError):
                java.read(program.replace(old, new, 1))

    def test_oversized_flat_java_has_no_executable_admission(self):
        declarations = "".join(f"        int out{i} = put(first);\n" for i in range(9000))
        program = source(java, "        int first = take();\n" + declarations)
        with self.assertRaisesRegex(ValueError, "single Java main"):
            java.read(program)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "Flat.java"
            path.write_text(program, encoding="utf-8")
            result = subprocess.run(["javac", "-XDrawDiagnostics", path.name], cwd=temp,
                                    capture_output=True, timeout=45)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b"compiler.err.limit.code", result.stderr)

    def test_fortran_explicit_literal_kinds_and_call_binding(self):
        body = """  integer(c_int) :: x, v255_c_int, out
  v255_c_int = 002
  x = diff((00_c_int), v255_c_int)
  out = put(x)
"""
        program = source(fortran, body)
        expected = (("literal", 2), ("literal", 0), ("diff", 1, 0), ("put", 2))
        self.assertEqual(fortran.read(program), expected)
        with tempfile.TemporaryDirectory() as temp:
            (Path(temp) / "src.f90").write_text(program, encoding="utf-8")
            subprocess.run(["gfortran", "-std=f2018", "-fdefault-integer-8", "src.f90", "-o", "src"],
                           cwd=temp, check=True, capture_output=True, timeout=30)
            result = subprocess.run(["./src"], cwd=temp, check=True, capture_output=True, timeout=15)
            self.assertEqual((result.stdout, result.stderr), (b"\xfe", b""))
        with self.assertRaisesRegex(ValueError, "_c_int"):
            fortran.read(program.replace("00_c_int", "0"))

    def test_source_boundaries(self):
        for module, body in _BODY.items():
            with self.subTest(module=module.__name__):
                with self.assertRaises(ValueError):
                    module.read(source(module, body.replace("diff(seen,", "diff(missing,")))
                with self.assertRaises(ValueError):
                    module.read(source(module, body) + "put(88)\n")
                with self.assertRaises(ValueError):
                    token = "256_c_int" if module is fortran else "255"
                    module.read(source(module, body).replace(token, "253"))

    def test_native_syntax_and_binding_rules(self):
        invalid = {
            java: ("int args = take(); put(args);", "int int = take(); put(int);",
                   "int seen = 0; int seen = 1; put(seen);", "(put(1));"),
            typescript: ("const eval = take(); put(eval);", "const a = 1\nput(a);",
                         "const v: string = 2; put(v);", "put(01);"),
            ruby: ("seen = take ()\nput(seen)\n", "end = take()\nput(end)\n",
                   "x = 1\nx = 2\nput(x)\n"),
            fortran: ("integer(c_int) :: v\nv = diff(put(1), put(2))\n",
                      "integer(c_int) :: v\nv = put(v)\n",
                      "integer(c_int) :: seen\nunbound = put(1)\n",
                      "integer(c_int) :: v\nv = put(1)\ninteger(c_int) :: next\n",
                      "integer(c_int) :: v, V\nv = put(1)\n"),
        }
        for module, cases in invalid.items():
            for body in cases:
                with self.subTest(module=module.__name__, body=body), self.assertRaises(ValueError):
                    module.read(source(module, body + "\n"))


if __name__ == "__main__":
    unittest.main()
# ratios: loc_comments=22:134 imports_exports=7:2 calls_definitions=85:9

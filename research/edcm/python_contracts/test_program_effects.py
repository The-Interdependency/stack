"""Observable effect, refusal and exception witnesses for the program profile.

These literal programs have independently specified outcomes. They do not
import or execute inspected source in the host interpreter.
"""
import errno
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from research.edcm.python_contracts.profile import Unsupported
from research.edcm.python_contracts.program_runtime import (
    InputFailure, ProcessEnvironment, ProgramRuntime, StreamFailure,
)
from research.edcm.python_contracts.program_semantics import execute_program


def run(source, **environment):
    return execute_program(source, ProcessEnvironment(argv=("program.py",), **environment))


class ProgramEffectTests(unittest.TestCase):
    def test_stdin_is_consumed_once_and_every_output_byte_is_retained(self):
        source = """import sys
first = sys.stdin.buffer.read()
second = sys.stdin.buffer.read()
sys.stdout.buffer.write(first)
sys.stdout.buffer.write(second)
"""
        result = run(source, stdin=b"a\x00\xff\r\n")
        self.assertEqual((result["exit_code"], result["stdout"], result["stderr"]), (0, b"a\x00\xff\r\n", b""))
        reads = [e for e in result["effects"] if e["kind"] == "read" and e.get("stream") == "stdin"]
        self.assertEqual([e["data"] for e in reads], [b"a\x00\xff\r\n", b""])
        self.assertEqual([e["size"] for e in reads], [5, 0])

    def test_path_reads_are_declared_inputs_and_never_host_files(self):
        source = """from pathlib import Path as Source
import sys as io
io.stdout.buffer.write(Source('study.json').read_bytes())
"""
        with patch("builtins.open", side_effect=AssertionError("host open forbidden")), \
                patch.object(Path, "read_bytes", side_effect=AssertionError("host read forbidden")):
            result = run(source, files={"study.json": b"declared"})
        self.assertEqual(result["stdout"], b"declared")
        reads = [e for e in result["effects"] if e["kind"] == "read"]
        self.assertEqual([(e["requested"], e["data"]) for e in reads], [("study.json", b"declared")])
        self.assertEqual(reads[0]["path"], "/work/study.json")
        with tempfile.TemporaryDirectory() as temp:
            host = Path(temp) / "unprovided.json"
            host.write_bytes(b"must not enter the program")
            missing = run("from pathlib import Path\nPath(" + repr(str(host)) + ").read_bytes()")
        self.assertEqual(missing["termination"]["kind"], "exception")
        self.assertEqual(missing["termination"]["type"], "FileNotFoundError")
        self.assertNotIn(b"must not enter the program", missing["stdout"])

    def test_module_initialization_is_ordered_and_definitions_are_not_hoisted(self):
        called_too_soon = run("import sys\nsys.stdout.buffer.write(later())\ndef later(): return b'ok'")
        self.assertEqual(called_too_soon["termination"]["type"], "NameError")
        self.assertEqual(called_too_soon["stdout"], b"")
        initialized = run("import sys\nprefix = b'a'\ndef value(): return prefix\nsys.stdout.buffer.write(value())")
        self.assertEqual(initialized["stdout"], b"a")

    def test_path_parent_components_must_exist_and_be_directories(self):
        for path, files, error in (("missing/../b", {"b": b"yes"}, "FileNotFoundError"),
                                  ("regular/../b", {"regular": b"file", "b": b"yes"}, "NotADirectoryError")):
            source = "from pathlib import Path\nimport sys\nsys.stdout.buffer.write(Path(" + repr(path) + ").read_bytes())"
            with self.subTest(path=path):
                result = run(source, files=files)
                self.assertEqual(result["stdout"], b"")
                self.assertEqual(result["termination"]["type"], error)

    def test_two_runs_have_fresh_streams_globals_and_input_snapshots(self):
        source = "import sys\nsys.stdout.buffer.write(sys.stdin.buffer.read())"
        env = ProcessEnvironment(argv=("program.py",), stdin=b"first", files={"x": b"original"})
        first = execute_program(source, env)
        first["effects"].clear()
        second = execute_program(source, env)
        self.assertEqual(second["stdout"], b"first")
        self.assertTrue(second["effects"])
        self.assertEqual(env.files["x"], b"original")

    def test_json_callback_runs_interpreted_for_nested_objects_bottom_up(self):
        source = """import json
import sys
def hook(pairs):
    sys.stdout.buffer.write(str(pairs[0][0]).encode('ascii'))
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate')
        result[key] = value
    return result
json.loads('{"outer":{"inner":1}}', object_pairs_hook=hook)
"""
        result = run(source)
        self.assertEqual((result["exit_code"], result["stdout"]), (0, b"innerouter"))
        broken = run(source.replace('"inner":1', '"inner":1,"inner":2'))
        self.assertEqual(broken["termination"]["type"], "ValueError")
        self.assertEqual(broken["stdout"], b"inner")

    def test_decode_failure_is_an_observable_exception_and_replacement_is_explicit(self):
        source = """import sys
try:
    value = sys.stdin.buffer.read().decode('utf-8')
    sys.stdout.buffer.write(value.encode('utf-8'))
except ValueError:
    sys.stderr.buffer.write(b'invalid')
    raise SystemExit(2)
"""
        strict = run(source, stdin=b"a\xffb")
        self.assertEqual((strict["exit_code"], strict["stdout"], strict["stderr"]), (2, b"", b"invalid"))
        replacement = run(source.replace("decode('utf-8')", "decode('utf-8', errors='replace')"), stdin=b"a\xffb")
        self.assertEqual((replacement["exit_code"], replacement["stdout"], replacement["stderr"]),
                         (0, b"a\xef\xbf\xbdb", b""))

    def test_json_keyword_only_options_cannot_be_supplied_positionally(self):
        for call in ("json.dumps({'x': 1}, 2)", "json.loads('{\"x\":1}', hook)"):
            source = "import json\ndef hook(pairs): return {}\n" + call
            with self.subTest(call=call):
                result = run(source)
                self.assertEqual(result["exit_code"], 1)
                self.assertEqual(result["termination"]["type"], "TypeError")

    def test_declared_utf8_text_stream_error_handlers_preserve_python_surrogates(self):
        source = r'''import json
import sys
text = json.loads('"\\udcff"')
sys.stdout.write(text)
sys.stderr.write(text)
'''
        result = run(source)
        self.assertEqual((result["exit_code"], result["stdout"], result["stderr"]), (0, b"\xff", b"\\udcff"))

    def test_input_failure_can_be_handled_without_fabricating_input(self):
        source = """import sys
try:
    sys.stdout.buffer.write(sys.stdin.buffer.read())
except OSError:
    sys.stderr.buffer.write(b'read failed')
    raise SystemExit(2)
"""
        result = run(source, stdin=b"unavailable", stdin_failure=InputFailure(errno.EIO))
        self.assertEqual((result["exit_code"], result["stdout"], result["stderr"]), (2, b"", b"read failed"))
        self.assertTrue(any(e["kind"] == "read_error" for e in result["effects"]))
        self.assertFalse(any(e["kind"] == "read" for e in result["effects"]))

    def test_partial_write_is_not_reported_as_a_complete_write(self):
        source = """import sys
try:
    sys.stdout.buffer.write(b'abcde')
except OSError:
    sys.stderr.buffer.write(b'write failed')
    raise SystemExit(1)
"""
        result = run(source, stdout_failure=StreamFailure(errno.EIO, after_bytes=2))
        self.assertEqual((result["exit_code"], result["stdout"], result["stderr"]), (1, b"ab", b"write failed"))
        self.assertTrue(any(e["kind"] == "write_error" for e in result["effects"]))

    def test_stream_flush_failure_is_distinct_from_successful_write(self):
        source = """import sys
sys.stdout.buffer.write(b'written')
try:
    sys.stdout.buffer.flush()
except OSError:
    sys.stderr.buffer.write(b'flush failed')
    raise SystemExit(1)
"""
        result = run(source, stdout_failure=StreamFailure(errno.EIO, operation="flush"))
        # The configured failure persists through interpreter shutdown. A
        # caught explicit flush does not make finalization succeed, and bytes
        # accepted by the buffer have not necessarily reached its destination.
        self.assertEqual((result["exit_code"], result["stdout"], result["stderr"]), (120, b"", b"flush failed"))
        self.assertGreaterEqual(sum(e["kind"] == "flush_error" for e in result["effects"]), 2)
        self.assertTrue(any(e["kind"] == "write" and e.get("data") == b"written" for e in result["effects"]))


class ProgramControlFlowTests(unittest.TestCase):
    def test_admitted_exception_values_remain_available_inside_their_handler(self):
        for kind, wanted in (("RuntimeError", b"x"), ("KeyError", b"'x'"),
                             ("NameError", b"x"), ("SystemExit", b"x")):
            source = ("import sys\ntry:\n    raise " + kind + "('x')\nexcept " + kind
                      + " as error:\n    sys.stdout.buffer.write(str(error).encode('ascii'))")
            with self.subTest(kind=kind):
                result = run(source)
                self.assertEqual((result["exit_code"], result["stdout"]), (0, wanted))

    def test_except_target_is_deleted_at_module_and_function_scope(self):
        body = """try:
    raise ValueError('old')
except ValueError as error:
    sys.stdout.buffer.write(str(error).encode('ascii'))
sys.stdout.buffer.write(str(error).encode('ascii'))
"""
        module = run("import sys\n" + body)
        self.assertEqual(module["stdout"], b"old")
        self.assertEqual(module["termination"]["type"], "NameError")
        function = run("import sys\ndef f():\n" + "\n".join("    " + line for line in body.splitlines()) + "\nf()")
        self.assertEqual(function["stdout"], b"old")
        self.assertEqual(function["termination"]["type"], "UnboundLocalError")

    def test_finally_runs_on_return_and_can_replace_it(self):
        source = """import sys
def f():
    try:
        return b'old'
    finally:
        sys.stdout.buffer.write(b'cleanup:')
        return b'new'
sys.stdout.buffer.write(f())
"""
        result = run(source)
        self.assertEqual((result["exit_code"], result["stdout"]), (0, b"cleanup:new"))

    def test_finally_preserves_prior_exception_until_replaced(self):
        source = """import sys
try:
    raise ValueError('first')
finally:
    sys.stdout.buffer.write(b'cleanup')
"""
        original = run(source)
        self.assertEqual(original["stdout"], b"cleanup")
        self.assertEqual((original["termination"]["type"], original["termination"]["message"]),
                         ("ValueError", "first"))
        changed = run(source + "    raise TypeError('second')\n")
        self.assertEqual((changed["termination"]["type"], changed["termination"]["message"]),
                         ("TypeError", "second"))

    def test_try_else_runs_only_without_exception_and_bare_raise_keeps_the_error(self):
        source = """import sys
try:
    raise ValueError('held')
except ValueError:
    sys.stdout.buffer.write(b'handler')
    raise
else:
    sys.stdout.buffer.write(b'else')
finally:
    sys.stdout.buffer.write(b'finally')
"""
        raised = run(source)
        self.assertEqual(raised["stdout"], b"handlerfinally")
        self.assertEqual((raised["termination"]["type"], raised["termination"]["message"]),
                         ("ValueError", "held"))
        normal = run(source.replace("raise ValueError('held')", "pass"))
        self.assertEqual((normal["exit_code"], normal["stdout"]), (0, b"elsefinally"))

    def test_sys_exit_is_not_swallowed_by_ordinary_exception_handler(self):
        source = """import sys
try:
    raise SystemExit(3)
except ValueError:
    sys.stdout.buffer.write(b'wrong handler')
finally:
    sys.stderr.buffer.write(b'cleanup')
"""
        result = run(source)
        self.assertEqual((result["exit_code"], result["stdout"], result["stderr"]), (3, b"", b"cleanup"))
        self.assertEqual(result["termination"], {"kind": "exit", "code": 3})


class ProgramRefusalTests(unittest.TestCase):
    def test_unsupported_untaken_and_uncalled_operations_refuse_before_effects(self):
        suffixes = (
            "if False:\n    import os\n",
            "if False:\n    open('outside')\n",
            "def unused():\n    return eval('1')\n",
            "if False:\n    sys.modules\n",
            "if False:\n    sys.stdout.__class__\n",
            "def unused(x):\n    x.append(1)\n",
            "def unused(d):\n    d['x'] = 1\n",
            "def unused():\n    while False:\n        pass\n",
            "from pathlib import Path\nif False:\n    Path('x').write_bytes(b'no')\n",
        )
        for suffix in suffixes:
            with self.subTest(suffix=suffix), patch.object(ProgramRuntime, "call",
                    side_effect=AssertionError("unsupported source reached effect dispatch")):
                with self.assertRaises(Unsupported):
                    run("import sys\nsys.stdout.buffer.write(b'premature')\n" + suffix)

    def test_hostile_environment_values_do_not_dispatch_user_objects(self):
        class Hostile:
            def __bytes__(self):
                raise AssertionError("hostile bytes conversion")
            def __str__(self):
                raise AssertionError("hostile string conversion")
            def __iter__(self):
                raise AssertionError("hostile iteration")
        for kwargs in ({"stdin": Hostile()}, {"files": {"x": Hostile()}}, {"argv": ("program.py", Hostile())}):
            with self.subTest(field=next(iter(kwargs))):
                with self.assertRaises((Unsupported, TypeError, ValueError)):
                    env = ProcessEnvironment(**kwargs)
                    execute_program("import sys\nsys.stdin.buffer.read()", env)

    def test_original_function_profile_keeps_its_existing_import_refusal(self):
        from research.edcm.python_contracts.semantics import prepare
        with self.assertRaises(Unsupported):
            prepare("import json\ndef f(): return 1", "f")

    def test_duplicate_parameters_are_invalid_source_even_when_the_function_is_unused(self):
        with self.assertRaises(Unsupported):
            run("def unused(value, value): return value")

    def test_resource_refusal_is_not_a_catchable_program_exception(self):
        source = """import json
import sys
try:
    json.loads(sys.stdin.buffer.read().decode('utf-8'))
except BaseException:
    sys.stdout.buffer.write(b'concealed refusal')
finally:
    sys.stdout.buffer.write(b'after refusal')
"""
        # A tiny byte stream can request an integer outside the admitted value
        # domain. Refusal cannot be converted into a successful script outcome.
        with self.assertRaises(Unsupported):
            run(source, stdin=str(1 << 256).encode("ascii"))

    def test_unexpected_adapter_failure_cannot_be_caught_as_program_success(self):
        source = """import json
import sys
try:
    json.loads('{}')
except BaseException:
    sys.stdout.buffer.write(b'concealed instrument defect')
finally:
    sys.stderr.buffer.write(b'after instrument defect')
"""
        with patch.object(ProgramRuntime, "_loads", side_effect=AssertionError("instrument defect")):
            with self.assertRaisesRegex(AssertionError, "instrument defect"):
                run(source)


if __name__ == "__main__":
    unittest.main()

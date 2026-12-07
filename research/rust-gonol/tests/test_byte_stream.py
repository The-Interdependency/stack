# ratios: loc_comments=22:58 imports_exports=10:1 calls_definitions=42:4
"""Execute two independently authored streaming files and their translated sources."""
import contextlib
from io import StringIO
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest

from rust_gonol import byte_stream, native_program
from rust_gonol.__main__ import main


NORMALIZE = Path(__file__).resolve().parents[1] / "fixtures/source_files/normalize.py"
RUST = """//// Convert incoming bytes — retain their order.
use std::io::{self, Read, Write};
fn main() {
    let mut message = Vec::new();
    io::stdin().read_to_end(&mut message).unwrap();
    for ch in &mut message {
        if *ch == 120 { *ch = 65; }
    }
    message.make_ascii_lowercase();
    io::stdout().write_all(&message).unwrap();
}
"""


class StreamPrograms(unittest.TestCase):
    def test_run_independent_sources_through_the_file_command(self):
        payloads = [b"", bytes(range(256)), b"Extra Space\n\x00xxx\xff"]
        normalize = NORMALIZE.read_text(encoding="utf-8")

        def lower_hyphen(data):
            return data.lower().replace(b" ", b"-")

        # CPython normalizes this legal identifier to "if" after recognizing keywords.
        examples = ((normalize, "py", lower_hyphen),
                    (normalize.replace("payload", "ｉｆ"), "py", lower_hyphen),
                    (RUST, "rs", lambda b: b.replace(b"x", b"A").lower()))
        for source, suffix, expected in examples:
            with self.subTest(suffix=suffix), tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp)
                before = folder / ("source." + suffix)
                after = folder / ("translated.rs" if suffix == "py" else "translated.py")
                back = folder / ("returned." + suffix)
                before.write_text(source, encoding="utf-8")
                with contextlib.redirect_stdout(StringIO()):
                    main(["translate", str(before), str(after)])
                    main(["translate", str(after), str(back)])
                commands = []
                for path in (before, after, back):
                    if path.suffix == ".rs":
                        exe = path.with_suffix("")
                        subprocess.run([os.environ.get("RUSTC", "rustc"), "--edition=2021", "-Dwarnings",
                                        str(path), "-o", str(exe)], check=True)
                        commands.append([str(exe)])
                    else:
                        commands.append([sys.executable, "-I", str(path)])
                for payload in payloads:
                    for command in commands:
                        observation = subprocess.run(command, input=payload, capture_output=True, check=True)
                        self.assertEqual(observation.stdout, expected(payload))
                        self.assertEqual(observation.stderr, b"")

    def test_shared_order_changes_the_result_on_a_concrete_byte(self):
        forward = byte_stream.read(RUST, source_language="rust")
        reverse = tuple(reversed(forward))
        for ops, expected in ((forward, b"a"), (reverse, b"A")):
            receipt = byte_stream.semantic_receipt(ops)
            self.assertEqual(byte_stream.recover_semantic(receipt), ops)
            program = native_program.emit(receipt, target_language="python")
            result = subprocess.run([sys.executable, "-I", "-c", program], input=b"x",
                                    capture_output=True, check=True)
            self.assertEqual(result.stdout, expected)

    def test_refuse_unrecognized_operations_trailing_effects_and_nonbyte_constants(self):
        source = NORMALIZE.read_text()
        alterations = ((source.replace(".lower()", ".strip()"), "python"),
                       (source + "print('done')\n", "python"),
                       (source.replace('b" "', 'b"  "'), "python"),
                       (RUST.replace("120", "256"), "rust"),
                       (RUST.replace("write_all", "write"), "rust"),
                       ("// \u202e\n" + RUST, "rust"),
                       (RUST + "fn extra() {}", "rust"))
        for altered, language in alterations:
            with self.subTest(language=language), self.assertRaises(ValueError):
                byte_stream.read(altered, source_language=language)
# ratios: loc_comments=22:58 imports_exports=10:1 calls_definitions=42:4

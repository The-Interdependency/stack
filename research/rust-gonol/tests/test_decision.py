# ratios: loc_comments=140:7 imports_exports=11:3 calls_definitions=81:11
"""Independent requirements for the positional Rust decision profile and its replay."""
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from rust_gonol import construct, evaluate_decision, replay
from rust_gonol.__main__ import main
from uchc_halving import replay_closed


SOURCE = b"""pub fn classify(width: usize, height: usize) -> (&'static str, &'static str) {
    if height > 1 { ("tall", "height") }
    else if width == 7 { ("seven", "width") }
    else { ("other", "neither") }
}
"""


def build(source=SOURCE, bits=64):
    return construct(source, source_id="decision.rs", decision=True, usize_bits=bits)


def reseal(record):
    """Apply the public envelope hash after editing a record, as a corruption control."""
    del record["receipt"]
    payload = json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    record["receipt"] = sha256(payload.encode("ascii")).hexdigest()


class DecisionTests(unittest.TestCase):
    def test_positional_binding_precedence_and_exact_typed_returns(self):
        record = build()
        for args, result in (
            ([7, 1], ("seven", "width")),
            ([1, 7], ("tall", "height")),
            ([7, 2], ("tall", "height")),  # Both guards hold. The first one wins.
            ([1, 1], ("other", "neither")),
            ([0, 0], ("other", "neither")),
        ):
            with self.subTest(args=args):
                self.assertEqual(evaluate_decision(record, args), result)

    def test_decision_replay_keeps_physical_source_and_instance_identity(self):
        raw = b"\xef\xbb\xbf#!/rust\r\n" + SOURCE.replace(b"\n", b"\r\n")
        record = build(raw)
        loaded = json.loads(json.dumps(record, ensure_ascii=True))
        self.assertEqual(replay(loaded, original=raw), raw)
        self.assertEqual(evaluate_decision(loaded, (1, 7)), ("tall", "height"))
        alternate = construct(raw, source_id="alternate.rs", decision=True, usize_bits=64)
        self.assertNotEqual(record["receipt"], alternate["receipt"])
        with self.assertRaises(ValueError):
            replay(loaded, original=SOURCE)

    def test_source_addresses_link_each_read_to_its_parameter_declaration(self):
        raw = SOURCE.replace(b"if height", "// long-armed 🦀\r\n    if height".encode())
        source = raw.decode()
        function = build(raw)["decision_function"]
        spans = function["token_spans"]

        def spelling(token):
            return "".join(source[start:end] for start, end in spans[token])

        self.assertEqual([spelling(p["declaration"]) for p in function["parameters"]],
                         ["width", "height"])
        for index, expected in ((0, "height"), (1, "width")):
            guard = function["branches"][index]["guard"]
            parameter = function["parameters"][guard["parameter"]]
            self.assertEqual(parameter["declaration"], guard["declaration"])
            self.assertLess(guard["declaration"], guard["read"])
            self.assertEqual(spelling(guard["read"]), expected)
            self.assertEqual(spelling(guard["declaration"]), expected)
        self.assertIsNone(function["branches"][-1]["guard"])
        frame = replay_closed(function["closed"])
        self.assertEqual("".join(frame.recover()), "".join(map(spelling, range(len(spans)))))

    def test_width_arity_and_argument_types(self):
        for width in (16, 32, 64):
            record = build(bits=width)
            self.assertEqual(evaluate_decision(record, [7, 2**width - 1]), ("tall", "height"))
            for bad in ([7, 2**width], [], [7], [7, 0, 1], [True, 0], [7, -1], [7, 1.0],
                        [7, "1"], {"width": 7, "height": 1}):
                with self.subTest(width=width, bad=bad), self.assertRaises(ValueError):
                    evaluate_decision(record, bad)
        for width in (0, 8, 128, True, 64.0):
            with self.subTest(width=width), self.assertRaises(ValueError):
                build(bits=width)
        raw = SOURCE.replace(b"height > 1", b"height > 65536")
        with self.assertRaises(ValueError):
            build(raw, bits=16)
        self.assertEqual(evaluate_decision(build(raw, bits=32), [0, 65537]), ("tall", "height"))

    def test_whole_source_admission_includes_untaken_branches(self):
        changes = (
            (b"height: usize", b"None: usize"),       # prelude variant pattern
            (b"height: usize", b"width: usize"),      # duplicate parameter
            (b"height > 1", b"depth > 1"),            # undeclared binding
            (b"width: usize", b"width: isize"),       # unsupported parameter type
            (b'("other", "neither")', b'("other",)'), # incorrect return arity
            (b'("other", "neither")', b'("other", 1)'),  # wrong return type
            (b'("other", "neither")', b'unknown()'),  # untaken source must still be admitted
            (b'else { ("other", "neither") }', b''),
            (b'("other", "neither")', b'("other", "neither");'),  # returns unit
        )
        for old, new in changes:
            raw = SOURCE.replace(old, new)
            with self.subTest(old=old, new=new), self.assertRaises(ValueError):
                build(raw)
        for extra in (b'\nfn extra() {}', b'@'):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                build(SOURCE + extra)

    def test_resealed_semantic_edits_fail_both_replay_and_evaluation(self):
        record = build()
        for change in (
            lambda f: f["branches"][0]["guard"].update(parameter=0),
            lambda f: f["branches"][0]["result"].reverse(),
            lambda f: f["branches"].reverse(),
            lambda f: f["parameters"].reverse(),
        ):
            corrupted = deepcopy(record)
            change(corrupted["decision_function"])
            reseal(corrupted)
            with self.assertRaises(ValueError):
                replay(corrupted)
            with self.assertRaises(ValueError):
                evaluate_decision(corrupted, [7, 1])

    def test_legacy_wire_receipts_and_profile_separation(self):
        raw = b"pub fn value() -> u32 { 7 }"
        # Measured on the unchanged Stack source before introducing the new profile.
        for bindings, receipt in (
            (False, "e1f422d8ad1baaca10f9ca8c294ed58e3c5f983ba5f708a5970f62cb4a68ecb4"),
            (True, "e58f2f498987ec255ce6bff120fe70d51acb453627cc80a10c5971ed470d4ce9"),
        ):
            record = construct(raw, source_id="legacy.rs", bindings=bindings)
            self.assertEqual(record["receipt"], receipt)
            self.assertEqual(replay(record, original=raw), raw)
            with self.assertRaises(ValueError):
                evaluate_decision(record, [])
        with self.assertRaises(ValueError):
            construct(SOURCE, source_id="decision.rs", decision=True, bindings=True, usize_bits=64)


    def test_public_cli_requires_width_and_reads_verified_decision(self):
        with TemporaryDirectory() as tmp, redirect_stderr(StringIO()):
            root = Path(tmp)
            source = root / "classify.rs"
            artifact = root / "decision.json"
            source.write_bytes(SOURCE)
            build_args = ["build", str(source), str(artifact), "--decision"]
            with self.assertRaises(SystemExit):
                main(build_args)
            self.assertFalse(artifact.exists())
            with redirect_stdout(StringIO()):
                main([*build_args, "--usize-bits", "64"])
            output = StringIO()
            with redirect_stdout(output):
                main(["evaluate", str(artifact), "7", "1"])
            self.assertEqual(json.loads(output.getvalue()), ["seven", "width"])
            with self.assertRaises(SystemExit):
                main(["evaluate", str(artifact), "7"])
# ratios: loc_comments=140:7 imports_exports=11:3 calls_definitions=81:11

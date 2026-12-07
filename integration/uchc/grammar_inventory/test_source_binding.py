# ratios: loc_comments=119:4 imports_exports=7:2 calls_definitions=48:6
"""Offline span checks and a separately runnable native source probe."""
import argparse
import json
import unittest

from .geometry import close_binding
from .source_binding import _grammar_bindings, _parts, _source_span, bind_source, replay_source
from .sources import PINS, load_grammar
from .witnesses import WitnessError


class SourceBindingTests(unittest.TestCase):
    def test_empty_reversed_partial_utf8_and_boolean_offsets(self):
        source = "𝛑".encode()
        for start, end in [(0, 0), (2, 1), (-1, 2), (0, 5), (True, 4), (0, 1)]:
            with self.subTest(start=start, end=end), self.assertRaises(ValueError):
                _source_span(source, start, end)
        self.assertEqual(_source_span(source, 0, 4), "𝛑")

    def test_chunked_complete_input_remains_lossless(self):
        source = "x𝛑" * 4000

        def unpack(value):
            if isinstance(value, str):
                self.assertLessEqual(len(value), 128)
                return value
            self.assertLessEqual(len(value), 32)
            return "".join(map(unpack, value))

        self.assertEqual(unpack(_parts(source)), source)

    def test_named_production_distinct_from_homonymous_keyword(self):
        grammar = {"name": "sample", "rules": {
            "program": {"type": "SYMBOL", "name": "header"},
            "header": {"type": "ALIAS", "value": "program", "named": False,
                       "content": {"type": "PATTERN", "value": "[pP]rogram"}},
        }}
        token = {"grammar_name": "program", "grammar_named": False,
                 "kind": "program", "named": False, "extra": False}
        parent = {"grammar_name": "header", "grammar_named": True}
        result = _grammar_bindings("sample", grammar, token, parent, None, "Program")
        self.assertIsNone(result["node_rule"])
        self.assertEqual(result["parent_local_candidates"], ["sample/rules/header"])
        self.assertEqual(len(result["grammar_entries"]), 1)
        with self.assertRaisesRegex(WitnessError, "no declared node"):
            _grammar_bindings("sample", grammar, token, None, None, "Program")


# Independent programs, with no dependency on the fixed-example vocabulary.
_NATIVE = (
    ("python", 'def π():\n    return "def"\n', "def", False, "def", "function_definition"),
    ("python", 'def π():\n    return "def"\n', "def", True, "string_content", "string"),
    ("rust", "fn π(def: u8) -> u8 { def + 2 }", "def", False, "identifier", "parameter"),
    ("c", "int value = 7;", "7", False, "number_literal", "init_declarator"),
    ("c", "int step(int i) { ++i; i++; return i; }", "++", False, "++", "update_expression"),
    ("c", "int step(int i) { ++i; i++; return i; }", "++", True, "++", "update_expression"),
    ("cpp", "int length() { return 8; }", "return", False, "return", "return_statement"),
    ("java", "class Result { int size() { return 9; } }", "return", False, "return", "return_statement"),
    ("ruby", "pattern = //", "//", False, "regex", "assignment"),
    ("ruby", "pattern = //", "/", False, "/", "regex"),
    ("typescript", 'type Marker = "type";', "type", False, "type", "type_alias_declaration"),
    ("typescript", 'type Marker = "type";', "type", True, "string_fragment", "string"),
    ("typescript", "const bytes: Uint8Array = new Uint8Array();", "Uint8Array", False,
     "type_identifier", "type_annotation"),
    ("typescript", "const bytes: Uint8Array = new Uint8Array();", "Uint8Array", True,
     "identifier", "new_expression"),
    ("fortran", "PROGRAM p\nprint *, 7\nend program p\n", "PROGRAM", False, "program", "program_statement"),
)


def qualify_sources(cache_dir, *, offline=False, ucns_source_root=None):
    options = {"offline": offline, "ucns_source_root": ucns_source_root}
    cases = []
    update_readings = []
    for lang, text, token, last, node, parent in _NATIVE:
        source, word = text.encode(), token.encode()
        start = (source.rindex if last else source.index)(word)
        record = bind_source(lang, source, start, start + len(word), cache_dir, **options)
        result = replay_source(lang, source, record, cache_dir, **options)
        if (result["source"], result["spelling"], result["node"]["kind"], result["parent_rule"]) != (
                text, token, node, parent):
            raise AssertionError(f"{lang}: exact source occurrence disagrees with the expected reading")
        if lang == "ruby" and token == "/" and result["parent_local_status"] != "ambiguous":
            raise AssertionError("Ruby delimiter aliases require a visible ambiguity")
        if lang == "c" and token == "++":
            if result["parent_local_status"] != "single-candidate":
                raise AssertionError("C update operator order did not select one candidate")
            update_readings.append(result)
        cases.append({"language": lang, "source": text, "span": result["span"], "spelling": token,
                      "node": node, "parent_rule": parent, "field": result["field"],
                      "parent_local_candidates": result["parent_local_candidates"],
                      "grammar_entries": [r["id"] for r in result["grammar_entries"]],
                      "root": record["graph"]["root"]})

    def refused(fn, match):
        try:
            fn()
        except ValueError as error:
            if match in str(error):
                return str(error)
            raise
        raise AssertionError("invalid source binding unexpectedly succeeded")

    refusals = {
        "other_source": refused(lambda: replay_source(lang, source + b" ", record, cache_dir, **options),
                                "supplied source differs"),
        "different_language": refused(lambda: replay_source("python", source, record, cache_dir, **options),
                                      "mismatch"),
        "partial_token": refused(lambda: bind_source("python", b"def abc(): pass", 0, 2, cache_dir, **options),
                                 "exact concrete syntax node"),
        "trivia_only": refused(lambda: bind_source("python", b" ", 0, 1, cache_dir, **options),
                               "exact concrete syntax node"),
    }
    prefix, postfix = update_readings
    if prefix["parent_local_candidates"] == postfix["parent_local_candidates"]:
        raise AssertionError("prefix and postfix update operators resolved to the same candidate")
    # Attach the genuine postfix grammar occurrence to the concrete prefix form. This
    # is admissible native geometry until the pinned parser challenges its role.
    swapped = {k: v for k, v in prefix.items() if k not in ("language", "source", "spelling", "pin")}
    for key in ("parent_local_candidates", "grammar_entries"):
        swapped[key] = postfix[key]
    grammar = load_grammar("c", cache_dir, offline=offline)
    bad = close_binding("c", swapped, PINS["c"], grammar=grammar,
                        occurrence_paths=[r["path"] for r in swapped["grammar_entries"]],
                        ucns_source_root=ucns_source_root)
    refusals["prefix_bound_to_postfix"] = refused(
        lambda: replay_source("c", prefix["source"].encode(), bad, cache_dir, **options),
        "disagrees with pinned parser or grammar occurrences",
    )
    return {"examples": cases, "refusals": refusals}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run fresh source binding and replay on all pinned readers")
    parser.add_argument("--cache-dir", required=True)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--ucns-source-root")
    print(json.dumps(qualify_sources(**vars(parser.parse_args())), indent=2))
# ratios: loc_comments=119:4 imports_exports=7:2 calls_definitions=48:6

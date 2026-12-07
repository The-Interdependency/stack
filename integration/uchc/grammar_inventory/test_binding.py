# ratios: loc_comments=45:5 imports_exports=8:1 calls_definitions=22:4
"""Offline entry-point refusals for concrete source bindings."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock

from .binding import close_occurrence
from .inventory import entries
from .witnesses import Anchor, ParseRefusal, Role, SiteMismatch, WitnessError, _observe, parse_source


class BindingTests(unittest.TestCase):
    def test_unwitnessed_occurrences_refuse_before_parser_io(self):
        with TemporaryDirectory() as directory:
            for language, index in (("python", -1), ("python", 5), ("python", True),
                                    ("ruby", 3), ("other-language", 0)):
                with self.subTest(language=language, index=index), self.assertRaises(WitnessError):
                    close_occurrence(language, index, directory, offline=True)
            self.assertEqual(list(Path(directory).iterdir()), [])

    def test_invalid_utf8_is_refused_before_native_parsing(self):
        with TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ParseRefusal, "invalid UTF-8 at byte 1"):
                parse_source("rust", b"a\xff", directory, offline=True)
            with self.assertRaisesRegex(ParseRefusal, "bytes"):
                parse_source("python", "def", directory, offline=True)


    def test_native_literal_must_select_its_own_unique_grammar_site(self):
        # This isolates the alignment check. Qualification also runs the actual
        # seven native parsers with ten independently valid wrong-site controls.
        token = SimpleNamespace(type="def", text=b"def", is_named=False, is_extra=False,
                                start_byte=0, end_byte=3, child_count=0)
        token.parent = SimpleNamespace(type="function_definition", children=[token],
                                       field_name_for_child=lambda index: None)
        tree = SimpleNamespace(root_node=Mock(descendant_for_byte_range=Mock(return_value=token)))
        literal = {"type": "STRING", "value": "def"}
        rules = {"function_definition": literal, "return_statement": {"type": "STRING", "value": "return"}}
        grammar = {"name": "python", "rules": rules}
        valid = Anchor("function_definition", "STRING", "def")
        unrelated = Anchor("return_statement", "STRING", "return")

        def observe(anchor):
            role = Role("function introducer", "def", 0, "def", "function_definition", (anchor,))
            return _observe(tree, b"def", role, list(entries("python", grammar)))

        self.assertEqual(observe(valid)["grammar_occurrences"], ["python/rules/function_definition"])
        with self.assertRaisesRegex(SiteMismatch, "differ from native-aligned sites"):
            observe(unrelated)

        # Two transparent expansions expose indistinguishable literal sites.
        # A claimed one cannot break this tie.
        rules["function_definition"] = {"type": "CHOICE", "members": [
            {"type": "SYMBOL", "name": "_first"}, {"type": "SYMBOL", "name": "_second"}]}
        rules["_first"] = literal
        rules["_second"] = literal
        with self.assertRaisesRegex(SiteMismatch, "expected one concrete grammar site, found 2"):
            observe(Anchor("_first", "STRING", "def"))
# ratios: loc_comments=45:5 imports_exports=8:1 calls_definitions=22:4

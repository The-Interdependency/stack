# ratios: loc_comments=27:2 imports_exports=6:2 calls_definitions=13:4
"""Check Stack's released language surface against the original physical construction."""
import unittest
from unittest.mock import patch

import uchc_construction

from . import __main__ as cli
from . import void
from .sources import PINS


class VoidConsumerTests(unittest.TestCase):
    def test_stack_imports_public_constructors_for_every_pinned_grammar(self):
        for name in void.__all__:
            self.assertIs(getattr(void, name), getattr(uchc_construction, name))
        self.assertLessEqual(set(PINS), set(uchc_construction.SUPPORTED_LANGUAGES))

    def test_physical_commands_accept_a_language_without_a_stack_grammar(self):
        for command, value in (("glyph", "a"), ("page", "ab")):
            with self.subTest(command=command), patch.object(cli, "PINS", {}):
                with patch("sys.argv", ["inventory", command, "python", value]):
                    args = cli.parse_args()
                with patch.object(cli, "emit") as emit, patch.object(cli, "load_grammar", side_effect=AssertionError):
                    cli.run(args)
                self.assertEqual(emit.call_args.args[0]["language"], "python")

    def test_original_page_and_spelling_replay(self):
        language = uchc_construction.LanguageVoid("python")
        record = language.page("an a").record()
        # Roots observed on Stack 1a5f433f before extracting the constructor.
        self.assertEqual(record["closed"]["graph"]["root"],
                         "262dcfca1d218c4d372f726bf85937c2a191f4127cce17880b60e8e563cd3940")
        self.assertEqual(void.LanguageVoid("python").replay(record).text, "an a")
        self.assertEqual(uchc_construction.spelling_slots("python", "def").receipt,
                         "6a1503b10eec49e0c0867757b1f21e8457c8ce4cdb759e973a4282653aecb4fd")
# ratios: loc_comments=27:2 imports_exports=6:2 calls_definitions=13:4

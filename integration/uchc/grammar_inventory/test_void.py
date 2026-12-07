# ratios: loc_comments=129:1 imports_exports=5:1 calls_definitions=89:10
"""Compare the language-scoped pre-input placement and entered ordinal occurrences."""
import unittest
from fractions import Fraction

from uchc_halving import closed_record, construct_sequence, replay_closed

from .sources import PINS
from .void import LanguageVoid, SPELLING_SOURCE, recover_glyph, recover_spelling_slots, spelling_slots


class VoidTests(unittest.TestCase):
    def test_total_domain_around_surrogate_hole(self):
        void = LanguageVoid("python")
        keys = iter(void)
        for start, stop in ((0, 0xD800), (0xE000, 0x110000)):
            for codepoint in range(start, stop):
                self.assertEqual(ord(next(keys)), codepoint)
        self.assertEqual(next(keys, None), None)
        self.assertEqual(len(void), 1_112_064)
        for excluded in ("", "ab", "\ud800", "\udfff"):
            with self.assertRaises((TypeError, ValueError)):
                void[excluded]
        with self.assertRaisesRegex(ValueError, "UNSUPPORTED_LANGUAGE"):
            LanguageVoid("unlisted")

    def test_scoped_void_addresses_and_empty_page(self):
        for language in PINS:
            with self.subTest(language=language):
                void = LanguageVoid(language)
                page = void.page()
                for char in ("\0", " ", "a", "\t", "\ud7ff", "\ue000", "🙃", "\U0010ffff"):
                    addressed = void[char]
                    self.assertEqual(addressed.language, language)
                    self.assertEqual(addressed.placement.radius, 1)
                    self.assertEqual(addressed.placement.glyph.utf32_be, char.encode("utf-32-be"))
                    self.assertEqual(addressed.placement.turn, Fraction((ord(char) - 32) % 0x110000, 0x110000))
                self.assertIsNone(page.graph)
                self.assertEqual(void.replay(page.record()).text, "")
        python = LanguageVoid("python").describe("a")
        rust = LanguageVoid("rust").describe("a")
        self.assertNotEqual(python, rust)
        self.assertEqual(python["glyph"], rust["glyph"])
        self.assertNotEqual(python["identity"], rust["identity"])
        self.assertEqual(recover_glyph(python).language, "python")
        self.assertEqual(recover_glyph(rust).placement.glyph.character, "a")
        python["language"] = "rust"
        with self.assertRaisesRegex(ValueError, "LANGUAGE_SCALAR_RECORD_MISMATCH"):
            recover_glyph(python)
        rust["placement"]["radius"] = [1, 2]
        with self.assertRaisesRegex(ValueError, "LANGUAGE_SCALAR_RECORD_MISMATCH"):
            recover_glyph(rust)

    def test_keystrokes_and_deliberate_spaces(self):
        for language in PINS:
            void = LanguageVoid(language)
            page = void.page()
            for size, char in enumerate("an a", start=1):
                page = page.enter(char)
                self.assertEqual(void.replay(page.record()).text, "an a"[:size])
                self.assertEqual([ray.radius for ray in page.graph.rays],
                                 [Fraction(1, 2**n) for n in range(size, 0, -1)])
                self.assertEqual(page.word_start, 0 if size < 3 else 3)
                self.assertIs(page.selected.participants[-1].interior, void[char].identity)
                self.assertEqual([ray.radius for ray in page.graph.rays],
                                 [ray.radius for ray in page.selected.rays])
                self.assertEqual(page.record(), void.page("an a"[:size]).record())
            for text, start in [("a\tb", 0), ("a  ", 3), ("\x00", 0), ("á", 0)]:
                page = void.page(text)
                self.assertEqual(page.word_start, start)
                self.assertEqual(void.replay(page.record()).text, text)

    def test_java_and_typescript_interface_spelling_uses_each_void(self):
        roots = []
        for language in ("java", "typescript"):
            void = LanguageVoid(language)
            spelling = spelling_slots(language, "interface")
            self.assertEqual(len(void), 1_112_064)
            self.assertIsNone(void.page().graph)
            self.assertEqual([part.interior.receipt for part in spelling.participants],
                             [void[char].identity.receipt for char in "interface"])
            self.assertEqual(recover_spelling_slots(language, replay_closed(closed_record(spelling))), "interface")
            roots.append(spelling.receipt)
        self.assertNotEqual(*roots)
        with self.assertRaisesRegex(ValueError, "FOREIGN_LANGUAGE_SLOT"):
            recover_spelling_slots("java", spelling)

    def test_language_substitution_refused(self):
        record = LanguageVoid("python").page("a").record()
        with self.assertRaisesRegex(ValueError, "PAGE_LANGUAGE_OR_FORMAT_MISMATCH"):
            LanguageVoid("rust").replay(record)
        record["language"] = "rust"
        with self.assertRaisesRegex(ValueError, "PAGE_GEOMETRY_MISMATCH"):
            LanguageVoid("rust").replay(record)

    def test_valid_identity_graph_cannot_masquerade_as_entered_text(self):
        void = LanguageVoid("c")
        record = void.page("x").record()
        record["closed"] = void.describe("x")["identity"]
        with self.assertRaisesRegex(ValueError, "PHYSICAL_PAGE_PAIR_REQUIRED"):
            void.replay(record)

    def test_coherent_native_page_with_mixed_language_or_reordered_slots_is_refused(self):
        python = LanguageVoid("python")
        rust = LanguageVoid("rust")
        page = python.page("an a")
        slots = tuple(p.interior for p in page.selected.participants)
        self.assertIs(slots[0], slots[-1])
        for substituted in ((rust["a"].identity, *slots[1:]), (slots[1], slots[0], *slots[2:])):
            selected = construct_sequence(substituted, source=page.selected.source,
                                          bearing="exit-heading-v1")
            root = construct_sequence((page.graph, selected), source=python.source + "/page",
                                      bearing="exit-heading-v1")
            with self.assertRaisesRegex(ValueError, "PAGE_GEOMETRY_MISMATCH"):
                python.replay({"language": "python", "closed": closed_record(root)})

    def test_spelling_carries_ordered_slots_without_a_typed_page(self):
        for language in PINS:
            void = LanguageVoid(language)
            for text in ("def", "//", " é "):
                spelling = spelling_slots(language, text)
                self.assertEqual([p.interior.receipt for p in spelling.participants],
                                 [void[char].identity.receipt for char in text])
                self.assertEqual(recover_spelling_slots(language, replay_closed(closed_record(spelling))),
                                 text)
                self.assertIsNone(void.page().graph)
            self.assertIsNone(spelling_slots(language, ""))
            self.assertEqual(recover_spelling_slots(language, None), "")
        with self.assertRaisesRegex(ValueError, "UNSUPPORTED_LANGUAGE"):
            spelling_slots("unlisted", "")

    def test_native_spelling_with_same_spelling_foreign_slot_fails(self):
        spelling = spelling_slots("python", "def")
        original = [p.interior for p in spelling.participants]
        original[1] = LanguageVoid("rust")["e"].identity
        mixed = construct_sequence(tuple(original), source=SPELLING_SOURCE, bearing="exit-heading-v1")
        with self.assertRaisesRegex(ValueError, "FOREIGN_LANGUAGE_SLOT"):
            recover_spelling_slots("python", replay_closed(closed_record(mixed)))
        wrongly_placed = construct_sequence(tuple(p.interior for p in spelling.participants),
                                            source=SPELLING_SOURCE, placement_radius=2,
                                            bearing="exit-heading-v1")
        with self.assertRaisesRegex(ValueError, "LANGUAGE_SPELLING_SLOT_FRAME_MISMATCH"):
            recover_spelling_slots("python", replay_closed(closed_record(wrongly_placed)))
# ratios: loc_comments=129:1 imports_exports=5:1 calls_definitions=89:10

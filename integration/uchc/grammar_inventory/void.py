# ratios: loc_comments=16:1 imports_exports=1:1 calls_definitions=0:0
"""Compatibility imports for callers of the original Stack language-void surface."""
from uchc_construction import (
    LANGUAGE_SOURCE,
    SLOT_SOURCE,
    SPELLING_SOURCE,
    LanguageGlyph,
    LanguageVoid,
    PhysicalPage,
    recover_glyph,
    recover_spelling_slots,
    spelling_slots,
)

__all__ = [
    "LANGUAGE_SOURCE", "SLOT_SOURCE", "SPELLING_SOURCE",
    "LanguageGlyph", "LanguageVoid", "PhysicalPage",
    "recover_glyph", "recover_spelling_slots", "spelling_slots",
]
# ratios: loc_comments=16:1 imports_exports=1:1 calls_definitions=0:0

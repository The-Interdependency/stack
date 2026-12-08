"""Recursive construction of definitions as linguistic expressions.

Definitions are linguistic expressions. They are constructed with the same
admission, punctuation, and native geometric closure rules used for source
text. The resulting closed gonol is the definition's geometry.

This module supplies the first required correction in Stack's English
construction research. Grammatical affixiation and phrase/clause composition
remain subsequent steps. Overlap-based numerical readout remains outside
this construction.

hmmm: recursive substitution of constituent definitions and geometric
attachment of grammatical relations are not yet operative.
"""

from __future__ import annotations

from typing import Any

from .punctuation import construct_punctuation


def construct_definition(text: str, *, ucns_source_root=None) -> dict[str, Any]:
    """Construct one definition text as a native linguistic expression.

    Returns the punctuation reading with its geometry attached. The closed
    record is the definition gonol.
    """
    if not isinstance(text, str) or not text.strip():
        raise ValueError("NONEMPTY_DEFINITION_TEXT_REQUIRED")
    return construct_punctuation(text, ucns_source_root=ucns_source_root)


def construct_definitions(
    definitions: list[str], *, ucns_source_root=None
) -> list[dict[str, Any]]:
    """Construct each definition independently as a linguistic expression.

    Recursion over constituent definitions and grammatical geometric
    attachments are not performed here. Each call uses the existing native
    punctuation geometry.
    """
    return [
        construct_definition(definition, ucns_source_root=ucns_source_root)
        for definition in definitions
    ]


__all__ = ["construct_definition", "construct_definitions"]

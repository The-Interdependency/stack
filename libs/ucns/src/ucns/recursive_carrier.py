# === MODULE_BUILD ===
# id: ucns_recursive_carrier_successor_candidate
#   module_name: recursive_carrier
#   module_kind: candidate
#   summary: derives candidate successor layer and Mobius state from a validated non-identity epicyclic connection while leaving unwitnessed origin attachment unresolved
#   owner: Erin Spencer
#   public_surface: SCHEMA, VERSION, RecursiveCarrierError, build_recursive_carrier
#   internal_surface: exact epicyclic-edge replay, geometric identity rejection, explicit missing origin witness, native Mobius successor derivation, deterministic outputs
#   auth_boundary: none
#   storage_boundary: immutable records only
#   network_boundary: none
#   user_data_boundary: none
#   admin_only: false
#   tests: tests.test_recursive_carrier
#   rollout: candidate successor-carrier binding; does not ratify the full circle-to-sphere recursive construction
#   rollback: remove this module, facade exports, tests, and candidate documentation
#   requires: ucns_epicyclic_graph_candidate, ucns_native_mobius_geometry, ucns_radius_recursion_candidate
#   since: 2026-10-04
#   unresolved: source Structural Null attachment witness, disk/sphere closure, distant-scale coupling, and full recursive carrier ratification
# === END MODULE_BUILD ===

# === CONTRACTS ===
# id: recursive_carrier_source_fails_closed
#   given: an epicyclic connection proposed as a recursion source
#   then: it must replay exactly from its declared construction inputs; tampering, non-canonical serialization, or a reconstructed geometric identity connection is rejected through RecursiveCarrierError
#   class: safety
#
# id: recursive_carrier_leaves_unwitnessed_origin_unresolved
#   given: the source epicyclic schema supplies no Structural Null attachment witness
#   then: the successor has no inherited origin attachment and explicitly keeps that relation unresolved
#   class: safety
#
# id: recursive_carrier_uses_deck_translation_as_successor
#   given: k positive successor layers
#   then: layer advances by k and native Mobius state advances by exactly k visible laps
#   class: correctness
#
# id: recursive_carrier_radius_is_not_depth
#   given: any admitted successor transition
#   then: radius is inherited unchanged from the source epicyclic placement; recursion does not add depth to radius
#   class: correctness
#
# id: recursive_carrier_two_layers_restore_complete_mobius_state
#   given: two successor layers
#   then: visible phase and local frame return exactly to the source complete Mobius state
#   class: correctness
# === END CONTRACTS ===

"""Candidate recursive carrier successor law.

An epicyclic connection can generate a successor carrier only after the source
edge has replayed exactly from its declared construction inputs.

The successor operation is deliberately minimal and already implied by UCNS
primitives:

* The source schema supplies no Structural Null attachment witness. Attachment
  remains unresolved; this candidate does not construct an origin-attached
  recursive carrier merely by copying the global origin identifier.
* Radius remains the canonical placement radius; recursion does not add depth
  to radius.
* Each successor layer is one visible-lap deck translation.
* Therefore one successor preserves visible phase and reverses the local
  Mobius frame; two successors restore the complete Mobius state.

This is a carrier-successor binding, not a disk/sphere identification and not
ratification of the complete recursive UCNS construction.
"""

from __future__ import annotations

from fractions import Fraction
import json
from typing import Any

from .direct_mobius import (
    NativeMobiusFrame,
    native_mobius_state,
)
from .epicyclic_graph import (
    SCHEMA as EPICYCLIC_GRAPH_SCHEMA,
    VERSION as EPICYCLIC_GRAPH_VERSION,
    EpicyclicGraphError,
    build_epicyclic_edge,
)

SCHEMA = "ucns.recursive-carrier-successor-candidate"
VERSION = "0.3.0"


class RecursiveCarrierError(ValueError):
    """Raised when recursive carrier construction fails closed."""


def _canonical(value: object) -> bytes:
    try:
        return json.dumps(
            value,
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError, OverflowError, RecursionError) as exc:
        raise RecursiveCarrierError("recursive carrier value is not canonical JSON") from exc


def _parse_phase(value: object) -> Fraction:
    if not isinstance(value, str) or "/" not in value:
        raise RecursiveCarrierError("source phase_turns must be an exact fraction string")
    try:
        numerator_text, denominator_text = value.split("/", 1)
        phase = Fraction(int(numerator_text), int(denominator_text))
    except (ValueError, ZeroDivisionError) as exc:
        raise RecursiveCarrierError("source phase_turns is malformed") from exc
    if not Fraction(0) <= phase < Fraction(1):
        raise RecursiveCarrierError("source phase_turns must be canonical in [0, 1)")
    return phase


def _source_state(edge: dict[str, Any]):
    expansion = edge.get("expansion")
    if not isinstance(expansion, dict):
        raise RecursiveCarrierError("source edge expansion is missing")
    phase = _parse_phase(expansion.get("phase_turns"))
    try:
        frame = NativeMobiusFrame(expansion.get("frame"))
    except ValueError as exc:
        raise RecursiveCarrierError("source edge frame is not a native Mobius frame") from exc
    return native_mobius_state(phase, frame)


def _validate_source_edge(edge: object) -> dict[str, Any]:
    if not isinstance(edge, dict):
        raise RecursiveCarrierError("source edge must be an object")
    if edge.get("schema") != EPICYCLIC_GRAPH_SCHEMA or edge.get("version") != EPICYCLIC_GRAPH_VERSION:
        raise RecursiveCarrierError("source edge schema or version mismatch")

    connection = edge.get("connection")
    if (
        not isinstance(connection, list)
        or len(connection) != 3
        or any(isinstance(v, bool) or not isinstance(v, int) for v in connection)
    ):
        raise RecursiveCarrierError("source connection must contain three exact integers")
    try:
        rebuilt = build_epicyclic_edge(
            connection[0],
            connection[1],
            connection[2],
            covering_degree=edge.get("covering_degree"),
        )
    except EpicyclicGraphError as exc:
        raise RecursiveCarrierError(str(exc)) from exc
    except (TypeError, ValueError, OverflowError, RecursionError) as exc:
        raise RecursiveCarrierError("source edge cannot be reconstructed canonically") from exc

    if _canonical(rebuilt) != _canonical(edge):
        raise RecursiveCarrierError("source edge does not replay exactly")
    expansion = rebuilt["expansion"]
    if (
        rebuilt["from_node"] == rebuilt["to_node"]
        and expansion["radius"] == 0
        and expansion["layer"] == 0
        and _source_state(rebuilt) == native_mobius_state()
    ):
        raise RecursiveCarrierError("identity connection has no spatial expansion to promote")
    return rebuilt


def _state_payload(state) -> dict[str, str]:
    return {
        "phase_turns": f"{state.phase_turns.numerator}/{state.phase_turns.denominator}",
        "frame": state.frame.value,
    }


def build_recursive_carrier(edge: object, *, steps: int = 1) -> dict[str, Any]:
    """Promote one validated epicyclic connection through successor layers."""

    if isinstance(steps, bool) or not isinstance(steps, int) or steps < 1:
        raise RecursiveCarrierError("steps must be a positive integer")

    source = _validate_source_edge(edge)
    expansion = source["expansion"]
    source_layer = expansion["layer"]
    if isinstance(source_layer, bool) or not isinstance(source_layer, int):
        raise RecursiveCarrierError("source layer must be an integer")

    radius = expansion["radius"]
    if isinstance(radius, bool) or not isinstance(radius, (int, float)):
        raise RecursiveCarrierError("source radius must be numeric")

    source_state = _source_state(source)
    target_state = source_state.advance(steps)

    payload = {
        "schema": SCHEMA,
        "version": VERSION,
        "source_edge": source,
        "origin_attachment": None,
        "source_layer": source_layer,
        "target_layer": source_layer + steps,
        "steps": steps,
        "radius": radius,
        "source_mobius": _state_payload(source_state),
        "target_mobius": _state_payload(target_state),
        "successor_law": "one successor layer = one visible-lap deck translation",
        "standing": "candidate",
        "hmmm": (
            "source Structural Null attachment witness, disk/sphere identification, "
            "direct distant-scale coupling, and full "
            "circle-to-epicycle-to-disk-to-sphere recursive closure remain unresolved"
        ),
    }
    return payload


__all__ = [
    "SCHEMA",
    "VERSION",
    "RecursiveCarrierError",
    "build_recursive_carrier",
]

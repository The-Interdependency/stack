# === MODULE_BUILD ===
# id: ucns_motion_candidate
#   module_name: motion
#   module_kind: candidate
#   summary: candidate gonol motion over a definition walk; each step advances a NativeMobiusState by the ordered-concatenation displacement candidate while radius and layer are recorded from the canonical radial map and deck translations
#   owner: Erin Spencer
#   public_surface: SCHEMA, VERSION, MotionError, MotionStepRecord, MotionRecord, build_motion
#   internal_surface: cumulative native-mobius advancement, per-step radius/layer
#   auth_boundary: none
#   storage_boundary: immutable records only
#   network_boundary: none
#   user_data_boundary: none
#   admin_only: false
#   tests: tests.test_motion
#   rollout: executable candidate motion; inherits the modular-control result of the lifted ordered-concatenation displacement candidate
#   rollback: remove this module, facade exports, tests, and candidate documentation
#   requires: ucns_lifted_displacement_candidate, directed_carrier_floor
#   since: 2026-09-19
#   unresolved: motion selection/ratification follows displacement selection; the continuum lift-selection law remains hmmm
# === END MODULE_BUILD ===

# === CONTRACTS ===
# id: motion_step_advances_native_mobius_state
#   given: one definition-walk step with three exact residues
#   then: the step advances a NativeMobiusState by the lifted ordered-concatenation turn exactly
#   class: correctness
#   since: 2026-09-19
#
# id: motion_records_radius_and_layer_per_step
#   given: one definition-walk step
#   then: radius is the canonical radial map on the semantic breadth and layer is the context deck-translation count
#   class: correctness
#   since: 2026-09-19
#
# id: motion_reports_displacement_control_result
#   given: the consumed displacement candidate
#   then: the motion record carries the candidate's modular-control result and never overstates the scope
#   class: doctrine
#   since: 2026-09-20
#
# id: motion_fails_closed
#   given: malformed walk residues
#   then: construction raises MotionError rather than inventing motion
#   class: safety
#   since: 2026-09-19
# === END CONTRACTS ===

"""Candidate gonol motion over a definition walk.

One walk step ``(ordinal, semantic, context)`` advances a cumulative
``NativeMobiusState`` by the lifted ordered-concatenation displacement
candidate. Radius is the canonical radial map on the semantic breadth;
layer is the context deck-translation count. The consumed displacement
candidate fails modular-orbit equivariance. This walk remains available
for studying that failure.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from math import isfinite
from typing import Any

from .carrier import radius_from_breadth
from .direct_mobius import NativeMobiusState, native_mobius_state
from .lifted_displacement import LiftedDisplacementError, build_lifted_displacement

SCHEMA = "ucns.motion-candidate"
VERSION = "0.3.0"
_MODULUS = 157
_DISPLACEMENT_CANDIDATE = "lifted-ordered-concatenation"
_DISPLACEMENT_CANDIDATE_STATUS = "refuted-modular-orbit-permutation"


class MotionError(ValueError):
    """Raised when the motion candidate fails closed."""


@dataclass(frozen=True)
class MotionStepRecord:
    index: int
    ordinal: int
    semantic: int
    context: int
    turn: Fraction
    phase_after: Fraction
    frame_after: str
    radius: float
    layer: int

    def as_dict(self) -> dict[str, Any]:
        return {
            "index": self.index,
            "ordinal": self.ordinal,
            "semantic": self.semantic,
            "context": self.context,
            "turn": f"{self.turn.numerator}/{self.turn.denominator}",
            "phase_after": f"{self.phase_after.numerator}/{self.phase_after.denominator}",
            "frame_after": self.frame_after,
            "radius": repr(self.radius),
            "layer": self.layer,
        }


@dataclass(frozen=True)
class MotionRecord:
    schema: str
    version: str
    displacement_candidate: str
    displacement_candidate_status: str
    steps: tuple[MotionStepRecord, ...]
    end_phase: Fraction
    end_frame: str
    end_radius: float
    end_layer: int
    total_turn: Fraction

    def as_dict(self) -> dict[str, Any]:
        return {
            "schema": self.schema,
            "version": self.version,
            "displacement_candidate": self.displacement_candidate,
            "displacement_candidate_status": self.displacement_candidate_status,
            "steps": [step.as_dict() for step in self.steps],
            "end_phase": f"{self.end_phase.numerator}/{self.end_phase.denominator}",
            "end_frame": self.end_frame,
            "end_radius": repr(self.end_radius),
            "end_layer": self.end_layer,
            "total_turn": f"{self.total_turn.numerator}/{self.total_turn.denominator}",
        }

def _coerce_channel(name: str, value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise MotionError(f"{name} must be an exact integer")
    return value


def build_motion(
    walk: tuple[tuple[int, int, int], ...],
) -> MotionRecord:
    """Build one candidate motion over a definition walk."""

    if not isinstance(walk, (tuple, list)) or len(walk) == 0:
        raise MotionError("walk must be a non-empty tuple of (ordinal, semantic, context)")
    state: NativeMobiusState = native_mobius_state()
    steps: list[MotionStepRecord] = []
    total_turn = Fraction(0)
    end_radius = 0.0
    end_layer = 0
    for index, triple in enumerate(walk):
        if not isinstance(triple, (tuple, list)) or len(triple) != 3:
            raise MotionError("each walk step must be an (ordinal, semantic, context) triple")
        ordinal = _coerce_channel("ordinal", triple[0])
        semantic = _coerce_channel("semantic", triple[1])
        context = _coerce_channel("context", triple[2])
        try:
            displacement = build_lifted_displacement(ordinal, semantic, context)
        except LiftedDisplacementError as exc:
            raise MotionError(str(exc)) from exc
        turn = displacement.total_turn
        state = state.advance(turn)
        total_turn += turn
        breadth = float(semantic)
        if not isfinite(breadth) or breadth < 0.0:
            raise MotionError("semantic breadth must be finite and nonnegative")
        radius = radius_from_breadth(breadth)
        layer = context % 2
        steps.append(
            MotionStepRecord(
                index=index,
                ordinal=ordinal,
                semantic=semantic,
                context=context,
                turn=turn,
                phase_after=state.phase_turns,
                frame_after=state.frame.value,
                radius=radius,
                layer=layer,
            )
        )
        end_radius = radius
        end_layer = layer

    return MotionRecord(
        schema=SCHEMA,
        version=VERSION,
        displacement_candidate=_DISPLACEMENT_CANDIDATE,
        displacement_candidate_status=_DISPLACEMENT_CANDIDATE_STATUS,
        steps=tuple(steps),
        end_phase=state.phase_turns,
        end_frame=state.frame.value,
        end_radius=end_radius,
        end_layer=end_layer,
        total_turn=total_turn,
    )


__all__ = [
    "SCHEMA",
    "VERSION",
    "MotionError",
    "MotionStepRecord",
    "MotionRecord",
    "build_motion",
]

# ratios: loc_comments=52:56 imports_exports=5:3 calls_definitions=17:8
# === MODULE_BUILD ===
# id: ucns_native_origin_candidate
#   module_name: native_origin_candidate
#   module_kind: experiment
#   summary: explicit ambient null-to-native-state attachment candidates without origin selection
#   owner: Erin Spencer
#   public_surface: NativeOriginCandidateError, NativeOriginAttachmentCandidate, native_visible_fiber
#   internal_surface: exact phase admission
#   auth_boundary: none
#   storage_boundary: none
#   network_boundary: none
#   user_data_boundary: none
#   admin_only: false
#   tests: tests/test_native_origin_candidate.py
#   rollout: opt-in proposed geometry; neither intrinsic null nor existing native APIs change
#   rollback: remove candidate module and its tests and documents
#   since: 2026-09-11
#   unresolved: geometry-derived pointing; selected frame; owner ratification
# === END MODULE_BUILD ===

# === CONTRACTS ===
# id: native_origin_candidate_requires_explicit_ambient_data
#   given: the existing intrinsic null singleton and an explicitly supplied canonical Fraction phase and frame option
#   then: an immutable ambient record retains both lifts or the explicitly selected lift without modifying intrinsic null; malformed or missing data is rejected
#   class: safety
#   since: 2026-09-11
#
# id: native_origin_candidate_replays_exact_motion
#   given: a valid ambient record and an exact integer or rational displacement
#   then: its native target advances by the existing two-turn law; one turn exchanges the fiber points and two turns restore each point
#   class: correctness
#   since: 2026-09-11
#
# id: native_origin_candidate_does_not_derive_pointing
#   given: explicit fiber and singleton candidates under visible translations
#   then: half-turn translation moves every pointing, and serialization records supplied candidate standing rather than a geometry-selected origin
#   class: doctrine
#   since: 2026-09-11
# === END CONTRACTS ===

# === DOCS ===
# id: native_origin_candidate_docs
#   summary: explicit ambient inputs, symmetry counterexamples, and candidate boundaries
#   audience: developer
#   source: docs/NATIVE_ORIGIN_WAVE_OUTCOME.md
#   covers: NativeOriginAttachmentCandidate, native_visible_fiber
#   status: current
#   since: 2026-09-11
# === END DOCS ===

"""Optional ambient relations, not a new definition of Structural Null.

Every visible phase is supplied by the caller. ``frame=None`` retains the
entire native two-point fiber, not an absent or default positive frame.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

from .carrier import STRUCTURAL_NULL
from .direct_mobius import NativeMobiusFrame, NativeMobiusState


class NativeOriginCandidateError(ValueError):
    """Raised when an explicit ambient candidate cannot be represented."""


def _validate_phase(phase: Fraction) -> None:
    if not isinstance(phase, Fraction) or not 0 <= phase < 1:
        raise NativeOriginCandidateError("phase must be a canonical Fraction in [0, 1)")


def native_visible_fiber(phase: Fraction) -> tuple[NativeMobiusState, NativeMobiusState]:
    """Return both complete native states over an explicitly supplied phase."""

    _validate_phase(phase)
    return (
        NativeMobiusState(phase, NativeMobiusFrame.POSITIVE),
        NativeMobiusState(phase, NativeMobiusFrame.REVERSED),
    )


@dataclass(frozen=True, slots=True)
class NativeOriginAttachmentCandidate:
    """Caller-pointed ambient relation whose source is the unchanged null token."""

    null_token: object
    visible_phase: Fraction
    frame: NativeMobiusFrame | None

    def __post_init__(self) -> None:
        if self.null_token is not STRUCTURAL_NULL:
            raise NativeOriginCandidateError("source must be the intrinsic STRUCTURAL_NULL singleton")
        _validate_phase(self.visible_phase)
        if self.frame is not None and not isinstance(self.frame, NativeMobiusFrame):
            raise NativeOriginCandidateError("frame must be NativeMobiusFrame or explicit None")

    @property
    def native_lifts(self) -> tuple[NativeMobiusState, ...]:
        if self.frame is None:
            return native_visible_fiber(self.visible_phase)
        return (NativeMobiusState(self.visible_phase, self.frame),)

    def advance(self, delta: int | Fraction) -> NativeOriginAttachmentCandidate:
        """Move the ambient target; this never equips intrinsic null with motion."""

        if isinstance(delta, bool) or not isinstance(delta, (int, Fraction)):
            raise NativeOriginCandidateError("displacement must be an exact integer or Fraction")
        advanced = self.native_lifts[0].advance(delta)
        frame = None if self.frame is None else advanced.frame
        return NativeOriginAttachmentCandidate(self.null_token, advanced.phase_turns, frame)

    def as_dict(self) -> dict[str, object]:
        """Return lossless, JSON-compatible geometry and explicit non-selection."""

        return {
            "standing": "candidate",
            "relation": "ucns.candidate.origin_attachment",
            "source": "intrinsic STRUCTURAL_NULL singleton",
            "source_modified": False,
            "pointing_authority": "caller-supplied; not geometry-derived",
            "visible_phase": str(self.visible_phase),
            "frame_option": "fiber" if self.frame is None else self.frame.value,
            "native_lifts": [
                {"phase_turns": str(state.phase_turns), "frame": state.frame.value}
                for state in self.native_lifts
            ],
            "origin_selected_by_geometry": False,
        }
# ratios: loc_comments=52:56 imports_exports=5:3 calls_definitions=17:8

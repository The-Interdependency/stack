# ratios: loc_comments=67:68 imports_exports=6:5 calls_definitions=22:15
# === MODULE_BUILD ===
# id: ucns_native_wave_candidate
#   module_name: native_wave_candidate
#   module_kind: experiment
#   summary: exact character phases on complete native two-turn states and explicit covering pullbacks
#   owner: Erin Spencer
#   public_surface: NativeWaveError, NativeWaveMode, NativeWaveTraceCandidate, native_covering_state, lift_visible_wave_trace
#   internal_surface: complete coordinate and degree validation
#   auth_boundary: none
#   storage_boundary: none
#   network_boundary: none
#   user_data_boundary: none
#   admin_only: false
#   tests: tests/test_native_wave_candidate.py
#   rollout: opt-in rational phase candidate; no physical wave or canonical origin selection
#   rollback: remove candidate module and its tests and documents
#   requires: ucns_native_origin_candidate, ucns_gonal_boundary_trace
#   since: 2026-09-11
#   unresolved: owner ratification; odd-sector boundary selection; origin derivation
# === END MODULE_BUILD ===

# === CONTRACTS ===
# id: native_wave_candidate_preserves_complete_phase
#   given: an exact native state with two-turn coordinate u and an explicit integer mode k
#   then: phase is k*u/2 modulo one; one-turn phase changes by k/2 and only even modes descend to a scalar phase on the visible circle
#   class: correctness
#   since: 2026-09-11
#
# id: native_wave_candidate_preserves_explicit_covering_degree
#   given: an explicit positive integer degree d
#   then: native covering multiplies the complete coordinate by d modulo two and mode pullback multiplies k by d; equal finite residue actions need not equal complete-state actions
#   class: correctness
#   since: 2026-09-11
#
# id: native_wave_candidate_lifts_both_visible_frames
#   given: a valid existing visible harmonic trace
#   then: its immutable native lift includes both frames at every declared residue and reproduces visible phase with even mode 2*n without an origin attachment or odd-sector selection
#   class: correctness
#   since: 2026-09-11
#
# id: native_wave_candidate_fails_closed
#   given: malformed modes, degrees, states, or source traces
#   then: candidate constructors reject malformed inputs and retain explicit candidate rather than canon or physical standing
#   class: safety
#   since: 2026-09-11
# === END CONTRACTS ===

# === DOCS ===
# id: native_wave_candidate_docs
#   summary: exact native character phases, covering parity, and visible trace lift usage
#   audience: developer
#   source: docs/NATIVE_ORIGIN_WAVE_OUTCOME.md
#   covers: NativeWaveMode, NativeWaveTraceCandidate, native_covering_state, lift_visible_wave_trace
#   status: current
#   since: 2026-09-11
# === END DOCS ===

"""Exact phases of candidate characters on the rational two-turn circle.

For ``u = phase_turns + reversed_frame_bit``, mode ``k`` stores ``k*u/2 mod 1``.
No floating amplitudes, physical boundary conditions, or privileged origins
are inferred. Native states remain complete even when a mode cannot separate
them. These constructions use the existing coordinate convention, not a
geometry-derived attachment of Structural Null.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

from .direct_mobius import NativeMobiusFrame, NativeMobiusState, native_mobius_state
from .gonal_boundary_trace import CircleWaveModeTrace
from .native_origin_candidate import native_visible_fiber


class NativeWaveError(ValueError):
    """Raised when an exact candidate character cannot be represented."""


def _complete_coordinate(state: NativeMobiusState) -> Fraction:
    if not isinstance(state, NativeMobiusState):
        raise NativeWaveError("state must be NativeMobiusState")
    return state.phase_turns + int(state.frame is NativeMobiusFrame.REVERSED)


def _validate_degree(degree: int) -> None:
    if isinstance(degree, bool) or not isinstance(degree, int) or degree <= 0:
        raise NativeWaveError("degree must be a positive integer")


def native_covering_state(state: NativeMobiusState, degree: int) -> NativeMobiusState:
    """Represent F_d(u)=d*u modulo two for an explicitly supplied degree."""

    _validate_degree(degree)
    return native_mobius_state(degree * _complete_coordinate(state))


@dataclass(frozen=True, slots=True)
class NativeWaveMode:
    """An explicit integer character mode, including zero and negative modes."""

    k: int

    def __post_init__(self) -> None:
        if isinstance(self.k, bool) or not isinstance(self.k, int):
            raise NativeWaveError("mode must be an integer")

    @property
    def visible_harmonic(self) -> int | None:
        """Return the descended harmonic, or None for the deck-odd sector."""

        return self.k // 2 if self.k % 2 == 0 else None

    def phase_at(self, state: NativeMobiusState) -> Fraction:
        return (self.k * _complete_coordinate(state) / 2) % 1

    def pullback(self, degree: int) -> NativeWaveMode:
        _validate_degree(degree)
        return NativeWaveMode(self.k * degree)


@dataclass(frozen=True, slots=True)
class NativeWaveTraceCandidate:
    """Both complete lifts of every sample in an existing visible trace."""

    source: CircleWaveModeTrace

    def __post_init__(self) -> None:
        if not isinstance(self.source, CircleWaveModeTrace):
            raise NativeWaveError("source must be CircleWaveModeTrace")

    @property
    def mode(self) -> NativeWaveMode:
        return NativeWaveMode(2 * self.source.harmonic)

    @property
    def samples(self) -> tuple[tuple[int, NativeMobiusState, Fraction], ...]:
        """Return immutable (residue, complete state, exact phase) triples."""

        mode = self.mode
        return tuple(
            (sample.residue, state, mode.phase_at(state))
            for sample in self.source.samples
            for state in native_visible_fiber(sample.boundary_turn)
        )

    def as_dict(self) -> dict[str, object]:
        return {
            "standing": "candidate",
            "representation": "ucns.candidate.native_wave_mode",
            "sector": "deck-even visible-trace lift",
            "mode": self.mode.k,
            "visible_harmonic": self.source.harmonic,
            "modulus": self.source.modulus,
            "origin_attachment": "not supplied or derived",
            "odd_sector_selected": False,
            "physical_selection": False,
            "samples": [
                {"residue": residue, "phase_turns": str(state.phase_turns),
                 "frame": state.frame.value, "wave_phase": str(phase)}
                for residue, state, phase in self.samples
            ],
        }


def lift_visible_wave_trace(source: CircleWaveModeTrace) -> NativeWaveTraceCandidate:
    """Construct the deck-even candidate without choosing one native frame."""

    return NativeWaveTraceCandidate(source)
# ratios: loc_comments=67:68 imports_exports=6:5 calls_definitions=22:15

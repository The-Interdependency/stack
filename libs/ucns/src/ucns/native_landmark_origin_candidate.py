# ratios: loc_comments=90:81 imports_exports=7:4 calls_definitions=32:14
# === MODULE_BUILD ===
# id: ucns_native_landmark_origin_candidate
#   module_name: native_landmark_origin_candidate
#   module_kind: experiment
#   summary: exact landmark-relative gap-midpoint candidates with full rotational stabilizer and no hidden tie break
#   owner: Erin Spencer
#   public_surface: NativeLandmarkOriginError, NativeLandmarkOriginUnresolved, GapExtremum, NativeLandmarkOriginCandidate
#   internal_surface: complete coordinate extraction and exact motion admission
#   auth_boundary: none
#   storage_boundary: none
#   network_boundary: none
#   user_data_boundary: none
#   admin_only: false
#   tests: tests/test_native_landmark_origin_candidate.py
#   rollout: opt-in candidate comparison; explicit landmark source and policy required
#   rollback: remove this module, its tests, and its two documents
#   requires: ucns_native_mobius_geometry, ucns_native_origin_candidate
#   since: 2026-09-11
#   unresolved: upstream geometric landmark authority; policy ratification; dependent traversal
# === END MODULE_BUILD ===

# === CONTRACTS ===
# id: native_landmark_origin_exact_extrema
#   given: a nonempty finite set of distinct exact native states and an explicit shortest or longest cyclic gap policy
#   then: every tied extremal empty-arc midpoint is retained exactly, including the full two-turn singleton gap and seam crossings
#   class: correctness
#   since: 2026-09-11
#
# id: native_landmark_origin_isometry_covariance
#   given: input landmarks transform by u maps to sign*u+offset modulo two
#   then: extremal midpoint sets transform by the same exact isometry, independently of input enumeration order
#   class: correctness
#   since: 2026-09-11
#
# id: native_landmark_origin_stabilizer_obstruction
#   given: an admitted landmark set
#   then: all and only its stabilizing rotations are reported; a nonidentity rotation obstructs a complete singleton rotation-equivariant selector, while a tie alone does not establish universal impossibility
#   class: correctness
#   since: 2026-09-11
#
# id: native_landmark_origin_conditional_attachment
#   given: the exact intrinsic null singleton and a unique midpoint under the explicit policy
#   then: an ambient attachment uses that complete native state; ties fail closed without selecting a coordinate or frame, and intrinsic null is unchanged
#   class: safety
#   since: 2026-09-11
#
# id: native_landmark_origin_input_and_standing
#   given: malformed inputs or serialized candidate geometry
#   then: exact immutable inputs are required and serialized output retains supplied geometry, explicit policy, all alternatives, and noncanonical standing
#   class: safety
#   since: 2026-09-11
# === END CONTRACTS ===

# === DOCS ===
# id: native_landmark_origin_docs
#   summary: conditional derivation, symmetry obstruction, exact usage, and selection limits
#   audience: developer
#   source: docs/LANDMARK_ORIGIN_OUTCOME.md
#   covers: GapExtremum, NativeLandmarkOriginCandidate
#   status: current
# === END DOCS ===

"""Candidate origins from unlabelled landmark geometry on the two-turn circle.

Use ``NativeLandmarkOriginCandidate(tuple_of_states, GapExtremum.LONGEST_GAP)``
to inspect all midpoint alternatives and its rotational stabilizer. Call
``require_attachment(STRUCTURAL_NULL)`` only when the policy has one midpoint.
This derives a point relative to supplied geometry and a supplied rule, not a
privileged point of the bare native carrier. Retain this record as the witness
when passing its simpler ambient attachment to another geometric operation.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from fractions import Fraction

from .carrier import STRUCTURAL_NULL
from .direct_mobius import NativeMobiusFrame, NativeMobiusState, native_mobius_state
from .native_origin_candidate import NativeOriginAttachmentCandidate


class NativeLandmarkOriginError(ValueError):
    """Invalid candidate geometry, policy, or transformation."""


class NativeLandmarkOriginUnresolved(NativeLandmarkOriginError):
    """The supplied policy has multiple equally admissible midpoints."""


class GapExtremum(str, Enum):
    SHORTEST_GAP = "shortest-gap"
    LONGEST_GAP = "longest-gap"


def _coordinate(state: NativeMobiusState) -> Fraction:
    return state.phase_turns + int(state.frame is NativeMobiusFrame.REVERSED)


@dataclass(frozen=True, slots=True)
class NativeLandmarkOriginCandidate:
    """Immutable unlabelled geometry with an explicit, non-default gap rule."""

    landmarks: tuple[NativeMobiusState, ...]
    policy: GapExtremum

    def __post_init__(self) -> None:
        if not isinstance(self.landmarks, tuple) or not self.landmarks:
            raise NativeLandmarkOriginError("landmarks must be a nonempty immutable tuple")
        if any(not isinstance(state, NativeMobiusState) for state in self.landmarks):
            raise NativeLandmarkOriginError("every landmark must be NativeMobiusState")
        if len(set(self.landmarks)) != len(self.landmarks):
            raise NativeLandmarkOriginError("duplicate complete landmarks are not admitted")
        if not isinstance(self.policy, GapExtremum):
            raise NativeLandmarkOriginError("an explicit GapExtremum policy is required")
        # Enumeration order has explicitly no geometric meaning in this model.
        object.__setattr__(self, "landmarks", tuple(sorted(self.landmarks, key=_coordinate)))

    @property
    def coordinates(self) -> tuple[Fraction, ...]:
        return tuple(_coordinate(state) for state in self.landmarks)

    @property
    def gaps(self) -> tuple[tuple[Fraction, Fraction], ...]:
        """Exact (start, positive empty-arc length) pairs, including the wrap."""

        points = self.coordinates
        ends = points[1:] + (points[0] + 2,)
        return tuple((start, end - start) for start, end in zip(points, ends))

    @property
    def midpoints(self) -> tuple[NativeMobiusState, ...]:
        """All tied extrema; sorting serializes a set, never chooses its winner."""

        gaps = self.gaps
        extremum = min if self.policy is GapExtremum.SHORTEST_GAP else max
        length = extremum(gap_length for _, gap_length in gaps)
        return tuple(sorted(
            (native_mobius_state(start + gap_length / 2)
             for start, gap_length in gaps if gap_length == length),
            key=_coordinate,
        ))

    @property
    def rotational_stabilizer(self) -> tuple[Fraction, ...]:
        """All exact rotations preserving the entire unlabelled landmark set."""

        points = self.coordinates
        support = set(points)
        # A stabilizer must send this reference point to another input point.
        possible = sorted((point - points[0]) % 2 for point in points)
        return tuple(shift for shift in possible
                     if {(point + shift) % 2 for point in points} == support)

    @property
    def complete_singleton_rotation_obstructed(self) -> bool:
        return len(self.rotational_stabilizer) > 1

    def transformed(self, sign: int, offset: int | Fraction) -> NativeLandmarkOriginCandidate:
        """Transport the whole configuration by a declared two-turn isometry."""

        if isinstance(sign, bool) or not isinstance(sign, int) or sign not in (-1, 1):
            raise NativeLandmarkOriginError("isometry sign must be exact integer -1 or +1")
        if isinstance(offset, bool) or not isinstance(offset, (int, Fraction)):
            raise NativeLandmarkOriginError("isometry offset must be exact integer or Fraction")
        moved = tuple(native_mobius_state(sign * point + offset) for point in self.coordinates)
        return NativeLandmarkOriginCandidate(moved, self.policy)

    def require_attachment(self, null_token: object) -> NativeOriginAttachmentCandidate:
        """Return a conditional ambient relation; retain this candidate as witness.

        The existing ambient record carries an explicit point, not its derivation
        or ratification. Its caller is this landmark-relative construction.
        """

        if null_token is not STRUCTURAL_NULL:
            raise NativeLandmarkOriginError("source must be the intrinsic STRUCTURAL_NULL singleton")
        midpoints = self.midpoints
        if len(midpoints) != 1:
            raise NativeLandmarkOriginUnresolved("policy has tied gap midpoints; no attachment selected")
        point = midpoints[0]
        return NativeOriginAttachmentCandidate(null_token, point.phase_turns, point.frame)

    def as_dict(self) -> dict[str, object]:
        """Detached exact evidence; no physical, semantic, or canon promotion."""

        midpoints = self.midpoints
        return {
            "standing": "retained-candidate",
            "relation": "ucns.candidate.landmark_relative_origin",
            "policy": self.policy.value,
            "landmark_authority": "supplied geometric input; not derived from bare carrier",
            "policy_authority": "explicit candidate rule; not canon-selected",
            "complete_coordinates": [str(point) for point in self.coordinates],
            "gaps": [{"start": str(start), "length": str(length)} for start, length in self.gaps],
            "midpoints": [{"phase_turns": str(point.phase_turns), "frame": point.frame.value}
                          for point in midpoints],
            "rotational_stabilizer": [str(shift) for shift in self.rotational_stabilizer],
            "complete_singleton_rotation_obstructed": self.complete_singleton_rotation_obstructed,
            "attachment_status": "unique-for-policy" if len(midpoints) == 1 else "unresolved-tie",
            "intrinsic_null_modified": False,
            "canon_selection": False,
            "recursive_traversal_supplied": False,
        }
# ratios: loc_comments=90:81 imports_exports=7:4 calls_definitions=32:14

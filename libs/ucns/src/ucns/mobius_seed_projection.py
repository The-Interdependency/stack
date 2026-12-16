# === MODULE_BUILD ===
# id: ucns_mobius_seed_projection_continuation_candidate
#   module_name: mobius_seed_projection
#   module_kind: experiment
#   summary: extends the exact Seed center projection by translated structural-vesica center displacements without extending the band occurrence ledger
#   owner: Erin Spencer
#   public_surface: SeedProjectionSite, SeedProjectionEdge, site_for_slot, site_from_identity, seed_projection_neighbors, seed_projection_edge, replay_seed_projection_path
#   internal_surface: fixed Seed address chart validated against the source geometry, exact projection, source relation witnesses
#   auth_boundary: none
#   storage_boundary: none
#   network_boundary: none
#   user_data_boundary: none
#   admin_only: false
#   tests: tests/test_mobius_seed_projection.py
#   rollout: opt-in projection continuation candidate; selection effect none; no exterior band, contact, frame, or construction assertion
#   rollback: remove candidate module and its tests and documentation without changing the original Seed and construction ledgers
#   requires: ucns_mobius_seed_of_life_candidate
#   since: 2026-11-29
#   unresolved: complete exterior Mobius band realization, occurrence and lift schedule, boundary contacts, canonical Flower-of-Life expansion
# === END MODULE_BUILD ===

# === CONTRACTS ===
# id: mobius_seed_projection_retains_exact_seed_chart
#   given: the seven native Seed band centers and their structural-vesica relation ledger
#   then: the address chart reproduces every center and all twelve Seed relations and does not admit incidental pairs
#   class: correctness
#   since: 2026-11-29
#
# id: mobius_seed_projection_translated_steps_are_exact_and_reversible
#   given: an integral address in the fixed Seed projection chart
#   then: its six steps translate the exact source center displacements and preserve their inverses beyond the original seven sites, including lazily addressed sites
#   class: correctness
#   since: 2026-11-29
#
# id: mobius_seed_projection_identity_and_path_fail_closed
#   given: persisted candidate site identities and an ordered path
#   then: only exact canonical identities and adjacent steps reconstruct; replay in a fresh process emits the same source-bound edge identities
#   class: correctness
#   since: 2026-11-29
#
# id: mobius_seed_projection_preserves_occurrence_and_construction_boundary
#   given: a projected center site coincides with a historical projection event
#   then: that site is not the event occurrence, Structural Null, a new Mobius band, or a constructed slot; the seven-slot construction ledger is unchanged
#   class: doctrine
#   since: 2026-11-29
# === END CONTRACTS ===

"""Nonselecting continuation of the Seed's exact *center projection*.

This is a candidate geometric chart, not a new seven-band construction or
an exterior band-lift law. The step displacements and interior relations
are checked against the original UCNS Seed. No event occurrence becomes a
center merely because its coordinate coincides with a chart site.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Iterable

from .mobius_seed import (
    BandSlot,
    ExactPoint2,
    MobiusSeedError,
    MobiusSeedOfLife,
    ORIGIN_2,
    ONE_Q3,
    HALF_Q3,
    SQRT3_HALF,
    ZERO_Q3,
    RING_SLOTS,
    build_mobius_seed_of_life,
)

_PREFIX = "seed-projection-site-v1"
# The coordinate chart is fixed by origin CENTER and the two ordered
# basis directions CENTER -> RING_0 and CENTER -> RING_1. Its six
# directions must reconstruct the source's center-to-ring ledger exactly.
_DIRECTIONS = ((1, 0), (0, 1), (-1, 1), (-1, 0), (0, -1), (1, -1))
_SLOT_COORDINATES = ((BandSlot.CENTER, (0, 0)), *zip(RING_SLOTS, _DIRECTIONS))


def _project(seed: MobiusSeedOfLife, q: int, r: int) -> ExactPoint2:
    origin = seed.band_by_slot[BandSlot.CENTER].center
    a = seed.band_by_slot[BandSlot.RING_0].center - origin
    b = seed.band_by_slot[BandSlot.RING_1].center - origin
    return ExactPoint2(origin.x + q * a.x + r * b.x, origin.y + q * a.y + r * b.y)


@lru_cache(maxsize=1)
def _seed() -> MobiusSeedOfLife:
    seed = build_mobius_seed_of_life()
    centers = seed.band_by_slot
    if (seed.radius != 1 or centers[BandSlot.CENTER].center != ORIGIN_2
            or centers[BandSlot.RING_0].center != ExactPoint2(ONE_Q3, ZERO_Q3)
            or centers[BandSlot.RING_1].center != ExactPoint2(HALF_Q3, SQRT3_HALF)):
        raise MobiusSeedError("the source Seed no longer matches the v1 projection basis")
    for slot, (q, r) in _SLOT_COORDINATES:
        if seed.band_by_slot[slot].center != _project(seed, q, r):
            raise MobiusSeedError("the source Seed no longer matches the projection chart")
    expected = set()
    for left, (q, r) in _SLOT_COORDINATES:
        for right, (u, v) in _SLOT_COORDINATES:
            if (u - q, v - r) in _DIRECTIONS:
                expected.add(frozenset((left, right)))
    if {relation.unordered_key for relation in seed.structural_relations} != expected:
        raise MobiusSeedError("the source structural relation ledger no longer matches the chart")
    origin = seed.band_by_slot[BandSlot.CENTER].center
    for slot in RING_SLOTS:
        squared = origin.squared_distance_to(seed.band_by_slot[slot].center)
        if squared.sqrt3 != 0 or squared.rational != seed.radius**2:
            raise MobiusSeedError("the source displacement is not one Seed radius")
    return seed


@dataclass(frozen=True, slots=True)
class SeedProjectionSite:
    """One exact position *in this chart*, not a band occurrence or event."""

    q: int
    r: int

    def __post_init__(self) -> None:
        if type(self.q) is not int or type(self.r) is not int:
            raise MobiusSeedError("projection site coordinates must be exact integers")
        _seed()

    @property
    def identity(self) -> str:
        return f"{_PREFIX}:{self.q}:{self.r}"

    @property
    def seed_slot(self) -> BandSlot | None:
        return next((slot for slot, coordinates in _SLOT_COORDINATES if coordinates == (self.q, self.r)), None)

    @property
    def point(self) -> ExactPoint2:
        return _project(_seed(), self.q, self.r)


def site_for_slot(slot: BandSlot) -> SeedProjectionSite:
    """Project a native band center into the chart without changing its identity."""
    if not isinstance(slot, BandSlot):
        raise MobiusSeedError("expected a native Seed BandSlot")
    return SeedProjectionSite(*next(coordinates for candidate, coordinates in _SLOT_COORDINATES if candidate is slot))


def site_from_identity(identity: str) -> SeedProjectionSite:
    """Reconstruct a canonical chart address without any discovery state."""
    if not isinstance(identity, str):
        raise MobiusSeedError("projection site identity must be a canonical string")
    try:
        prefix, q, r = identity.split(":")
        if prefix != _PREFIX:
            raise ValueError("foreign identity")
        result = SeedProjectionSite(int(q), int(r))
        if result.identity != identity:
            raise ValueError("noncanonical coordinates")
    except ValueError as exc:
        raise MobiusSeedError("invalid projection site identity") from exc
    return result


def _require_site(site: SeedProjectionSite) -> None:
    if not isinstance(site, SeedProjectionSite):
        raise MobiusSeedError("expected a Seed projection site")


def _step_direction(left: SeedProjectionSite, right: SeedProjectionSite) -> int | None:
    _require_site(left)
    _require_site(right)
    delta = right.q - left.q, right.r - left.r
    return _DIRECTIONS.index(delta) if delta in _DIRECTIONS else None


def _relation(left: BandSlot, right: BandSlot) -> str:
    return next(relation.relation_id for relation in _seed().structural_relations
                if relation.unordered_key == frozenset((left, right)))


@dataclass(frozen=True, slots=True)
class SeedProjectionEdge:
    """A directed step with an existing Seed relation as its displacement witness."""

    source: SeedProjectionSite
    destination: SeedProjectionSite

    def __post_init__(self) -> None:
        if _step_direction(self.source, self.destination) is None:
            raise MobiusSeedError("nonadjacent projection sites")

    @property
    def standing(self) -> str:
        if self.source.seed_slot is not None and self.destination.seed_slot is not None:
            return "seed-structural-vesica"
        return "translated-center-projection-candidate"

    @property
    def witness_relation_id(self) -> str:
        left, right = self.source.seed_slot, self.destination.seed_slot
        if left is not None and right is not None:
            return _relation(left, right)
        direction = _step_direction(self.source, self.destination)
        assert direction is not None  # guaranteed by immutable construction
        return _relation(BandSlot.CENTER, RING_SLOTS[direction])


def seed_projection_neighbors(site: SeedProjectionSite) -> tuple[SeedProjectionSite, ...]:
    """Six exact translated center displacements in source ring order."""
    _require_site(site)
    return tuple(SeedProjectionSite(site.q + dq, site.r + dr) for dq, dr in _DIRECTIONS)


def seed_projection_edge(left: SeedProjectionSite, right: SeedProjectionSite) -> SeedProjectionEdge | None:
    """Return the witnessed directed edge, or no edge for nonadjacent valid sites."""
    if _step_direction(left, right) is None:
        return None
    return SeedProjectionEdge(left, right)


def replay_seed_projection_path(identities: Iterable[str]) -> tuple[SeedProjectionEdge, ...]:
    """Reconstruct every directed edge from ordered canonical site identities."""
    if isinstance(identities, (str, bytes)):
        raise MobiusSeedError("a path requires an iterable of complete site identities")
    sites = tuple(site_from_identity(identity) for identity in identities)
    if not sites:
        raise MobiusSeedError("a path requires at least one site identity")
    return tuple(SeedProjectionEdge(left, right) for left, right in zip(sites, sites[1:]))


__all__ = [
    "SeedProjectionSite", "SeedProjectionEdge", "site_for_slot", "site_from_identity",
    "seed_projection_neighbors", "seed_projection_edge", "replay_seed_projection_path",
]

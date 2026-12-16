# ratios: loc_comments=132:61 imports_exports=9:5 calls_definitions=71:17
# === MODULE_BUILD ===
# id: ucns_unicursal_shape_candidate
#   module_name: unicursal
#   module_kind: instrument
#   summary: exact oriented regular-circle walk over an explicit finite carrier
#   owner: Erin Spencer
#   public_surface: UnicursalShape, UnicursalShapeError, build_unicursal_shape, replay_unicursal_shape
#   internal_surface: exact scale, walk, identity, and strict record validation
#   auth_boundary: none
#   storage_boundary: none
#   network_boundary: none
#   user_data_boundary: none
#   admin_only: false
#   tests: tests/test_unicursal.py
#   rollout: nonselecting visible-circle geometry candidate independent of ordinal contraction
#   rollback: remove this candidate without changing existing carrier, modular orbit, or ordinal receipts
#   requires: ordinal_affixiation_geometry, ucns_modular_orbit_geometry
#   unresolved: complete native Mobius return and general recursive coupling law
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: unicursal_exact_cycle
#   given: an explicit carrier of arity n >= 2, canonical start, and canonical nonzero stride coprime to n
#   then: one oriented visible-circle walk visits each vertex exactly once and closes via its final directed edge
# id: unicursal_shared_radius_metric
#   given: a positive exact parent radius and coupling scale
#   then: all vertices have the shared radius product and exact carrier turns; the abstract initial-field metric remains distinct from planar chord distance
# id: unicursal_binding_and_replay
#   given: a complete serialized shape
#   then: replay binds carrier identity, order, source, scale, start, and orientation, reconstructs every derived field, and refuses noncanonical types or altered data
# === END CONTRACTS ===
"""A scoped exact unicursal shape candidate over an ordered finite carrier.

For n distinct identities, starting at bearing index a with canonical stride s,
visit (a + i*s) mod n, for i from 0 through n-1, then close to a. A coprime
stride is necessary for one cycle. Arity two admits the degenerate directed
binary cycle. Each vertex is at radius parent_radius * coupling_scale.

The shared abstract carrier distance is not a claim about all planar chords.
The directed visible walk is not a complete native Mobius-state return or a
replacement for the ordinal disc stack. No language interpretation is implied.
Caller-supplied carrier identities and source remain in immutable in-memory
records. The walk is recovered from its ordered exact turns.

Usage::

    from fractions import Fraction
    from ucns.ordinal_affixiation import Carrier
    from ucns.unicursal import build_unicursal_shape, replay_unicursal_shape

    carrier = Carrier(tuple('ABCDE'), 'example:five')
    star = build_unicursal_shape(carrier, stride=2)
    assert star.vertices == (0, 2, 4, 1, 3)
    assert star.radius == Fraction(1, 2)
    assert replay_unicursal_shape(star.record()) == star
"""
from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
from math import gcd

from .modular_orbit import build_modular_orbit_geometry
from .ordinal_affixiation import Carrier


SCHEMA = 'ucns.unicursal-shape-candidate.v2'


class UnicursalShapeError(ValueError):
    """An invalid or non-replayable unicursal shape."""


def _positive(value):
    if type(value) not in (int, Fraction) or value <= 0:
        raise UnicursalShapeError('positive exact integer or Fraction required')
    return Fraction(value)


def _pair(value):
    return [value.numerator, value.denominator]


def _rational(value):
    if (type(value) is not list or len(value) != 2
            or any(type(item) is not int for item in value) or value[1] <= 0):
        raise UnicursalShapeError('canonical rational pair required')
    number = Fraction(*value)
    if _pair(number) != value:
        raise UnicursalShapeError('canonical rational pair required')
    return number


def _exact_equal(left, right):
    """Compare the JSON data model without equating bools/floats with ints."""
    if type(left) is not type(right):
        return False
    if type(right) is dict:
        return (left.keys() == right.keys()
                and all(_exact_equal(left[key], value) for key, value in right.items()))
    if type(right) is list:
        return len(left) == len(right) and all(
            _exact_equal(a, b) for a, b in zip(left, right))
    return left == right


@dataclass(frozen=True, slots=True)
class UnicursalShape:
    """One immutable, oriented visible walk with one exact common radius."""

    carrier: Carrier
    stride: int
    start: int = 0
    parent_radius: Fraction = Fraction(1)
    coupling_scale: Fraction = Fraction(1, 2)
    vertices: tuple[int, ...] = field(init=False)
    edges: tuple[tuple[int, int], ...] = field(init=False)
    turns: tuple[Fraction, ...] = field(init=False)

    def __post_init__(self):
        if (type(self.carrier) is not Carrier or type(self.carrier.identities) is not tuple
                or type(self.carrier.source) is not str
                or any(type(identity) is not str for identity in self.carrier.identities)):
            raise UnicursalShapeError('exact declared Carrier required')
        n = self.arity
        if n < 2:
            raise UnicursalShapeError('carrier arity must be at least two')
        if type(self.stride) is not int or not 1 <= self.stride < n:
            raise UnicursalShapeError('stride must be a canonical nonzero carrier residue')
        if gcd(self.stride, n) != 1:
            raise UnicursalShapeError('stride must be coprime to arity')
        if type(self.start) is not int or not 0 <= self.start < n:
            raise UnicursalShapeError('start must be a canonical carrier residue')
        object.__setattr__(self, 'parent_radius', _positive(self.parent_radius))
        object.__setattr__(self, 'coupling_scale', _positive(self.coupling_scale))

        # Verify the retained carrier against its own constructor and index.
        canonical = Carrier(self.carrier.identities, self.carrier.source)
        if self.carrier._index != canonical._index:
            raise UnicursalShapeError('carrier identity mismatch')

        geometry = build_modular_orbit_geometry(n, self.stride)
        # Read the multiplication action targets in source order. Iterating
        # geometry.orbits would describe a different (multiplicative) walk.
        vertices = tuple((self.start + target) % n for _, target in geometry.action)
        edges = tuple(zip(vertices, vertices[1:] + vertices[:1]))
        turns = tuple(self.turn(index) for index in vertices)
        object.__setattr__(self, 'vertices', vertices)
        object.__setattr__(self, 'edges', edges)
        object.__setattr__(self, 'turns', turns)

    @property
    def arity(self):
        return len(self.carrier.identities)

    @property
    def radius(self):
        return self.parent_radius * self.coupling_scale

    @property
    def source(self):
        return self.carrier.source

    def turn(self, index):
        """Exact turn of a canonical bearing index, not its walk ordinal."""
        if type(index) is not int or not 0 <= index < self.arity:
            raise UnicursalShapeError('canonical bearing index required')
        return self.turn_of(self.carrier.identities[index])

    def turn_of(self, identity):
        """Exact native angular bearing of an admitted carrier identity."""
        return self.carrier.turn(identity)

    def pair_distance(self, left, right):
        """Abstract equidistant carrier metric at this radius, not planar distance."""
        return self.carrier.initial_distance(left, right, self.radius)

    def record(self):
        result = {
            'schema': SCHEMA,
            'carrier': {'identities': list(self.carrier.identities),
                        'source': self.source},
            'parent_radius': _pair(self.parent_radius),
            'coupling_scale': _pair(self.coupling_scale), 'radius': _pair(self.radius),
            'turns': [_pair(turn) for turn in self.turns],
        }
        return result


def build_unicursal_shape(carrier: Carrier, *, stride: int, start: int = 0,
                          parent_radius: int | Fraction = 1,
                          coupling_scale: int | Fraction = Fraction(1, 2)) -> UnicursalShape:
    """Construct a unicursal visible shape; noncoprime strides are not admitted."""
    return UnicursalShape(carrier, stride, start, parent_radius, coupling_scale)


def replay_unicursal_shape(record) -> UnicursalShape:
    """Derive start and directed stride from the first two turns, then check every turn."""
    keys = {'schema', 'carrier', 'parent_radius',
            'coupling_scale', 'radius', 'turns'}
    if type(record) is not dict or record.keys() != keys or record['schema'] != SCHEMA:
        raise UnicursalShapeError('shape record schema mismatch')
    data = record['carrier']
    if (type(data) is not dict or data.keys() != {'identities', 'source'}
            or type(data['identities']) is not list or type(data['source']) is not str
            or any(type(identity) is not str for identity in data['identities'])):
        raise UnicursalShapeError('carrier record schema mismatch')
    try:
        carrier = Carrier(tuple(data['identities']), data['source'])
        turns = record['turns']
        n = len(carrier.identities)
        if type(turns) is not list or len(turns) != n or n < 2:
            raise UnicursalShapeError('one turn per vertex required')
        a, b = (_rational(t) * n for t in turns[:2])
        if any(t.denominator != 1 or not 0 <= t < n for t in (a, b)):
            raise UnicursalShapeError('turn outside carrier')
        shape = build_unicursal_shape(
            carrier, stride=(b.numerator - a.numerator) % n, start=a.numerator,
            parent_radius=_rational(record['parent_radius']),
            coupling_scale=_rational(record['coupling_scale']))
    except (TypeError, ValueError) as exc:
        raise UnicursalShapeError('invalid shape construction') from exc
    if not _exact_equal(record, shape.record()):
        raise UnicursalShapeError('shape geometry does not replay exactly')
    return shape


__all__ = ['UnicursalShape', 'UnicursalShapeError', 'build_unicursal_shape',
           'replay_unicursal_shape']
# ratios: loc_comments=132:61 imports_exports=9:5 calls_definitions=71:17

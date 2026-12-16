# ratios: loc_comments=468:115 imports_exports=9:17 calls_definitions=243:77
# === MODULE_BUILD ===
# id: ucns_attachment_stack
#   module_name: attachment_stack
#   module_kind: engine
#   summary: exact expression geometry for recursive dyadic stacks and attachment views
#   owner: Erin Spencer
#   public_surface: Scalar, Direction, Point, Ray, Closed, GeometricHistory, DiskStack, AttachmentJoin, stack, join, common_view, attached_view, recover_common, recover_scalar_rays, project_scalar_motion, attach, display
#   internal_surface: exact displacement and orientation arithmetic; optional archival labels are not operands
#   auth_boundary: none
#   storage_boundary: immutable in-memory constructions; graph codec is separate
#   network_boundary: none
#   user_data_boundary: caller supplied identities and sources stay in memory
#   admin_only: false
#   tests: tests/test_attachment_stack.py
#   rollout: explicit versioned planar construction; closed-bearing candidates require a named choice
#   rollback: select the historical ordinal profile explicitly; never rewrite old receipts
#   requires: ordinal_affixiation_geometry, unicode_scalar_bearing
#   unresolved: closed-construction bearing selection and native Mobius lift
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: attachment_stack_recurrence
#   given: ordered primitive or explicitly bound closed participants
#   then: each append halves earlier parent radii, advances their disk depths, and inherits the preceding placement heading and endpoint
# id: attachment_geometry_without_evidence
#   given: admitted turns, local radii and the selected geometric operations
#   then: construction and direction algebra require no digest, source, record, identity label or child lookup
# id: attachment_recursive_origins
#   given: a Unicode disc construction, including rigid joins and repeated occurrences
#   then: its normalized origin products recover grouping independently of labels and projected headings
# id: attachment_scalar_projection
#   given: the rays of one direct scalar disc stack and its SPACE direction
#   then: increasing dyadic radii and successive heading differences recover the exact scalar sequence, not a grouping claim
# id: attachment_stack_views
#   given: common-origin or attached-origin exact expressions and their root frame
#   then: prefix sums and differences recover the same ordered local rays without glyph labels or a stored SPACE object
# id: attachment_stack_closure
#   given: closed participants including repeated interiors
#   then: parent stacking retains each occurrence and unchanged child-local geometry; no closed bearing is chosen implicitly
# id: attachment_scalar_motion
#   given: an ordered sequence of scalar displacements and closed scalar stacks
#   then: the actual unreduced additive displacements determine both the sum and scalar projection; neither is an inverse of the entire recursive structure
# id: scalar_disc_stack_addition
#   given: a disc stack of Unicode scalar occurrences and closed scalar stacks
#   then: the same construction carries ordinal rays and the frame-scaled sum of its operands' complete vectors, including zero and repeated children
# id: attachment_stack_transport
#   given: an explicit attachment occurrence and incoming closed stack
#   then: rigid transport preserves incoming local radii and recoverable interiors without another halving
# id: attachment_stack_display_boundary
#   given: exact expressions outside finite floating display range
#   then: display refuses numerical collapse while exact construction remains available
# === END CONTRACTS ===
"""Recursive planar attachment, with exact constructive coordinate expressions.

GPT generated; context, prompt Erin Spencer.

Usage::

    from ucns.ordinal_affixiation import Carrier, Participant
    c = Carrier(tuple(' ABC'), 'example-v1')
    word = stack('AB', tuple(Participant.atom(c, x) for x in 'AB'),
                 relation='ordered', source='example')
    parent = stack('AB AB', (Closed(word, 'exit-heading-v1'),) * 2,
                   relation='explicit-pair', source='example')

Both closed-bearing policies are named, unselected candidates. The stack law
itself is fixed. Coordinates are exact sums of rational-length directed rays;
endpoint directions are exact normalized sums, not rounded angles. Expression
equality is NOT a complete decision procedure for geometric equality. The
optional display is lossy and never participates in construction or receipts.
No physical camera law or native Mobius/sheet transport is asserted.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
from itertools import groupby
import math

from . import origin_lines
from .scalar_bearing import scalar_from_turn, unicode_scalar_turn
from .ordinal_affixiation import Participant, _integer, _positive, _text

POLICIES = ('root-endpoint-v1', 'exit-heading-v1')


def _fraction(value):
    if isinstance(value, bool) or not isinstance(value, (int, Fraction)):
        raise ValueError('exact integer or Fraction required')
    return Fraction(value)


def _pair(value):
    return [value.numerator, value.denominator]


@dataclass(frozen=True, slots=True)
class _Endpoint:
    """Exact nonzero vector up to positive scale, not a construction reference."""
    terms: tuple

    @property
    def key(self):
        return tuple((direction.key, length) for direction, length in self.terms)

    def record(self):
        return Point(self.terms).record()


def _factor_terms(items):
    if not isinstance(items, tuple):
        raise TypeError('endpoint factors must be a tuple')
    for item in items:
        if not isinstance(item, tuple) or len(item) != 2:
            raise ValueError('invalid endpoint factor')
        vector, power = item
        if type(power) is not int:
            raise TypeError('integer power required')
        if isinstance(vector, _Endpoint):
            yield vector, power
            continue
        if not isinstance(vector, (GeometricHistory, DiskStack, AttachmentJoin)):
            raise TypeError('closed construction required')
        if vector.endpoint_nonzero() is not True:
            raise ValueError('ENDPOINT_DIRECTION_REQUIRES_NONZERO_PROOF')
        # Discard the source construction here. Only a nonzero displacement
        # enters the direction algebra. Opposite directions subtract exactly.
        terms = _add_points((vector.endpoint,)).terms
        if not terms:
            raise ValueError('ENDPOINT_DIRECTION_REQUIRES_NONZERO_PROOF')
        scale = abs(terms[0][1])
        yield _Endpoint(tuple((d, q / scale) for d, q in terms)), power


@dataclass(frozen=True, slots=True, eq=False)
class Direction:
    """Rational turn times normalized, exact displacement factors only."""
    turn: Fraction = Fraction(0)
    endpoints: tuple = ()

    def __post_init__(self):
        turn = _fraction(self.turn)
        factors = []
        for vector, power in _factor_terms(self.endpoints):
            if len(vector.terms) == 1:
                # Unit(r u) = u for r > 0. A negative coefficient reverses u.
                (direction, length), = vector.terms
                turn += power * (direction.turn + (Fraction(1, 2) if length < 0 else 0))
                factors.extend((v, p * power) for v, p in direction.endpoints)
            else:
                factors.append((vector, power))
        factors.sort(key=lambda item: item[0].key)
        reduced = []
        for vector, terms in groupby(factors, key=lambda item: item[0]):
            power = sum(p for _, p in terms)
            if power:
                reduced.append((vector, power))
        object.__setattr__(self, 'turn', turn % 1)
        object.__setattr__(self, 'endpoints', tuple(reduced))

    @property
    def key(self):
        return self.turn, tuple((v.key, p) for v, p in self.endpoints)

    def __eq__(self, other):
        return isinstance(other, Direction) and self.key == other.key

    def __hash__(self):
        return hash(self.key)

    def compose(self, other):
        if not isinstance(other, Direction):
            raise TypeError('Direction required')
        return Direction(self.turn + other.turn, self.endpoints + other.endpoints)

    def inverse(self):
        return Direction(-self.turn, tuple((v, -p) for v, p in self.endpoints))

    def record(self):
        return {'turn': _pair(self.turn),
                'unit_endpoints': [[v.record(), p] for v, p in self.endpoints]}


@dataclass(frozen=True, slots=True)
class Point:
    """Exact planar vector expression; origin is the empty sum, not Structural Null."""
    terms: tuple = ()

    def __post_init__(self):
        if not isinstance(self.terms, tuple):
            raise TypeError('terms must be a tuple')
        terms = []
        for direction, coefficient in self.terms:
            if not isinstance(direction, Direction):
                raise TypeError('term direction must be a Direction')
            terms.append((direction, _fraction(coefficient)))
        terms.sort(key=lambda item: item[0].key)
        reduced = []
        for direction, group in groupby(terms, key=lambda item: item[0]):
            coefficient = sum(q for _, q in group)
            if coefficient:
                reduced.append((direction, coefficient))
        object.__setattr__(self, 'terms', tuple(reduced))

    def __add__(self, other):
        if not isinstance(other, Point):
            return NotImplemented
        return Point(self.terms + other.terms)

    def __sub__(self, other):
        return self + other.scaled(-1)

    def scaled(self, factor):
        factor = _fraction(factor)
        return Point(tuple((d, q * factor) for d, q in self.terms))

    def rotated(self, direction):
        return Point(tuple((d.compose(direction), q) for d, q in self.terms))

    def record(self):
        return [{'direction': d.record(), 'coefficient': _pair(q)} for d, q in self.terms]


def _add_points(points):
    """Add complete vectors and reduce exact antipodes in the same direction basis."""
    terms = []
    for point in points:
        for direction, coefficient in point.terms:
            if direction.turn >= Fraction(1, 2):
                direction = Direction(direction.turn - Fraction(1, 2), direction.endpoints)
                coefficient = -coefficient
            terms.append((direction, coefficient))
    return Point(tuple(terms))


@dataclass(frozen=True, slots=True)
class Ray:
    radius: Fraction
    heading: Direction

    def __post_init__(self):
        object.__setattr__(self, 'radius', _positive(self.radius))
        if not isinstance(self.heading, Direction):
            raise TypeError('ray heading requires a Direction')

    @property
    def vector(self):
        return Point(((self.heading, self.radius),))

    def record(self):
        return {'radius': _pair(self.radius), 'heading': self.heading.record()}


@dataclass(frozen=True, slots=True, init=False)
class Scalar:
    """Admit a scalar once. The exact turn is its entire stored state."""
    turn: Fraction

    def __init__(self, identity: str):
        object.__setattr__(self, 'turn', unicode_scalar_turn(identity))

    @property
    def identity(self):
        return scalar_from_turn(self.turn)


@dataclass(frozen=True, slots=True)
class Closed:
    """An atomic participant retaining its interior and explicit candidate binding."""
    interior: GeometricHistory | DiskStack | AttachmentJoin
    bearing: str

    def __post_init__(self):
        if not isinstance(self.interior, (GeometricHistory, DiskStack, AttachmentJoin)):
            raise TypeError('an already closed native construction is required')
        if self.bearing not in POLICIES:
            raise ValueError('CLOSED_BEARING_POLICY_REQUIRED')

    @property
    def direction(self):
        if self.bearing == 'exit-heading-v1':
            return self.interior.projection.exit_heading
        # A finite dyadic stack cannot have a zero endpoint: its newest radius
        # exceeds the sum of every earlier radius, regardless of directions.
        return Direction(endpoints=((self.interior.projection, 1),))


@dataclass(frozen=True, slots=True)
class GeometricHistory:
    """Placement, additive motion and normalized origin products when available.

    A dyadic frame has a common radius. A rigid terminal join retains the
    placement radii without a common frame contraction. Neither needs labels.
    """
    radius: Fraction | None
    rays: tuple[Ray, ...]
    additive_path: tuple[Ray, ...] | None
    origins: tuple | None = field(default=None, repr=False)

    def __post_init__(self):
        if not isinstance(self.rays, tuple) or not self.rays or not all(isinstance(r, Ray) for r in self.rays):
            raise ValueError('NONEMPTY_RAYS_REQUIRED')
        if self.radius is not None:
            radius = _positive(self.radius)
            object.__setattr__(self, 'radius', radius)
            if self.rays[-1].radius * 2 != radius or any(
                    b.radius != 2 * a.radius for a, b in zip(self.rays, self.rays[1:])):
                raise ValueError('DYADIC_RADIUS_SEQUENCE_REQUIRED')
        if self.additive_path is not None and (
                not isinstance(self.additive_path, tuple) or not self.additive_path or
                any(not isinstance(r, Ray) or r.heading.endpoints for r in self.additive_path)):
            raise ValueError('SCALAR_DISPLACEMENT_REQUIRED')

    @property
    def history(self):
        return self

    @property
    def projection(self):
        return self

    @classmethod
    def stack(cls, operands, *, radius=1, _project=False):
        """Apply dyadic placement and propagate unreduced scalar displacements."""
        radius = _positive(radius)
        if not isinstance(operands, tuple) or not operands:
            raise ValueError('nonempty immutable participants required')
        heading, rays = Direction(), []
        motion = []
        n = len(operands)
        for i, part in enumerate(operands):
            if isinstance(part, Direction):
                direction = part
                motion = None  # A registry position is not a Unicode scalar.
            elif isinstance(part, Scalar):
                direction = Direction(part.turn)
                if motion is not None:
                    motion.append(Ray(radius, direction))
            elif isinstance(part, Closed):
                direction = part.direction
                if motion is not None:
                    child = part.interior.projection
                    path = child.additive_path
                    if path is None or child.radius is None:
                        motion = None
                    elif radius == 1:
                        motion.extend(path)
                    else:
                        motion.extend(Ray(radius * r.radius, r.heading) for r in path)
            else:
                raise TypeError('declared primitive or explicitly bound closed stack required')
            heading = heading.compose(direction)
            rays.append(Ray(radius / (1 << (n - i)), heading))
        return cls(radius, tuple(rays), None if motion is None else tuple(motion),
                   None if _project else _origins(operands))

    @classmethod
    def join(cls, incoming, outgoing):
        """Rigid terminal attachment, not a new dyadic frame."""
        if not isinstance(incoming, cls) or not isinstance(outgoing, cls):
            raise TypeError('geometric histories required')
        rays = incoming.rays + common_view(outgoing, space=incoming.exit_heading)
        a, b = incoming.additive_path, outgoing.additive_path
        products = (None if incoming.origins is None or outgoing.origins is None else
                    origin_lines.hinge(incoming.origins, outgoing.origins))
        return cls(None, rays, None if a is None or b is None else a + b, products)

    @property
    def exit_heading(self):
        return self.rays[-1].heading

    @property
    def endpoint(self):
        return Point(tuple((ray.heading, ray.radius) for ray in self.rays))

    @property
    def additive_resultant(self):
        """For scalar stacks, R times the sum of unit scalar vectors and whole child sums."""
        if self.radius is None or self.additive_path is None:
            raise ValueError('SCALAR_STACK_ADDITION_REQUIRED')
        return _add_points(ray.vector for ray in self.additive_path)

    def recover(self):
        """Scalar projection only. No label fallback and no grouping inference."""
        if self.additive_path is None:
            raise ValueError('SCALAR_MOTION_REQUIRED')
        return project_scalar_motion(self.additive_path)

    def record(self):
        """Only exact geometry. Missing origins explicitly denote projection loss."""
        return {'radius': None if self.radius is None else _pair(self.radius),
                'rays': [r.record() for r in self.rays],
                'origins': None if self.origins is None else origin_lines.products_record(self.origins),
                'motion': None if self.additive_path is None else [r.record() for r in self.additive_path]}

    def endpoint_nonzero(self):
        """Exact sufficient proof; unresolved algebra never becomes a unit vector.

        Pure prime-order rational directions use Phi_p=1+X+...+X**(p-1).
        Mixed/radical directions use strict triangle dominance when available.
        False means proved zero; None means this implementation cannot decide.
        """
        lengths = [ray.radius for ray in self.rays]
        if 2 * max(lengths) > sum(lengths):
            return True
        if any(ray.heading.endpoints for ray in self.rays):
            return None
        orders = {ray.heading.turn.denominator for ray in self.rays} - {1}
        if not orders:
            return True
        if len(orders) != 1:
            return None
        p = orders.pop()
        if any(p % d == 0 for d in range(2, math.isqrt(p) + 1)):
            return None
        coefficients = [Fraction(0)] * p
        for ray in self.rays:
            coefficients[int(ray.heading.turn * p)] += ray.radius
        return any(q != coefficients[-1] for q in coefficients[:-1])


@dataclass(frozen=True, slots=True, eq=False)
class DiskStack:
    identity: str | None
    participants: tuple
    relation: str | None
    source: str | None
    radius: Fraction = Fraction(1)
    rays: tuple = field(init=False, repr=False)
    additive_path: tuple[Ray, ...] | None = field(init=False, repr=False)

    def __post_init__(self):
        for name in ('identity', 'relation', 'source'):
            if getattr(self, name) is not None:
                _text(getattr(self, name), name)
        object.__setattr__(self, 'radius', _positive(self.radius))
        if not isinstance(self.participants, tuple) or not self.participants:
            raise ValueError('nonempty immutable participants required')
        # Convert historical registry positions only at the input boundary.
        admitted = tuple(Direction(p.carrier.turn(p.identity))
                         if isinstance(p, Participant) and p.interior is None else p
                         for p in self.participants)
        path = GeometricHistory.stack(admitted, radius=self.radius, _project=True)
        object.__setattr__(self, 'rays', path.rays)
        object.__setattr__(self, 'additive_path', path.additive_path)

    @property
    def projection(self):
        return GeometricHistory(self.radius, self.rays, self.additive_path)

    @property
    def history(self):
        return GeometricHistory(self.radius, self.rays, self.additive_path, self.origin_geometry())

    @property
    def exit_heading(self):
        return self.projection.exit_heading

    @property
    def endpoint(self):
        return self.projection.endpoint

    @property
    def additive_resultant(self):
        return self.projection.additive_resultant

    def depth(self, ordinal):
        _integer(ordinal, 'ordinal')
        if ordinal >= len(self.rays):
            raise IndexError('ordinal outside stack')
        return len(self.rays) - ordinal

    def append(self, participant, *, identity=None, source=None):
        return stack(identity, self.participants + (participant,),
                     relation=self.relation, source=source, radius=self.radius)

    def recover(self):
        """Project scalars from motion. This does not infer nesting from a sum."""
        return self.projection.recover()

    def endpoint_nonzero(self):
        return self.projection.endpoint_nonzero()

    def origin_geometry(self):
        """Materialize normalized products only when requested (quadratic space)."""
        return _origins(self)

    def record(self):
        return self.history.record()


def stack(identity=None, participants=(), *, relation=None, source=None, radius=Fraction(1)):
    """Close the same ordered dyadic operation at any declared consuming scale."""
    return DiskStack(identity, participants, relation, source, radius)


def recover_scalar_rays(rays, *, space=Direction()):
    """Invert a direct scalar frame only. A ray view cannot certify its domain.

    The radius, not the container order, fixes each occurrence. The relative
    heading undoes composition even when the previous turn wrapped through SPACE.
    """
    if not isinstance(space, Direction):
        raise TypeError('SPACE direction required')
    rays = tuple(rays)
    if not rays or not all(isinstance(ray, Ray) for ray in rays):
        raise ValueError('NONEMPTY_RAYS_REQUIRED')
    result = []
    previous, radius = space, None
    for ray in sorted(rays, key=lambda r: r.radius):
        if radius is not None and ray.radius != 2 * radius:
            raise ValueError('DYADIC_RADIUS_SEQUENCE_REQUIRED')
        local = ray.heading.compose(previous.inverse())
        if local.endpoints:
            raise ValueError('DIRECT_SCALAR_BEARING_REQUIRED')
        result.append(scalar_from_turn(local.turn))
        previous, radius = ray.heading, ray.radius
    return tuple(result)


def project_scalar_motion(path):
    """Read absolute scalar directions from the ordered path before vector reduction."""
    result = []
    for ray in path:
        if not isinstance(ray, Ray) or ray.heading.endpoints:
            raise ValueError('SCALAR_DISPLACEMENT_REQUIRED')
        result.append(scalar_from_turn(ray.heading.turn))
    if not result:
        raise ValueError('EMPTY_SCALAR_PATH')
    return tuple(result)


@dataclass(frozen=True, slots=True, eq=False)
class AttachmentJoin:
    """Closed terminal attachment retaining both components without contraction."""
    identity: str | None
    left: DiskStack | AttachmentJoin
    right: DiskStack | AttachmentJoin
    relation: str | None
    source: str | None
    rays: tuple = field(init=False, repr=False)
    additive_path: tuple[Ray, ...] | None = field(init=False, repr=False)

    def __post_init__(self):
        for name in ('identity', 'relation', 'source'):
            if getattr(self, name) is not None:
                _text(getattr(self, name), name)
        if not all(isinstance(x, (DiskStack, AttachmentJoin)) for x in (self.left, self.right)):
            raise TypeError('closed native components required')
        path = GeometricHistory.join(self.left.projection, self.right.projection)
        object.__setattr__(self, 'rays', path.rays)
        object.__setattr__(self, 'additive_path', path.additive_path)

    @property
    def projection(self):
        return GeometricHistory(None, self.rays, self.additive_path)

    @property
    def history(self):
        return GeometricHistory(None, self.rays, self.additive_path, self.origin_geometry())

    @property
    def exit_heading(self):
        return self.projection.exit_heading

    @property
    def endpoint(self):
        return self.projection.endpoint

    def recover(self):
        return self.projection.recover()

    def origin_geometry(self):
        """Preserve the rigid cut independently of its terminal projection."""
        return _origins(self)

    def record(self):
        return self.history.record()

    def endpoint_nonzero(self):
        return self.projection.endpoint_nonzero()


def _origins(root):
    """Fold exact turns and already closed subspaces, never archival identities."""
    work, values = [root], []
    if isinstance(root, tuple):
        work = [(origin_lines.close, len(root)), *reversed(root)]
    while work:
        item = work.pop()
        if isinstance(item, Scalar):
            values.append(origin_lines.line(item.turn))
        elif isinstance(item, DiskStack):
            work.append((origin_lines.close, len(item.participants)))
            work.extend(reversed(item.participants))
        elif isinstance(item, AttachmentJoin):
            work.extend(((origin_lines.hinge, 2), item.right, item.left))
        elif isinstance(item, Closed):
            work.append(item.interior)
        elif isinstance(item, GeometricHistory) and item.origins is not None:
            values.append(item.origins)
        elif isinstance(item, tuple):
            operation, count = item
            values[-count:] = [operation(*values[-count:])]
        else:
            return None  # A projection or registry cannot supply missing interiors.
    return values[0]


def join(identity=None, left=None, right=None, *, relation=None, source=None):
    """Close an explicitly declared terminal join; never split domain input."""
    return AttachmentJoin(identity, left, right, relation, source)


def common_view(construction, *, space=Direction()):
    """One displayed origin; root SPACE stays explicit in the caller's view."""
    if not isinstance(construction, (GeometricHistory, DiskStack, AttachmentJoin)):
        raise TypeError('closed native construction required')
    return tuple(Ray(ray.radius, space.compose(ray.heading)) for ray in construction.rays)


def attached_view(rays, *, origin=Point()):
    """Prefix-sum transport: every row is (local origin, placed endpoint)."""
    rows, point = [], origin
    for ray in rays:
        endpoint = point + ray.vector
        rows.append((point, endpoint))
        point = endpoint
    return tuple(rows)


def recover_common(rows, *, origin=Point()):
    """Recover local rays from exact differences; no labels or reset heading."""
    rays, previous = [], origin
    for start, end in rows:
        if start != previous:
            raise ValueError('ATTACHMENT_CHAIN_MISMATCH')
        terms = (end - start).terms
        if len(terms) != 1 or terms[0][1] <= 0:
            raise ValueError('SINGLE_POSITIVE_RAY_REQUIRED')
        rays.append(Ray(terms[0][1], terms[0][0]))
        previous = end
    return tuple(rays)


def attach(left, ordinal, right):
    """Transport right at one left occurrence; returns recoverable exact rows.

    The caller retains both closed stacks and the selected occurrence. This
    transport does not independently close or parse a compound relation.
    """
    _integer(ordinal, 'ordinal')
    if ordinal >= len(left.rays):
        raise IndexError('ordinal outside construction')
    anchor = attached_view(left.rays)[ordinal][1]
    return attached_view(common_view(right, space=left.rays[ordinal].heading), origin=anchor)


def display(point):
    """Lossy complex coordinate; raises on underflow/overflow/zero normalization.

    Evaluate the expression by postorder, without a child registry.
    """
    if not isinstance(point, Point):
        raise TypeError('Point required')
    work, values = [(point, False)], []
    while work:
        vector, ready = work.pop()
        if not ready:
            work.append((vector, True))
            for direction, _ in reversed(vector.terms):
                work.extend((factor, False) for factor, _ in reversed(direction.endpoints))
            continue
        size = sum(len(d.endpoints) for d, _ in vector.terms)
        factors = iter(values[len(values) - size:])
        del values[len(values) - size:]
        terms = []
        for direction, q in vector.terms:
            value = float(q)
            if value == 0 or not math.isfinite(value):
                raise ArithmeticError('DISPLAY_RANGE; use exact expressions')
            turn = float(direction.turn)
            if direction.turn and (turn == 0 or turn == 1):
                raise ArithmeticError('DISPLAY_RANGE; exact turn rounded to zero')
            angle = math.tau * turn
            factor = complex(math.cos(angle), math.sin(angle))
            for _, power in direction.endpoints:
                factor *= next(factors) ** power
            terms.append(value * factor)
        result = complex(math.fsum(v.real for v in terms), math.fsum(v.imag for v in terms))
        if not math.isfinite(result.real) or not math.isfinite(result.imag):
            raise ArithmeticError('DISPLAY_RANGE; use exact expressions')
        if terms and result == 0:
            raise ArithmeticError('DISPLAY_COLLAPSE; use exact expressions')
        values.append(result / abs(result) if isinstance(vector, _Endpoint) else result)
    return values[0]
# ratios: loc_comments=468:115 imports_exports=9:17 calls_definitions=243:77

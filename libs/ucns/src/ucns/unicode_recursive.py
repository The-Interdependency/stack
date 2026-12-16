# ratios: loc_comments=292:68 imports_exports=5:9 calls_definitions=173:32
# === MODULE_BUILD ===
# id: unicode_recursive_geometry
#   module_name: unicode_recursive
#   module_kind: engine
#   summary: recursive exact vector addition with retained interiors and replay of declared local-frame placement
#   owner: Erin Spencer
#   public_surface: UnicodeSum, add_unicode, unicode_resultant, UnicodeClosedFrame, UnicodeObjectPlacement, close_unicode, validate_unicode, export_unicode_graph, replay_unicode_graph
#   internal_surface: iterative object validation and topological graph replay
#   auth_boundary: exact native objects and data integrity; no producer authentication
#   storage_boundary: immutable in-memory objects; caller owns serialization
#   network_boundary: none
#   user_data_boundary: caller text and provenance remain in returned objects
#   admin_only: false
#   tests: tests/test_unicode_recursive.py, tests/test_unicode_addition.py
#   rollout: recursive addition by default; explicit placement and v3 scalar bearings
#   rollback: select the pinned prior producer; rebuild from source
#   requires: unicode_gonol_geometry, ucns_attachment_stack
#   unresolved: physical sheet lift and general scale-transition laws beyond the declared addition
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: unicode_closed_objects_reenter
#   given: valid glyphs, scalar frames or already closed Unicode frames
#   then: the same constructor accepts their ordered occurrences without rebuilding labels or flattening interiors
# id: unicode_recursive_equal_radius
#   given: one positive exact parent radius and explicit closed-object bearings
#   then: sibling origins lie on that circle and child-local radii and scalar bit widths remain unchanged
# id: unicode_recursive_placement_inverse
#   given: a declared parent bearing and local-frame rotation
#   then: exact native translation and rotation place local points and invert without loss
# id: unicode_recursive_declared_placement_exact
#   given: caller-declared placement with an inexact geometric input
#   then: construction refuses rather than interpreting bit width as distance
# id: unicode_recursive_addition
#   given: ordered glyphs, scalar frames or completed objects without new placement bearings
#   then: exact planar vector addition carries their complete result into the next addition without normalization or an independent angle
# id: unicode_recursive_addition_retains_zero
#   given: a zero resultant or distinct groupings with the same resultant
#   then: complete operands, order, multiplicity and provenance remain addressable and the completed result participates again
# id: unicode_recursive_source_identity
#   given: ordered participants, relation and source provenance
#   then: all occurrences remain recoverable and distinct boundaries remain distinct
# id: unicode_recursive_graph_replay
#   given: a complete serialized Unicode object graph
#   then: iterative replay preserves shared interiors and every occurrence and rejects altered, cyclic, missing, extra or noncanonical records
# id: unicode_recursive_object_integrity
#   given: a forged native object or unsupported object type
#   then: validation refuses before admitting it to a new closed construction
# === END CONTRACTS ===
"""Recursive addition retains whole operands and carries the exact sum forward.

GPT generated; context, prompt Erin Spencer.

Usage: ``close_unicode((frame, frame), relation='addition', source='example')``
adds complete native operands; the resulting object can enter the same call
again. ``unicode_resultant(result)`` returns its exact native Point. A zero sum
needs no angle. The ordered object graph remains distinct from that projection.

Explicit ``bearings=...`` replays the existing declared rigid-placement contract.
Bit width is not a placement radius.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
from .attachment_stack import Direction, Point, _add_points
from .unicode_gonol import UnicodeGlyphGonol, UnicodeScalarFrame, UnicodeScalarPlacement
from .scalar_bearing import scalar_from_turn
import json


def _exact(value, *, positive=False):
    if type(value) is not int and not isinstance(value, Fraction):
        raise ValueError('EXACT_INTEGER_OR_FRACTION_REQUIRED')
    value = Fraction(value)
    if positive and value <= 0:
        raise ValueError('POSITIVE_RADIUS_REQUIRED')
    return value


def _text(value):
    if not isinstance(value, str) or not value:
        raise ValueError('NONEMPTY_PROVENANCE_REQUIRED')
    value.encode('utf-8', errors='strict')
    return value


def _pair(value):
    return [value.numerator, value.denominator]


def _supported(obj):
    if type(obj) not in (UnicodeGlyphGonol, UnicodeScalarFrame, UnicodeClosedFrame, UnicodeSum):
        raise TypeError('NATIVE_UNICODE_OBJECT_REQUIRED')


def _resultant(root):
    if type(root) is UnicodeSum:
        return root.resultant
    values = {}
    for obj in _ordered_objects(root):
        if type(obj) is UnicodeGlyphGonol:
            point = Point(((Direction(obj.turn), Fraction(1)),))
        elif type(obj) is UnicodeScalarFrame:
            point = _add_points(Point(((Direction(p.turn), p.radius),)) for p in obj.placements)
        elif type(obj) is UnicodeSum:
            point = obj.resultant
        else:
            point = _add_points(p.origin if type(p.interior) is UnicodeGlyphGonol else
                                p.to_parent(values[id(p.interior)]) for p in obj.placements)
        values[id(obj)] = _add_points((point,))
    return values[id(root)]


@dataclass(frozen=True, slots=True, eq=False)
class UnicodeSum:
    """An ordered whole whose exact vector sum participates without a new angle."""
    participants: tuple
    relation: str
    source: str
    radius: Fraction = Fraction(1)
    rotations: tuple | None = None
    resultant: Point = field(init=False)

    def __post_init__(self):
        _text(self.relation)
        _text(self.source)
        if not isinstance(self.participants, tuple) or not self.participants:
            raise ValueError('NONEMPTY_IMMUTABLE_PARTICIPANTS_REQUIRED')
        for child in self.participants:
            _supported(child)
        radius = _exact(self.radius, positive=True)
        rotations = (Fraction(0),) * len(self.participants) if self.rotations is None else self.rotations
        if not isinstance(rotations, tuple) or len(rotations) != len(self.participants):
            raise ValueError('ONE_ROTATION_PER_PARTICIPANT_REQUIRED')
        rotations = tuple(_exact(turn) % 1 for turn in rotations)
        point = _add_points(_resultant(child).rotated(Direction(turn)).scaled(radius)
                            for child, turn in zip(self.participants, rotations))
        object.__setattr__(self, 'radius', radius)
        object.__setattr__(self, 'rotations', rotations)
        object.__setattr__(self, 'resultant', point)

    def record(self):
        return export_unicode_graph(self)

    def recover(self):
        return _recover(self)

    @property
    def utf8(self):
        return self.recover().encode('utf-8')

    @property
    def utf32_be(self):
        return self.recover().encode('utf-32-be')


@dataclass(frozen=True, slots=True, eq=False)
class UnicodeObjectPlacement:
    """One retained child and its explicit embedding in a parent frame."""
    ordinal: int
    interior: object
    radius: Fraction
    turn: Fraction
    rotation: Fraction = Fraction(0)

    def __post_init__(self):
        if type(self.ordinal) is not int or self.ordinal < 0:
            raise ValueError('NONNEGATIVE_ORDINAL_REQUIRED')
        _supported(self.interior)
        object.__setattr__(self, 'radius', _exact(self.radius, positive=True))
        object.__setattr__(self, 'turn', _exact(self.turn) % 1)
        object.__setattr__(self, 'rotation', _exact(self.rotation) % 1)
        if type(self.interior) is UnicodeGlyphGonol and self.turn != self.interior.turn:
            raise ValueError('UNICODE_SCALAR_BEARING_MISMATCH')

    @property
    def origin(self):
        return Point(((Direction(self.turn), self.radius),))

    def to_parent(self, point):
        if not isinstance(point, Point):
            raise TypeError('NATIVE_POINT_REQUIRED')
        return self.origin + point.rotated(Direction(self.rotation))

    def to_local(self, point):
        if not isinstance(point, Point):
            raise TypeError('NATIVE_POINT_REQUIRED')
        return (point - self.origin).rotated(Direction(-self.rotation))

    def record(self):
        return {'ordinal': self.ordinal, 'interior': export_unicode_graph(self.interior),
                'radius': _pair(self.radius), 'turn': _pair(self.turn),
                'rotation': _pair(self.rotation), 'origin': self.origin.record()}


@dataclass(frozen=True, slots=True, eq=False)
class UnicodeClosedFrame:
    """A complete declared frame which can participate in another frame."""
    participants: tuple
    bearings: tuple
    relation: str
    source: str
    radius: Fraction = Fraction(1)
    rotations: tuple | None = None
    placements: tuple = field(init=False)

    def __post_init__(self):
        _text(self.relation)
        _text(self.source)
        if not isinstance(self.participants, tuple) or not self.participants:
            raise ValueError('NONEMPTY_IMMUTABLE_PARTICIPANTS_REQUIRED')
        if not isinstance(self.bearings, tuple) or len(self.bearings) != len(self.participants):
            raise ValueError('ONE_EXPLICIT_BEARING_PER_PARTICIPANT_REQUIRED')
        rotations = self.rotations
        if rotations is None:
            rotations = (Fraction(0),) * len(self.participants)
        if not isinstance(rotations, tuple) or len(rotations) != len(self.participants):
            raise ValueError('ONE_ROTATION_PER_PARTICIPANT_REQUIRED')
        radius = _exact(self.radius, positive=True)
        placements = tuple(UnicodeObjectPlacement(i, child, radius, turn, rotation)
                           for i, (child, turn, rotation) in enumerate(
                               zip(self.participants, self.bearings, rotations)))
        object.__setattr__(self, 'radius', radius)
        object.__setattr__(self, 'bearings', tuple(p.turn for p in placements))
        object.__setattr__(self, 'rotations', tuple(p.rotation for p in placements))
        object.__setattr__(self, 'placements', placements)

    def record(self):
        return export_unicode_graph(self)

    def recover(self):
        """Expand occurrences, not the deduplicated storage graph."""
        return _recover(self)

    @property
    def utf8(self):
        return self.recover().encode('utf-8')

    @property
    def utf32_be(self):
        return self.recover().encode('utf-32-be')


def _recover(root):
    chunks, pending = [], [root]
    while pending:
        obj = pending.pop()
        if type(obj) in (UnicodeClosedFrame, UnicodeSum):
            pending.extend(reversed(obj.participants))
        elif type(obj) is UnicodeScalarFrame:
            chunks.append(obj.recover())
        else:
            chunks.append(scalar_from_turn(obj.turn))
    return ''.join(chunks)


def _ordered_objects(root):
    """Identity-based visitation detects even forged cyclic objects."""
    pending, active, done = [(root, False)], set(), set()
    while pending:
        obj, ready = pending.pop()
        _supported(obj)
        key = id(obj)
        if key in done:
            continue
        if ready:
            active.remove(key)
            done.add(key)
            yield obj
        else:
            if key in active:
                raise ValueError('CYCLIC_UNICODE_OBJECT')
            active.add(key)
            pending.append((obj, True))
            if type(obj) in (UnicodeClosedFrame, UnicodeSum):
                pending.extend((child, False) for child in reversed(obj.participants))


def validate_unicode(root):
    """Validate retained objects by their actual construction, never a label."""
    for obj in _ordered_objects(root):
        if type(obj) is UnicodeGlyphGonol:
            expected = UnicodeGlyphGonol(obj.character)
        elif type(obj) is UnicodeScalarFrame:
            if (not isinstance(obj.placements, tuple) or not isinstance(obj.glyphs, tuple)
                    or len(obj.placements) != len(obj.glyphs)
                    or any(type(p) is not UnicodeScalarPlacement or type(glyph) is not UnicodeGlyphGonol
                           or p.glyph is not glyph for p, glyph in zip(obj.placements, obj.glyphs))):
                raise ValueError('UNICODE_PLACEMENT_INTERIOR_MISMATCH')
            expected = UnicodeScalarFrame(obj.text, obj.radius)
        elif type(obj) is UnicodeSum:
            expected = UnicodeSum(obj.participants, obj.relation, obj.source, obj.radius, obj.rotations)
        else:
            if (not isinstance(obj.placements, tuple)
                    or len(obj.placements) != len(obj.participants)
                    or any(type(p) is not UnicodeObjectPlacement or p.interior is not child
                           for p, child in zip(obj.placements, obj.participants))):
                raise ValueError('UNICODE_PLACEMENT_INTERIOR_MISMATCH')
            expected = UnicodeClosedFrame(obj.participants, obj.bearings, obj.relation,
                                          obj.source, obj.radius, obj.rotations)
        if type(obj) is UnicodeSum:
            valid = obj.resultant == expected.resultant
        elif type(obj) is UnicodeClosedFrame:
            valid = all((a.ordinal, a.radius, a.turn, a.rotation) ==
                        (b.ordinal, b.radius, b.turn, b.rotation)
                        for a, b in zip(obj.placements, expected.placements))
        else:
            valid = obj == expected
        if not valid:
            raise ValueError('UNICODE_GEOMETRY_MISMATCH')
    return root


def add_unicode(participants, *, relation, source, radius=1, rotations=None):
    """Add complete operands, retaining the exact sum rather than normalizing it."""
    if not isinstance(participants, tuple) or not participants:
        raise ValueError('NONEMPTY_IMMUTABLE_PARTICIPANTS_REQUIRED')
    for child in participants:
        validate_unicode(child)
    return UnicodeSum(participants, relation, source, radius, rotations)


def unicode_resultant(obj):
    """Return a verified exact native vector; a zero result has no forced bearing."""
    validate_unicode(obj)
    return _resultant(obj)


def close_unicode(participants, *, bearings=None, relation, source, radius=1, rotations=None):
    """Add at every scale by default; explicit bearings select declared placement."""
    if bearings is None:
        return add_unicode(participants, relation=relation, source=source, radius=radius, rotations=rotations)
    return validate_unicode(UnicodeClosedFrame(participants, bearings, relation,
                                               source, radius, rotations))


def export_unicode_graph(root):
    """Transport local frames. Provenance and display spellings are excluded."""
    validate_unicode(root)
    frames, offsets = [], {}
    for obj in _ordered_objects(root):
        if type(obj) is UnicodeGlyphGonol:
            frame = {'turn': _pair(obj.turn)}
        elif type(obj) is UnicodeScalarFrame:
            frame = {'radius': _pair(obj.radius), 'turns': [_pair(p.turn) for p in obj.placements]}
        else:
            frame = {'radius': _pair(obj.radius),
                     'rotations': [_pair(t) for t in obj.rotations],
                     'interiors': [offsets[id(p)] for p in obj.participants]}
            if type(obj) is UnicodeSum:
                frame['resultant'] = obj.resultant.record()
            else:
                frame['bearings'] = [_pair(t) for t in obj.bearings]
        offsets[id(obj)] = len(frames)
        frames.append(frame)
    return {'frames': frames}


def _rational(value):
    if (not isinstance(value, list) or len(value) != 2
            or any(type(v) is not int for v in value) or value[1] <= 0):
        raise ValueError('CANONICAL_RATIONAL_REQUIRED')
    number = Fraction(*value)
    if _pair(number) != value:
        raise ValueError('CANONICAL_RATIONAL_REQUIRED')
    return number


def replay_unicode_graph(record):
    """Recover a Unicode construction from local angular and radial data."""
    try:
        if (type(record) is not dict or set(record) != {'frames'}
                or type(record['frames']) is not list or not record['frames']):
            raise ValueError('NONEMPTY_GEOMETRY_REQUIRED')
        built, used = [], set()
        for data in record['frames']:
            if type(data) is not dict:
                raise ValueError('FRAME_REQUIRED')
            if 'turn' in data:
                obj = UnicodeGlyphGonol(scalar_from_turn(_rational(data['turn'])))
                local = {'turn': _pair(obj.turn)}
            elif 'turns' in data:
                text = ''.join(scalar_from_turn(_rational(t)) for t in data['turns'])
                obj = UnicodeScalarFrame(text, _rational(data['radius']))
                local = {'radius': _pair(obj.radius), 'turns': [_pair(p.turn) for p in obj.placements]}
            else:
                interiors = data['interiors']
                if type(interiors) is not list or not interiors:
                    raise ValueError('NONEMPTY_INTERIORS_REQUIRED')
                if any(type(i) is not int or not 0 <= i < len(built) for i in interiors):
                    raise ValueError('INVALID_INTERIOR_OFFSET')
                used.update(interiors)
                children = tuple(built[i] for i in interiors)
                rotations = tuple(map(_rational, data['rotations']))
                radius = _rational(data['radius'])
                if 'bearings' in data:
                    obj = UnicodeClosedFrame(children, tuple(map(_rational, data['bearings'])),
                                             'placement', 'geometry', radius, rotations)
                    local = {'bearings': [_pair(t) for t in obj.bearings]}
                else:
                    obj = UnicodeSum(children, 'sum', 'geometry', radius, rotations)
                    local = {'resultant': obj.resultant.record()}
                local.update(radius=_pair(obj.radius), rotations=[_pair(t) for t in obj.rotations])
                data = {k: v for k, v in data.items() if k != 'interiors'}
            if json.dumps(local, sort_keys=True) != json.dumps(data, sort_keys=True, allow_nan=False):
                raise ValueError('GEOMETRY_MISMATCH')
            built.append(obj)
        if len(used) != len(built) - 1:
            raise ValueError('UNATTACHED_FRAME')
        return built[-1]
    except (KeyError, TypeError, AttributeError, ArithmeticError, RecursionError) as exc:
        raise ValueError('INVALID_UNICODE_GEOMETRY') from exc

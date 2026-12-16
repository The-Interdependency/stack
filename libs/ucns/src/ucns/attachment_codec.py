# === MODULE_BUILD ===
# id: ucns_attachment_codec
#   module_name: attachment_codec
#   module_kind: adapter
#   summary: exact nested oriented rays and their inverse
#   owner: Erin Spencer
#   public_surface: export_graph, replay_graph, export_view, replay_view
#   internal_surface: strict exact data parsing and dyadic radius inversion
#   auth_boundary: no authentication
#   storage_boundary: caller owns persistence; this module performs no IO
#   network_boundary: none
#   user_data_boundary: only geometry and declared registries leave the caller
#   admin_only: false
#   tests: tests/test_attachment_stack.py
#   rollout: new schema; old ordinal records retain their old meanings
#   rollback: remove the explicit new codec API
#   requires: ucns_attachment_stack
#   unresolved: cryptographic authentication remains external
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: attachment_complete_replay
#   given: a serialized recursive stack or view
#   then: recover local rays and interiors without source strings or graph keys
# === END CONTRACTS ===
"""Recover from exact relative directions, dyadic radii and attached interiors.

No construction labels or digest keys are serialized. An explicit finite carrier
is a coordinate system. A turn alone does not identify which registry to use.
"""
from fractions import Fraction
import json

from .ordinal_affixiation import Carrier, Participant
from .scalar_bearing import scalar_from_turn
from .attachment_stack import (Scalar, Closed, Direction, Point, DiskStack, AttachmentJoin,
                               stack, join, common_view, attached_view, _Endpoint)


def _shape(value, keys):
    if not isinstance(value, dict) or set(value) != set(keys):
        raise ValueError('RECORD_SHAPE_MISMATCH')


def _rational(value):
    if (not isinstance(value, list) or len(value) != 2
            or any(type(v) is not int for v in value) or value[1] <= 0):
        raise ValueError('EXACT_CANONICAL_RATIONAL_REQUIRED')
    number = Fraction(*value)
    if [number.numerator, number.denominator] != value:
        raise ValueError('EXACT_CANONICAL_RATIONAL_REQUIRED')
    return number


def _same(left, right):
    return json.dumps(left, sort_keys=True, allow_nan=False) == json.dumps(right, sort_keys=True, allow_nan=False)


def export_graph(root):
    """Store each actual interior once. Offsets are local to this array."""
    offsets, frames, active = {}, [], set()
    work = [(root, False)]
    while work:
        item, ready = work.pop()
        key = id(item)
        if key in offsets:
            continue
        if ready:
            active.remove(key)
            frames.append(_frame(item, offsets))
            offsets[key] = len(frames) - 1
            continue
        if key in active:
            raise ValueError('CYCLIC_ATTACHMENT')
        active.add(key)
        work.append((item, True))
        if isinstance(item, AttachmentJoin):
            work.extend(((item.right, False), (item.left, False)))
        elif isinstance(item, DiskStack):
            work.extend((p.interior, False) for p in reversed(item.participants) if isinstance(p, Closed))
        else:
            raise ValueError('NATIVE_FRAME_REQUIRED')
    return {'frames': frames}


def _frame(root, offsets):
    if isinstance(root, AttachmentJoin):
        return {'hinge': [offsets[id(root.left)], offsets[id(root.right)]]}
    if not isinstance(root, DiskStack):
        raise ValueError('NATIVE_FRAME_REQUIRED')
    rows = []
    prior = Direction()
    for ray, part in zip(root.rays, root.participants, strict=True):
        local = ray.heading.compose(prior.inverse())
        row = {'radius': [ray.radius.numerator, ray.radius.denominator],
               'direction': local.record()}
        if isinstance(part, Closed):
            row['interior'] = offsets[id(part.interior)]
        elif isinstance(part, Participant) and part.interior is None:
            row['carrier'] = list(part.carrier.identities)
        elif not isinstance(part, Scalar):
            raise ValueError('UNSUPPORTED_OR_UNBOUND_INTERIOR')
        rows.append(row)
        prior = ray.heading
    return {'rays': rows}


def _operand(row, child_at):
    keys = {'radius', 'direction'}
    if 'interior' in row:
        _shape(row, keys | {'interior'})
        child = child_at(row['interior'])
        for policy in ('root-endpoint-v1', 'exit-heading-v1'):
            try:
                part = Closed(child, policy)
                if _same(part.direction.record(), row['direction']):
                    return part
            except ValueError:
                continue
        raise ValueError('NO_MATCHING_ATTACHED_DIRECTION')
    _shape(row, keys | ({'carrier'} if 'carrier' in row else set()))
    data = row['direction']
    _shape(data, ('turn', 'unit_endpoints'))
    angle = _rational(data['turn'])
    if not 0 <= angle < 1 or data['unit_endpoints'] != []:
        raise ValueError('PRIMITIVE_TURN_REQUIRED')
    if 'carrier' not in row:
        return Scalar(scalar_from_turn(angle))
    if type(row['carrier']) is not list:
        raise ValueError('CARRIER_REQUIRED')
    carrier = Carrier(tuple(row['carrier']), 'declared-carrier')
    index = angle * len(carrier.identities)
    if index.denominator != 1:
        raise ValueError('OFF_CARRIER')
    return Participant.atom(carrier, carrier.identities[index.numerator])


def _read(data, child_at):
    if type(data) is not dict:
        raise ValueError('GEOMETRY_REQUIRED')
    if 'hinge' in data:
        _shape(data, ('hinge',))
        if type(data['hinge']) is not list or len(data['hinge']) != 2:
            raise ValueError('TWO_SIDES_REQUIRED')
        left, right = data['hinge']
        return join(left=child_at(left), right=child_at(right))
    _shape(data, ('rays',))
    if type(data['rays']) is not list or not data['rays']:
        raise ValueError('NONEMPTY_FRAME_REQUIRED')
    rows = sorted(data['rays'], key=lambda r: _rational(r['radius']))
    radii = [_rational(row['radius']) for row in rows]
    if radii[0] <= 0 or any(b != 2*a for a, b in zip(radii, radii[1:])):
        raise ValueError('DYADIC_RADII_REQUIRED')
    return stack(participants=tuple(_operand(row, child_at) for row in rows), radius=2*radii[-1])


def replay_graph(record):
    """Recover spatial order from radii. Coincident bindings select endpoint first."""
    try:
        _shape(record, ('frames',))
        frames = record['frames']
        if type(frames) is not list or not frames:
            raise ValueError('NONEMPTY_GEOMETRY_REQUIRED')
        built, used = [], set()

        def child_at(i):
            if type(i) is not int or not 0 <= i < len(built):
                raise ValueError('INVALID_INTERIOR_OFFSET')
            used.add(i)
            return built[i]

        for frame in frames:
            built.append(_read(frame, child_at))
        if len(used) != len(built) - 1:
            raise ValueError('UNATTACHED_FRAME')
        return built[-1]
    except (TypeError, KeyError, IndexError, AttributeError, RecursionError) as exc:
        raise ValueError('INVALID_LOCAL_GEOMETRY') from exc


def export_view(root, *, kind='attached', space=Direction(), origin=Point()):
    """Self-contained exact view with root frame and every referenced interior."""
    if kind not in ('attached', 'common'):
        raise ValueError('UNKNOWN_VIEW')
    graph = export_graph(root)
    # Displacement factors have no child references to resolve.
    rays = common_view(root, space=space)
    rows = ([ray.record() for ray in rays] if kind == 'common' else
            [{'origin': a.record(), 'point': b.record()} for a, b in attached_view(rays, origin=origin)])
    body = {'schema': 'ucns.attachment-view.v3', 'kind': kind, 'graph': graph,
            'space': space.record(), 'origin': origin.record(), 'rows': rows}
    return body


def replay_view(record):
    _shape(record, ('schema', 'kind', 'graph', 'space', 'origin', 'rows'))
    if record['schema'] != 'ucns.attachment-view.v3':
        raise ValueError('VIEW_SCHEMA_MISMATCH')
    root = replay_graph(record['graph'])

    def direction(data):
        _shape(data, ('turn', 'unit_endpoints'))
        if not isinstance(data['unit_endpoints'], list):
            raise ValueError('DIRECTION_FACTORS_REQUIRED')
        factors = []
        for factor in data['unit_endpoints']:
            if not isinstance(factor, list) or len(factor) != 2 or type(factor[1]) is not int:
                raise ValueError('INVALID_DIRECTION_FACTOR')
            terms = []
            for term in factor[0]:
                _shape(term, ('direction', 'coefficient'))
                terms.append((direction(term['direction']), _rational(term['coefficient'])))
            if not terms:
                raise ValueError('EMPTY_ENDPOINT_FACTOR')
            vector = _Endpoint(Point(tuple(terms)).terms)
            factors.append((vector, factor[1]))
        return Direction(_rational(data['turn']), tuple(factors))

    space = direction(record['space'])
    if not isinstance(record['origin'], list):
        raise ValueError('ORIGIN_TERMS_REQUIRED')
    terms = []
    for term in record['origin']:
        _shape(term, ('direction', 'coefficient'))
        terms.append((direction(term['direction']), _rational(term['coefficient'])))
    origin = Point(tuple(terms))
    expected = export_view(root, kind=record['kind'], space=space, origin=origin)
    if not _same(expected, record):
        raise ValueError('VIEW_REPLAY_MISMATCH')
    return root, space, origin

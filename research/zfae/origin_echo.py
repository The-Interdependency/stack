"""Stack research. Use infer(echo.retain((a, b)), c) on intact UCNS frames.

The experimental attention chart adds its own local boundary. Raw proposals,
real whitespace and feedback never inherit a measurement-only constituent.
See ORIGIN.md for the decision rule and replay instructions.
"""
# === MODULE_BUILD ===
# id: zfae_origin_echo
# module_kind: inference
# public_surface: infer, evaluate, METRICS
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: zfae_origin_space
#   given: ordered input and retained episode star
#   then: measure origin and SPACE recursively without altering original occurrences
# id: zfae_origin_paths
#   given: directed geometric proposals
#   then: require the same occurrence through every field and every metric
# === END CONTRACTS ===
from dataclasses import dataclass
from fractions import Fraction as F
from functools import lru_cache, reduce
from math import isfinite, lcm
from operator import and_

import numpy as np
from english_gonol.lexical_grid import bearing
from ucns import joint_attention, normal_grid as grid, shape
from ucns.attention import compare

import echo

SPACE = bearing(' ')
METRICS = ('walk', 'perimeter', 'area', 'bend', 'twist', 'winding', 'forward',
           'centroid', 'spread', 'volume', 'normal_step', 'handedness')
LANES = ('geometry', *METRICS)
ZERO = (F(),) * len(METRICS)
CONTROLS = ('local_only', 'without_local', 'without_inner',
            'without_center', 'without_siblings')
MODES = ('baseline', 'origin_space', 'origin_only', 'space_only', 'neither',
         *LANES, *CONTROLS)


def _mean(xs):
    values = list(xs)
    return sum(values) / len(values) if values else F()


def _angles(values):
    return _mean(float(x)**2 for x in values if isfinite(x))


def _measure(frame, origin):
    """Use Cartesian zero for walks/clouds. It has no sector or polar turn."""
    node = shape._leaf(frame)
    rays = node['rays']
    keys = sorted({k for _, _, v in rays for k in v})
    points = shape._points(rays, {k: i+2 for i, k in enumerate(keys)})
    if origin:
        points = np.vstack((np.zeros(points.shape[1]), points))
    walk = shape._walk(points) if origin else node['walk']
    cloud = shape._cloud(points)
    dim = cloud['simplex_dimension']
    volume = cloud['volume']
    sectors = node['sectors']
    values = (
        float(walk['length'])**2, float(walk['closed_perimeter'])**2,
        abs(float(walk['signed_projected_area'])), _angles(walk['bends']),
        _angles(walk['dihedrals']), abs(node['walk']['closed_winding'] or 0),
        node['walk']['forward_turns'], float(cloud['balance'])**2,
        sum(float(x)**2 for x in cloud['spectrum']) / len(points),
        float(volume)**(2/dim) if dim and volume else 0,
        _mean(x+y-2*z for _, _, x, y, z in sectors),
        F(abs(sum(node['handedness'])), len(sectors)) if sectors else F(),
    )
    if not all(isfinite(x) and x >= 0 for x in values):
        raise ValueError('invalid shape measure')
    return tuple(map(F, values))


def _ray(p, contribution=ZERO):
    """Encode the 13 rational masses in UCNS units (one original plus copies)."""
    square = p.radius**2
    base = square + p.rise2
    masses = (base, *(base + square*x for x in contribution))
    unit = lcm(*(x.denominator for x in masses))
    return (p.turn, F(1, unit),
            tuple(x.numerator*(unit//x.denominator)-1 for x in masses))


@dataclass(frozen=True)
class _Chart:
    frame: tuple
    own: tuple
    total: tuple
    rays: tuple


def _chart(parts, origin, space):
    # A single local boundary precedes every ordered sequence. The structural
    # SPACE is terminal, like a primitive. No invented recursion at the origin.
    units = ((SPACE,) if space else ()) + parts
    frame = grid.sequence(x.frame if isinstance(x, _Chart) else x for x in units)
    own = _measure(frame, origin)
    total = list(own)
    rays = []
    for p, unit in zip(frame, units, strict=True):
        child = unit.total if isinstance(unit, _Chart) else ZERO
        if child is not ZERO:
            for i, q in enumerate(child):
                total[i] += p.radius**2 * q
        # An ordered chart carries its own shape at its exit. Child terms
        # appear on their actual spokes, once, including at a nested exit.
        terms = tuple(x+y for x, y in zip(child, own)) if p is frame[-1] else child
        rays.append(_ray(p, terms))
    return _Chart(frame, own, tuple(total), tuple(rays))


@lru_cache(maxsize=512)
def _lift(frame, origin, space):
    """Rebuild from relative turns, keeping all actual child and SPACE slots."""
    parts = []
    previous = F()
    for p in frame:
        parts.append(_lift(p.interior, origin, space) if p.interior
                     else (p.turn-previous) % 1)
        previous = p.turn
    return _chart(tuple(parts), origin, space)


def _segments(node):
    return tuple((t, r*r, (0,)*len(LANES)) for t, r, same in node['boundaries']
                 if same)


def _field(axes, rays):
    return joint_attention._field(axes, rays, len(LANES))


def _satellite(center, unit):
    satellite = grid.star((unit.frame if isinstance(unit, _Chart) else unit,))
    p = grid.centered(center.frame, satellite)[1] if center else satellite[0]
    return _ray(p, unit.total if isinstance(unit, _Chart) else ZERO)


def _intersect(*fields):
    return tuple(reduce(and_, column) for column in zip(*fields, strict=True))


def _trace(a, b, c, d, history, origin, space, controls=False):
    """One field per comparison. Axes keep raw occurrence indices throughout."""
    left, right, center, proposed = (_lift(x, origin, space) for x in (a, b, c, d))
    axes = tuple(p.turn for p in d)
    other = compare(right.frame, center.frame)
    _, tree = shape.inspect(compare(proposed.frame, other))
    inner = right.rays + center.rays + _segments(tree['children'][1])
    overlay = proposed.rays + inner + _segments(tree)
    near = _chart((right, proposed, center), origin, space)
    whole = _chart((left, right, proposed, center), origin, space)
    # The window has its own SPACE. Only its actual children align to the whole.
    focus = whole.frame[2 + int(space)]
    if focus.interior != proposed.frame or near.frame[1 + int(space)].interior != focus.interior:
        raise ValueError('detached focus')
    phase = focus.turn - proposed.frame[-1].turn
    carried = tuple((t+phase) % 1 for t in axes)
    siblings = tuple(_lift(x, origin, space) for x in history)
    # The star has a real center, a local SPACE spoke and no artificial walk.
    head = (whole, SPACE) if space else (whole,)
    placed = tuple(_satellite(center, x) for x in head)
    alone = center.rays + placed
    star = alone + tuple(_satellite(center, x) for x in siblings)
    fields = (_field(axes, inner), _field(axes, overlay), _field(axes, near.rays),
              _field(axes, whole.rays), _field(carried, star))
    paths = _intersect(*fields)
    if not controls:
        return paths
    bare = tuple(_satellite(None, x) for x in head + siblings)
    partial = (fields[:2], fields[2:], fields[1:],
               (*fields[:4], _field(carried, bare)), (*fields[:4], _field(carried, alone)))
    cuts = {name: reduce(and_, _intersect(*fs)) for name, fs in zip(CONTROLS, partial)}
    return paths, fields, cuts


def _paths(a, b, c, d, history, ablations):
    args = a, b, c, d, history
    main, fields, cuts = _trace(*args, True, True, controls=True)
    paths = dict(zip(LANES, main, strict=True), origin_space=reduce(and_, main), **cuts)
    if ablations:
        for name, o, s in (('origin_only', True, False), ('space_only', False, True),
                           ('neither', False, False)):
            remaining = _trace(*args, o, s)
            paths[name] = reduce(and_, remaining)
            if name == 'neither':
                paths['baseline'] = remaining[0]
    return paths, fields


def _decisions(state, present, ablations):
    field = grid.centered(echo._ordered(present), state)
    query, memory = grid.separate(field)
    episodes = tuple(echo._ordered(s.interior) for s in memory)
    modes = MODES if ablations else ('origin_space',)
    choices = {k: set() for k in modes}
    details = []
    for episode in episodes:
        if len(episode) != 2 or not all(p.interior for p in episode):
            raise ValueError('expected retained transitions')
        a, b = (p.interior for p in episode)
        for branch in echo._branch(a, b, query):
            if branch.reason not in ('embedded', 'closed'):
                continue
            d = branch.proposal
            paths, fields = _paths(a, b, query, d, episodes, ablations)
            if ablations:
                original, = echo._joint(a, b, query, episodes, (branch,))
                if paths['baseline'] != original.mask():
                    raise ValueError('unframed geometry differs from the original')
            details.append(dict(paths=paths, fields=fields, reason=branch.reason))
            for name in modes:
                if paths[name]:
                    choices[name].add(d)
    outputs = {k: ('closed', next(iter(v))) if len(v) == 1 else
               ('ambiguous' if v else 'absent', None) for k, v in choices.items()}
    return outputs, details


def evaluate(state, present):
    """Return control decisions and per-occurrence masks, before scoring."""
    return _decisions(state, present, True)


@dataclass(frozen=True)
class Result:
    status: str
    output: tuple | None
    state: tuple


def infer(state, present):
    """Run the full rule alone. Append only the unique raw result to memory."""
    outcomes, _ = _decisions(state, present, False)
    status, result = outcomes['origin_space']
    if result is None:
        return Result(status, None, state)
    episode = grid.sequence((echo._ordered(present), result))
    return Result(status, result, grid.star((*(s.interior for s in state), episode)))

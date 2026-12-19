"""Source-bound recursive polar phase candidate; unresolved directions refuse.

This consumes native UCNS frames and the existing Stack shape-lane definition.
It does not define a full-dimensional affine transport or a physical wave law.
See RECURSIVE_PHASE.md for its exact geometry, admission and scope.
"""
# === MODULE_BUILD ===
# id: zfae_recursive_polar_phase
#   module_name: recursive_phase
#   module_kind: inference
#   summary: Retain the polar first-moment candidate and refuse undefined nonempty directions
#   owner: Stack research/zfae
#   public_surface: Chart, Field, UndefinedPhase, infer
#   tests: none
#   rollout: explicit named research candidate
#   rollback: retain separately named historical operators
#   auth_boundary: none
#   storage_boundary: none
#   network_boundary: none
#   user_data_boundary: caller-owned native inputs
#   admin_only: false
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: recursive_polar_refusal
#   given: retained native child fields and an admitted proposal
#   then: transport the declared polar phase recursively or return unresolved with complete nonempty field and unchanged input state
# === END CONTRACTS ===
from dataclasses import dataclass
from fractions import Fraction as F
from functools import lru_cache, reduce
from operator import and_
import cmath
import math

from ucns import normal_grid as grid
from ucns.attention import compare
import echo
import origin_echo as source

LANES = source.LANES
DIRECTION_TOLERANCE = 1e-13
SUPPORT_TOLERANCE = 1e-12


def _rotation(turn):
    return cmath.rect(1, math.tau * float(turn))


@dataclass(frozen=True)
class Ray:
    """Native masses with directions derived from the retained child field."""
    native: tuple
    directions: tuple = ()
    child: object = None


@dataclass(frozen=True)
class Chart:
    """Retain the native chart, every child and every directional ray."""
    native: object
    parts: tuple
    rays: tuple
    directions: tuple

    @property
    def frame(self):
        return self.native.frame


class UndefinedPhase(ArithmeticError):
    """A nonempty retained field has no selected first-moment direction."""

    def __init__(self, lane, rays, normalized_moment, mass):
        self.lane = lane
        self.rays = tuple(rays)
        self.normalized_moment = normalized_moment
        self.mass = mass
        super().__init__(f"nonempty {lane} lane has an unresolved first-moment direction")


def _parts(rays):
    raw = tuple(r.native for r in rays)
    rows = tuple(source.joint_attention._moments(raw, len(LANES)))
    result = tuple((turn, (v[0], *(x-v[0] for x in v[1:]))) for turn, v in rows)
    if any(min(v) < 0 for _, v in result):
        raise ValueError('shape-lane mass is below its shared geometric base')
    return result


def _directions(rays):
    points = _parts(rays)
    totals = tuple(map(sum, zip(*(v for _, v in points), strict=True)))
    angles = tuple(r.directions or (_rotation(r.native[0]),)*len(LANES) for r in rays)
    directions = []
    for j, total in enumerate(totals):
        if not total:
            directions.append(0j)
            continue
        z = sum((m[j]/total)*turn[j] for (_, m), turn in zip(points, angles, strict=True))
        if abs(z) < DIRECTION_TOLERANCE:
            # Retain the actual nonempty field in the exception. No zero phase,
            # epsilon direction or arbitrary preferred ray replaces it.
            raise UndefinedPhase(LANES[j], rays, z, total)
        directions.append(z/abs(z))
    return tuple(directions)


def _attach(native_ray, child, own=None):
    if not isinstance(child, Chart):
        return Ray(native_ray)
    turn = native_ray[0]
    local = _rotation(turn)
    rotation = _rotation((turn-child.frame[-1].turn) % 1)
    directions = [rotation*child.directions[0]]
    for j, mass in enumerate(child.native.total):
        local_mass = own[j] if own is not None else 0
        if mass and local_mass:
            ratio = float(mass/(mass+local_mass))
            directions.append(ratio*rotation*child.directions[j+1]+(1-ratio)*local)
        else:
            directions.append(rotation*child.directions[j+1] if mass else local)
    return Ray(native_ray, tuple(directions), child)


def chart(parts):
    """Build native children first; retain the complex field at every depth."""
    parts = tuple(parts)
    native = source._chart(tuple(p.native if isinstance(p, Chart) else p for p in parts), True, True)
    units = (source.SPACE, *parts)
    rays = tuple(_attach(r, child, native.own if i == len(parts) else None)
                 for i, (r, child) in enumerate(zip(native.rays, units, strict=True)))
    return Chart(native, parts, rays, _directions(rays))


@lru_cache(maxsize=512)
def lift(frame):
    grid.read(frame)
    parts = []
    previous = F()
    for p in frame:
        parts.append(lift(p.interior) if p.interior else (p.turn-previous) % 1)
        previous = p.turn
    return chart(parts)


def _satellite(center, child):
    raw = source._satellite(center.native if center else None,
                            child.native if isinstance(child, Chart) else child)
    return _attach(raw, child)


@dataclass(frozen=True)
class Field:
    axes: tuple
    rays: tuple
    directions: tuple
    margins: tuple
    mask: int


def field(axes, rays):
    """Superpose all thirteen lane amplitudes before the support decision."""
    axes, rays = tuple(axes), tuple(rays)
    points = _parts(rays)
    directions = _directions(rays)
    total = sum(sum(masses) for _, masses in points)
    margins = []
    mask = 0
    for i, axis in enumerate(axes):
        front, back = [0]*len(LANES), [0]*len(LANES)
        for turn, masses in points:
            offset = 4*((turn-axis) % 1)
            if offset in (1, 3):
                continue
            side = back if 1 < offset < 3 else front
            for j, mass in enumerate(masses):
                side[j] += mass
        def energy(side):
            return abs(sum(math.sqrt(mass/total)*z for mass, z in zip(side, directions, strict=True)))**2
        margin = energy(front)-energy(back)
        margins.append(margin)
        if margin > SUPPORT_TOLERANCE:
            mask |= 1 << i
    return Field(axes, rays, directions, tuple(margins), mask)


def trace(a, b, c, d, history):
    """Return retained fields and one mask for the same original occurrence."""
    left, right, center, proposed = (lift(x) for x in (a, b, c, d))
    axes = tuple(p.turn for p in d)
    other = compare(right.frame, center.frame)
    _, tree = source.shape.inspect(compare(proposed.frame, other))
    inner = right.rays+center.rays+tuple(Ray(r) for r in source._segments(tree['children'][1]))
    overlay = proposed.rays+inner+tuple(Ray(r) for r in source._segments(tree))
    near = chart((right, proposed, center))
    whole = chart((left, right, proposed, center))
    focus = whole.frame[3]
    if focus.interior != proposed.frame or near.frame[2].interior != focus.interior:
        raise ValueError('detached focus')
    carried = tuple((t+focus.turn-proposed.frame[-1].turn) % 1 for t in axes)
    siblings = tuple(lift(x) for x in history)
    surround = center.rays+tuple(_satellite(center, x) for x in (whole, source.SPACE, *siblings))
    fields = (field(axes, inner), field(axes, overlay), field(axes, near.rays),
              field(axes, whole.rays), field(carried, surround))
    return reduce(and_, (f.mask for f in fields)), fields


@dataclass(frozen=True)
class Result:
    status: str
    output: tuple | None
    state: tuple
    fields: tuple
    unresolved: tuple


def infer(state, present):
    """Refuse an unresolved admitted branch; never silently delete its lanes."""
    query, memory = grid.separate(grid.centered(echo._ordered(present), state))
    episodes = tuple(echo._ordered(s.interior) for s in memory)
    choices, fields, failures = set(), [], []
    for episode in episodes:
        if len(episode) != 2 or not all(p.interior for p in episode):
            raise ValueError('expected retained transitions')
        a, b = (p.interior for p in episode)
        for branch in echo._branch(a, b, query):
            if branch.reason not in ('embedded', 'closed'):
                continue
            try:
                mask, observed = trace(a, b, query, branch.proposal, episodes)
            except UndefinedPhase as exc:
                failures.append(exc)
                continue
            fields.append(observed)
            if mask:
                choices.add(branch.proposal)
    if failures:
        return Result('unresolved', None, state, tuple(fields), tuple(failures))
    if len(choices) != 1:
        return Result('ambiguous' if choices else 'absent', None, state, tuple(fields), ())
    output = next(iter(choices))
    episode = grid.sequence((echo._ordered(present), output))
    updated = grid.star((*(s.interior for s in state), episode))
    return Result('closed', output, updated, tuple(fields), ())

"""ZFAE candidate. One exact displacement through nested UCNS charts.

Usage: event = infer(retain((a, b)), c) with intact ordered gonols.
The input and optional result are frames. No text or answer bank enters here.
"""
# === MODULE_BUILD ===
# id: zfae_echo
# module_kind: inference
# public_surface: retain, infer, Event
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: zfae_joint_echo
#   given: retained transitions and a new ordered frame
#   then: propagate the same directed displacement through local and transported joints or abstain
# id: zfae_feedback
#   given: simultaneous surviving proposals
#   then: retain every occurrence and feed back only a unique complete result
# === END CONTRACTS ===
from dataclasses import dataclass
from fractions import Fraction

from english_gonol import joint_inference
from ucns import normal_grid as grid
from ucns.attention import compare, measure
from ucns.inter_scale import placements, transport


@dataclass(frozen=True)
class Branch:
    proposal: tuple | None
    reason: str
    # A motion records the nested path, turn, transported offsets and heading.
    # An embedding records its bounding radii. Full operands stay in field.
    joints: tuple
    # One bit per candidate spoke in each UCHC view. No cross-ray votes.
    masks: tuple = ()

    def mask(self, mode='cold'):
        return self.masks[joint_inference.MODES.index(mode)] if self.masks else 0



@dataclass(frozen=True)
class Event:
    field: tuple
    branches: tuple[Branch, ...]
    output: tuple | None
    state: tuple
    status: str


def retain(*transitions):
    """Each ordered pair is one satellite, even at exact coincidence."""
    return grid.star(grid.sequence((a, b)) for a, b in transitions)


class _Open(Exception):
    """A valid geometric question outside the domain of this partial law."""


def _ordered(frame):
    if grid.read(frame)[0] != 'sequence':
        raise ValueError('expected an ordered frame')

    def order(seq):
        return tuple(s._replace(interior=order(s.interior)) if s.interior else s
                     for s in sorted(seq, key=lambda s: s.radius))
    return order(frame)


def _offset(lower, upper):
    # This planar part alone reduces to joint minus exit. The independent
    # inter-scale constraint carries the same ray through the entire field.
    landing = transport(lower, upper)
    parent = upper.comparison.branches[1]
    return (landing.carried.turn - parent[-1].turn) % 1


def _solve(legs, motion, exit_turn, path, trace):
    """One simultaneous constraint at every address. Descend with the
    just-inferred local turn, never a decoded or independently chosen child.
    """
    charts = tuple(leg.comparison.branches[0] for leg in legs)
    size = len(charts[0])
    if any(len(x) != size for x in charts) or motion.arities != (size, size):
        raise _Open('arity')
    prior = Fraction()
    parts = []
    for joint, *points in zip(motion.joints, *map(placements, charts), strict=True):
        radius, turn, _, _, child_motion = joint
        here = path + (radius,)
        a, b, c = (_offset(p, u) for p, u in zip(points, legs, strict=True))
        heading = (exit_turn + c + b - a) % 1
        trace.append((here, turn, (a, b, c), heading))
        local = (heading - prior) % 1
        prior = heading
        nested = tuple(bool(frame[p.index].interior)
                       for frame, p in zip(charts, points, strict=True))
        if any(nested) != all(nested):
            raise _Open('nesting')
        parts.append(_solve(points, child_motion, local, here, trace) if all(nested) else local)
    return grid.sequence(parts)


def _rays(upper):
    """Recover increments by successive carried rays, retaining whole children."""
    frame = upper.comparison.branches[0]
    prior = -frame[-1].turn
    parts = []
    for p in placements(frame):
        current = _offset(p, upper)
        turn = (current - prior) % 1
        child = frame[p.index].interior
        if child and _ordered(child)[-1].turn != turn:
            raise _Open('placement')
        parts.append(child or turn)
        prior = current
    return tuple(parts)


def _coincides(a, window):
    # Equal width. Contact on every top-level radius also requires equality
    # of each complete interior, including nested supports and multiplicity.
    shape = measure(compare(a, window))
    return all((s.radius,) in shape.contact for s in a)


def _expand(legs):
    """Every radial embedding survives independently. No preferred seam."""
    a, b, c = (leg.comparison.branches[0] for leg in legs)
    moved = _rays(legs[1])
    replacement = _rays(legs[2])
    if grid.sequence(moved) != b or grid.sequence(replacement) != c:
        raise _Open('placement')
    outcomes = []
    for start in range(len(b) - len(a) + 1):
        end = start + len(a)
        window = grid.sequence(moved[start:end])
        if _coincides(a, window):
            result = grid.sequence((*moved[:start], *replacement, *moved[end:]))
            bounds = (b[start].radius, b[end-1].radius)
            outcomes.append(Branch(result, 'embedded', (bounds,)))
    return outcomes or [Branch(None, 'no embedding', ())]


def _branch(a, b, c):
    # Retain all three occurrences, including identical operands. The ordered
    # chart gives each a real parent placement for the first transport.
    triple = grid.sequence((a, b, c))
    legs = tuple(placements(triple))
    trace = []
    try:
        if len(b) > len(a):
            return _expand(legs)
        if len(a) != len(b) or len(a) != len(c):
            raise _Open('arity')
        reference = compare(b, a)
        motion = measure(reference)
        exit_turn = (c[-1].turn + motion.joints[-1][1]) % 1
        d = _solve(legs, motion, exit_turn, (), trace)
        # Native comparison of comparisons intersects *full* signed
        # displacements (radius path, turn, axis support and normal values).
        # A wrapped planar coincidence can fail here. Require every joint.
        overlay = measure(compare(reference, compare(d, c)))
        if len(overlay.differences) != len(trace):
            return [Branch(d, 'displacement', tuple(trace))]
        return [Branch(d, 'closed', tuple(trace))]
    except _Open as miss:
        return [Branch(None, str(miss), tuple(trace))]


class _Cold:
    """No external corpus. Each actual occurrence remains in the UCNS field."""
    @staticmethod
    def unit(_):
        return (0,) * 6

    center = glyph = unit


def _joint(a, b, c, history, branches):
    # Orient the question around A -> B -> D -> C. Keep D open until each
    # proposal is embedded at the same focus in B,D,C and A,B,D,C. The
    # complete previous state surrounds the present, including repeated pairs.
    pool = tuple(p.proposal for p in branches if p.proposal is not None)
    if not pool:
        yield from branches
        return
    job = (c, history, pool, (a, b), (c,), (b,), (c,),
           ((0,) * 6,) * len(history), (((0, 0), (0, 0)),) * len(pool))
    rows = iter(joint_inference.evaluate(job, _Cold()))
    for p in branches:
        masks = next(rows) if p.proposal is not None else ()
        yield Branch(p.proposal, p.reason, p.joints, masks)


def infer(state, present):
    """The present centers the memory star. No branch can see another's
    proposed update. Multiple distinct closures never vote one another down.
    """
    c = _ordered(present)
    field = grid.centered(c, state)
    query, history = grid.separate(field)
    episodes = tuple(_ordered(s.interior) for s in history)
    branches = []
    for episode in episodes:
        if len(episode) != 2 or not all(s.interior for s in episode):
            raise ValueError('expected a transition between two frames')
        a, b = (_ordered(s.interior) for s in episode)
        branches.extend(_joint(a, b, query, episodes, _branch(a, b, query)))
    proposals = [p.proposal for p in branches if p.reason in ('closed', 'embedded') and p.mask()]
    if not proposals or any(p != proposals[0] for p in proposals):
        return Event(field, tuple(branches), None, state,
                     'ambiguous' if proposals else 'absent')
    result = proposals[0]
    episode = grid.sequence((query, result))
    updated = grid.star((*episodes, episode))
    return Event(field, tuple(branches), result, updated, 'closed')

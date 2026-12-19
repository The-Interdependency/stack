"""Experimental coherent readout of retained full-coordinate native packets.

All candidate construction remains in echo and all attachment geometry in
UCNS. This module declares the Stack readout in PACKET_PHASE.md.
"""
# === MODULE_BUILD ===
# id: zfae_native_packet_phase
#   module_name: packet_phase
#   module_kind: inference
#   summary: Carry retained recursive native directional fields before coherent support
#   owner: Stack research/zfae
#   public_surface: Cloud, Chart, Field, trace, infer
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
# id: native_packet_transformation
#   given: closed native proposal and retained history
#   then: retain full packet origins tips signed lane weights and child attachments; sum amplitudes before native support; preserve occurrence multiplicity
# === END CONTRACTS ===
from dataclasses import dataclass
from fractions import Fraction as F
from functools import lru_cache, reduce
from operator import and_
import math
import numpy as np

from ucns import normal_grid as grid, native_observables as native, native_sweep
from ucns.attention import compare
import origin_echo as source
import echo

LANES = source.LANES
TOLERANCE = 1e-12


def _readonly(a):
    a.setflags(write=False)
    return a


@dataclass(frozen=True, eq=False)
class Cloud:
    axes: tuple
    tips: np.ndarray
    origins: np.ndarray
    weights: np.ndarray
    addresses: tuple


@dataclass(frozen=True, eq=False)
class Chart:
    native: object
    children: tuple
    cloud: Cloud

    @property
    def frame(self):
        return self.native.frame


def _rebase(values, old_axes, new_axes):
    out = np.zeros((len(values), 2+len(new_axes)))
    out[:, :2] = values[:, :2]
    locations = {k:i+2 for i,k in enumerate(new_axes)}
    for j,key in enumerate(old_axes, 2):
        out[:, locations[key]] = values[:, j]
    return out


def _join(clouds):
    clouds = tuple(clouds)
    axes = tuple(sorted({k for c in clouds for k in c.axes}))
    return Cloud(axes,
        _readonly(np.vstack([_rebase(c.tips,c.axes,axes) for c in clouds])),
        _readonly(np.vstack([_rebase(c.origins,c.axes,axes) for c in clouds])),
        _readonly(np.vstack([c.weights for c in clouds])),
        tuple((i,*a) for i,c in enumerate(clouds) for a in c.addresses))


def _carry(cloud, placement):
    if cloud.axes != placement.source_axes:
        raise ValueError('packet field and native placement use different bases')
    return Cloud(placement.target_axes,
        _readonly(placement.apply(cloud.tips)),
        _readonly(placement.apply(cloud.origins)), cloud.weights, cloud.addresses)


def _signed_own(c):
    values = list(c.own)
    coordinates = native.chart_points(c.frame)
    node = source.shape._leaf(c.frame)
    walk = source.shape._walk(np.vstack((coordinates.origin, coordinates.points)))
    values[2] = F(float(walk['signed_projected_area']))
    values[5] = F(node['walk']['closed_winding'] or 0)
    values[11] = (F(sum(node['handedness']),len(node['sectors']))
                  if node['sectors'] else F())
    return tuple(values)


def _cloud(frame, children, own=None):
    coordinates = native.chart_points(frame)
    ordered = tuple(sorted(frame,key=lambda s:(s.radius,s)))
    tips = coordinates.points
    # One geometry packet for each positive-radius occurrence at this scale.
    active = [i for i,p in enumerate(ordered) if p.radius]
    weights = np.zeros((len(active),len(LANES)))
    weights[:,0] = 1
    base = Cloud(coordinates.axes, tips[active],
        np.repeat(coordinates.origin[None,:],len(active),axis=0),weights,
        tuple(('geometry',i) for i in active))
    clouds = [base]
    if own is not None:
        weights = np.array([[0.,*map(float,own)]])
        clouds.append(Cloud(coordinates.axes,tips[-1:],coordinates.origin[None,:],
                            weights,(('own',len(ordered)-1),)))
    for i,p in enumerate(ordered):
        if p.interior:
            child = children[p.interior]
            carried = _carry(child.cloud,native.child_placement(frame,i))
            clouds.append(Cloud(carried.axes,carried.tips,carried.origins,carried.weights,
                                tuple(('child',i,*a) for a in carried.addresses)))
    result = _join(clouds)
    if result.axes != coordinates.axes:
        raise ValueError('child attachment introduced an undeclared normal axis')
    return result


def chart(parts):
    parts = tuple(parts)
    n = source._chart(tuple(p.native if isinstance(p,Chart) else p for p in parts),True,True)
    children = tuple(p for p in parts if isinstance(p,Chart))
    return Chart(n,children,_cloud(n.frame,{p.frame:p for p in children},_signed_own(n)))


@lru_cache(maxsize=512)
def lift(frame):
    frame = echo._ordered(frame)
    parts,previous = [],F()
    for p in frame:
        parts.append(lift(p.interior) if p.interior else (p.turn-previous)%1)
        previous = p.turn
    return chart(parts)


def _boundaries(left,right):
    # UCNS owns full-ray coincidence. Keep its complete shared normal vectors.
    rows = native_sweep._layers(compare(left.frame,right.frame),
                               iter(((0,)*len(left.frame),(0,)*len(right.frame))))
    shared = rows[len(left.frame)+len(right.frame):]
    if not shared:
        return ()
    points,_,_,_,_ = native_sweep._profile(shared,F())
    keys = tuple(sorted({key for _,_,v,_,_ in shared for key,_ in v}))
    weights = np.zeros((len(points),len(LANES)));weights[:,0]=1
    return (Cloud(keys,points,np.zeros_like(points),weights,
                  tuple(('boundary',i) for i in range(len(points)))),)


@dataclass(frozen=True, eq=False)
class Field:
    cloud: Cloud
    basis: tuple
    observer_axes: np.ndarray
    observer_origin: np.ndarray
    lane_front: tuple
    lane_back: tuple
    margins: tuple
    mask: int


def field(cloud,axes,axis_keys,origin):
    keys = tuple(sorted(set(cloud.axes)|set(axis_keys)))
    tips = _rebase(cloud.tips,cloud.axes,keys)
    origins = _rebase(cloud.origins,cloud.axes,keys)
    axes = _rebase(axes,axis_keys,keys)
    origin = _rebase(origin[None,:],axis_keys,keys)[0]
    vectors = tips-origins
    w = cloud.weights
    mass = float((np.abs(w)*(vectors*vectors).sum(1)[:,None]).sum())
    if not math.isfinite(mass) or mass<=0:
        raise ArithmeticError('native packet mass must be finite and positive')
    # Real native coordinates are a complex vector with one x+iy plane and
    # separate real normal coordinates. No directional component is discarded.
    amplitudes = np.sign(w)*np.sqrt(np.abs(w)/mass)
    complex_vectors = np.column_stack((vectors[:,0]+1j*vectors[:,1],vectors[:,2:]))
    fronts,backs,margins,mask = [],[],[],0
    for i,axis in enumerate(axes):
        position = tips-origin
        dots = position@axis
        bound = TOLERANCE*np.linalg.norm(position,axis=1)*np.linalg.norm(axis)
        front = amplitudes[dots>bound].T@complex_vectors[dots>bound]
        back = amplitudes[dots < -bound].T@complex_vectors[dots < -bound]
        margin = float(np.vdot(front.sum(0),front.sum(0)).real-
                       np.vdot(back.sum(0),back.sum(0)).real)
        fronts.append(_readonly(front));backs.append(_readonly(back));margins.append(margin)
        if margin>TOLERANCE:mask|=1<<i
    return Field(cloud,keys,_readonly(axes),_readonly(origin),tuple(fronts),tuple(backs),tuple(margins),mask)


def trace(a,b,c,d,history):
    left,right,center,proposed = (lift(x) for x in (a,b,c,d))
    local = native.chart_points(proposed.frame)
    axes = local.points[1:]-local.origin
    inner = _join((right.cloud,center.cloud,*_boundaries(right,center)))
    # The outer comparison compares D with the complete B/C overlay. UCNS
    # supplies each pair's shared radial segment once at this comparison node.
    overlay = _join((proposed.cloud,inner,*_boundaries(proposed,right),
                     *_boundaries(proposed,center)))
    near = chart((right,proposed,center))
    whole = chart((left,right,proposed,center))
    near_map = native.child_placement(near.frame,2)
    whole_map = native.child_placement(whole.frame,3)
    siblings = tuple(lift(x) for x in history)
    satellite_parts = (whole.frame,source.SPACE,*(s.frame for s in siblings))
    star = grid.star(satellite_parts)
    surround = grid.centered(center.frame,star)
    children = {p.frame:p for p in (center,whole,*siblings)}
    outer = _cloud(surround,children)
    # Carry the supplied occurrence through the star's stable native sorting.
    # Equality of interiors does not identify an occurrence among duplicates.
    placed = tuple(grid.centered(center.frame,grid.star((part,)))[1]
                   for part in satellite_parts)
    placement_order = sorted(range(len(placed)),key=lambda i:placed[i])
    index = 1+placement_order.index(0)
    outer_map = native.child_placement(surround,index).compose(whole_map)
    fields = [field(inner,axes,local.axes,local.origin),
              field(overlay,axes,local.axes,local.origin)]
    for cloud,placement in ((near.cloud,near_map),(whole.cloud,whole_map),(outer,outer_map)):
        fields.append(field(cloud,placement.directions(axes),placement.target_axes,
                            placement.apply(local.origin)))
    return reduce(and_,(f.mask for f in fields)),tuple(fields),(left,right,center,proposed,near,whole,siblings)


@dataclass(frozen=True,eq=False)
class Result:
    status: str
    output: tuple | None
    state: tuple
    branches: tuple


def infer(state,present):
    query,memory = grid.separate(grid.centered(echo._ordered(present),state))
    episodes = tuple(echo._ordered(s.interior) for s in memory)
    choices,details = set(),[]
    for episode in episodes:
        if len(episode)!=2 or not all(p.interior for p in episode):
            raise ValueError('expected retained transitions')
        a,b=(p.interior for p in episode)
        for branch in echo._branch(a,b,query):
            if branch.reason not in ('embedded','closed'):continue
            mask,fields,charts = trace(a,b,query,branch.proposal,episodes)
            details.append((mask,fields,charts))
            if mask:choices.add(branch.proposal)
    if len(choices)!=1:
        return Result('ambiguous' if choices else 'absent',None,state,tuple(details))
    output=next(iter(choices))
    updated=grid.star((*(s.interior for s in memory),grid.sequence((echo._ordered(present),output))))
    return Result('closed',output,updated,tuple(details))

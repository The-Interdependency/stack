"""Pinned native source/reduction lane, independent of historical source replay."""
# === MODULE_BUILD ===
# id: native_execution_substrate
# module_name: python_contracts.native_geometry.substrate
# module_kind: engine
# summary: exact producer binding and native execution receipt
# owner: Stack EDCM native source-execution research
# public_surface: NativeSubstrate, PROFILE, PINS, geometry_digest
# internal_surface: implementation helpers
# tests: native_geometry.qualify
# rollout: explicit native-geometry selector; legacy API remains available
# rollback: select historical interpreted lane
# auth_boundary: UCNS owns geometry; UCHC verifies producer; Stack owns scoped reduction
# storage_boundary: caller-owned qualification receipt only
# network_boundary: none
# user_data_boundary: explicit source and virtual process inputs
# admin_only: false
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: native_execution_substrate_construction
# given: clean exact producer checkouts and supplied UTF-8 source
# then: native source grammar and state digest bind execution without a legacy interpreter fallback
# === END CONTRACTS ===

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from types import ModuleType

from ..substrate import Substrate, verify_checkout, _load_module
from .native_frames import NativeFrames
from .native_source import construct_program, SourceError
from .native_program import Machine, NativeProgramRefusal
from .native_values import NativeValueError


EXECUTION = 'native-geometry-source-v5'
MAX_SOURCE_SCALARS = 65536
MAX_REDUCTION_STEPS = 200000
MAX_CALL_DEPTH = 64
MAX_ACTIVE_REDUCTIONS = 64
PINS = {
    'uchc': 'fbeefb61b353d6d314e4084fe976862880e16b1a',
    'ucns': 'f0d9dd4e111b6e15943e65019d084a353bbb8711',
    'edcm': '39a8bbe49560291c516dc79ae84984eb80b029c6',
}
PROFILE = {
    'source': 'stack.native-python-source/3',
    'values': 'stack.native-python-values/4',
    'reducer': 'stack.native-python-reduction/5',
    'geometry': 'uchc.ordinal-halving/1',
    'adapters': 'edcm.program-adapters/1',
    'source_encoding': 'utf-8-sig',
    'limits': {'source_scalars': MAX_SOURCE_SCALARS, 'reduction_steps': MAX_REDUCTION_STEPS,
               'call_depth': MAX_CALL_DEPTH, 'active_reduction_depth': MAX_ACTIVE_REDUCTIONS,
               'value_observation_depth': 256,
               'collection_items': 4096, 'scalar_items': 16384, 'heap_objects': 4096,
               'heap_slots': 32768, 'constructed_ray_units': 134217728},
    'producer_commits': PINS,
    'delegated_operations': ['argparse', 'json.loads', 'json.dumps', 'str.encode', 'bytes.decode'],
}


@dataclass(frozen=True)
class NativeReplay:
    source: object
    raw: bytes
    receipt: str
    program: object


def geometry_digest(scorer, root):
    """Observation only: commit all exact local rays and retained interiors.

    Labels, source strings, cached resultants and object addresses are not part
    of this projection. Repeated occurrences are retained in the parent order;
    object-address memoization only avoids rehashing the same immutable child.
    """
    memo, pending = {}, [(root, False)]
    def integer(h, value):
        raw = abs(value).to_bytes(max(1, (abs(value).bit_length()+7)//8), 'big')
        h.update(b'-' if value < 0 else b'+')
        h.update(len(raw).to_bytes(8, 'big')); h.update(raw)
    def fraction(h, value):
        integer(h, value.numerator); integer(h, value.denominator)
    while pending:
        frame, ready = pending.pop()
        if id(frame) in memo:
            continue
        if not ready:
            pending.append((frame, True))
            pending.extend((p.interior, False) for p in frame.participants if isinstance(p, scorer.native.Closed))
            continue
        h = sha256(b'stack-native-frame-rays/1\0')
        fraction(h, frame.radius); integer(h, len(frame.rays))
        for ray, participant in zip(frame.rays, frame.participants, strict=True):
            fraction(h, ray.radius)
            if ray.heading.endpoints:
                raise NativeProgramRefusal('endpoint factors outside native execution carrier')
            fraction(h, ray.heading.turn)
            if isinstance(participant, scorer.native.Closed):
                h.update(b'C'+participant.bearing.encode('ascii')+b'\0')
                h.update(memo[id(participant.interior)])
            else:
                h.update(b'S')
        memo[id(frame)] = h.digest()
    return memo[id(root)].hex()


class NativeSubstrate(Substrate):
    """Use native source grammar and state; EDCM compares observation only."""
    execution = EXECUTION

    def __init__(self, uchc, ucns, edcm, *, native_limits=None):
        limits = dict(PROFILE['limits'])
        for key, value in ({} if native_limits is None else native_limits).items():
            if key not in limits or type(value) is not int or value <= 0:
                raise ValueError('native limits require declared positive integer capacities')
            if key == 'source_scalars' and value > MAX_SOURCE_SCALARS:
                raise ValueError('native source scalar grammar limit cannot be enlarged')
            limits[key] = value
        self.profile = {**PROFILE, 'limits': limits}
        self.value_limits = {'max_collection_items': limits['collection_items'],
                             'max_scalar_items': limits['scalar_items'],
                             'max_constructed_ray_units': limits['constructed_ray_units']}

        uchc, self.ucns, edcm = (Path(p).resolve() for p in (uchc, ucns, edcm))
        for name, path in (('uchc', uchc), ('ucns', self.ucns), ('edcm', edcm)):
            verify_checkout(name, path, revision=PINS[name])
        filename = uchc / 'shared/uchc_halving/__init__.py'
        raw = subprocess.check_output(['git', '-C', str(uchc), 'cat-file', 'blob',
                                       PINS['uchc']+':shared/uchc_halving/__init__.py'])
        if raw != filename.read_bytes():
            raise ValueError('native UCHC producer bytes differ from pinned source')
        name = '_stack_native_uchc_'+PINS['uchc']
        producer = ModuleType(name)
        producer.__file__ = str(filename)
        sys.modules[name] = producer
        exec(compile(raw, str(filename), 'exec'), producer.__dict__)
        self.scorer = NativeFrames(self.ucns, producer)
        self._metric = _load_module('edcm', edcm, 'edcm/measurement/metrics/stats.py').jaccard

    def replay(self, raw, source_id, destination):
        try:
            return self._replay(raw, source_id, destination)
        except MemoryError as error:
            raise SourceError('native source exceeds host memory availability') from error

    def _replay(self, raw, source_id, destination):
        # This UTF-8 transport boundary does not classify source tokens.
        text = raw.decode('utf-8-sig')
        if not text or len(text) > self.profile['limits']['source_scalars']:
            raise SourceError('native source scalar count outside declared profile')
        source = self.scorer.text(text)
        program = construct_program(self.scorer, source, value_limits=self.value_limits)
        return NativeReplay(source, raw, geometry_digest(self.scorer, program), program)

    def execute(self, replay, environment):
        try:
            return self._execute(replay, environment)
        except NativeValueError as error:
            raise NativeProgramRefusal(str(error)) from error
        except MemoryError as error:
            raise NativeProgramRefusal('native execution exceeds host memory availability') from error

    def _execute(self, replay, environment):
        limits = self.profile['limits']
        machine = Machine(self.scorer, environment, max_steps=limits['reduction_steps'],
                          max_call_depth=limits['call_depth'], max_active_reductions=limits['active_reduction_depth'],
                          max_value_observation_depth=limits['value_observation_depth'],
                          max_heap_objects=limits['heap_objects'], max_heap_slots=limits['heap_slots'],
                          **self.value_limits)
        result = machine.run(replay.program)
        _, _, attachments = self.scorer.children(replay.program)
        construction = {
            'source_occurrences': len(replay.source.participants),
            'source_attachments': len(self.scorer.children(attachments)),
            'reduction_steps': machine.steps,
            'heap_objects': len(self.scorer.children(machine.heap)),
            'heap_slots': machine.heap_slots,
            'constructed_ray_units': machine.v.constructed_ray_units,
            'native_state_sha256': geometry_digest(self.scorer, result.state),
        }
        return result.observation, construction

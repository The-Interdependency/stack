"""Qualify the native candidate against fixed process obligations and CPython.

CPython runs only the independently registered scorer and its fixed mutations,
in disposable fixture state. It is an observation oracle, never a fallback for
the native lane. Each native execution starts from the complete supplied source.
"""
# === MODULE_BUILD ===
# id: native_source_qualification
# module_name: python_contracts.native_geometry.qualify
# module_kind: checker
# summary: exact-source process obligations and fixed source-mutation qualification
# owner: Stack EDCM native source-execution research
# public_surface: main
# internal_surface: qualify
# tests: self-checking fixed qualification matrix
# rollout: additive source-qualified geometric lane
# rollback: retain prior receipts and historical interpreter
# auth_boundary: fixed independent obligations and trusted CPython observation only
# storage_boundary: explicit new receipt file; disposable oracle fixture state
# network_boundary: none
# user_data_boundary: hash-verified fixed scorer source and example only
# admin_only: false
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: native_source_mutation_obligations
# given: exact fixed scorer source, equivalent rewrite and six planted defects
# then: native source execution matches CPython observations, the original and equivalent satisfy fixed obligations, and each defect fails its decisive obligation
# === END CONTRACTS ===
import argparse
import hashlib
import json
from pathlib import Path
import platform

from .substrate import NativeSubstrate, PROFILE
from ..program_runtime import ProcessEnvironment
from ..program_cases import cases, check_case, effect_signatures
from ..program_runner import _variants, _native, DECISIVE, wire
from ..rule_scorer import HASHES, SCRIPT, EXAMPLE


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def qualify(engine, checkout):
    if platform.python_implementation() != 'CPython' or platform.python_version() != '3.12.16':
        raise ValueError('qualification oracle requires CPython 3.12.16')
    files = {name: (checkout/name).read_bytes() for name in (SCRIPT, EXAMPLE)}
    if any(digest(raw) != HASHES[name] for name, raw in files.items()):
        raise ValueError('qualification requires unchanged hash-registered scorer and example')
    variants = _variants(files[SCRIPT].decode('utf-8'))
    permitted = {digest(text.encode('utf-8')) for text in variants.values()}
    probes = list(cases(json.loads(files[EXAMPLE])))
    here = Path(__file__).parent
    report = {
        'schema': 'the-interdependency.native-source-qualification', 'version': '1.0.0',
        'native_profile': engine.profile, 'source_sha256': {name: HASHES[name] for name in files},
        'instrument_sha256': {p.name: digest(p.read_bytes()) for p in sorted(here.glob('*.py'))},
        'checker': 'fixed independent process obligations plus isolated fixed-source CPython 3.12.16 oracle',
        'variants': {},
    }
    for name, text in variants.items():
        raw = text.encode('utf-8')
        target = engine.replay(raw, SCRIPT, None)
        rows = []
        for case in probes:
            observed, construction = engine.execute(target, ProcessEnvironment(
                argv=case.argv, stdin=case.stdin, files=case.files))
            oracle = _native(raw, case, permitted)
            mismatch = [field for field in ('stdout', 'stderr', 'exit_code') if observed[field] != oracle[field]]
            failures = check_case(case, observed)
            if mismatch:
                raise AssertionError((name, case.name, 'CPython observation', mismatch))
            if name in ('original', 'equivalent') and failures:
                raise AssertionError((name, case.name, 'independent obligation', failures))
            if DECISIVE.get(name) == case.name and not failures:
                raise AssertionError((name, 'planted defect escaped decisive obligation'))
            rows.append({'id': case.name, 'cpython_match': True, 'obligation_failures': failures,
                         'native_construction': construction, 'observed': wire(observed),
                         'effect_addresses': effect_signatures(observed)})
        report['variants'][name] = {'source_sha256': digest(raw), 'native_program_sha256': target.receipt,
                                    'cases': rows}
        print(name, len(rows), 'exact matches', flush=True)
    report['standing'] = 'SURVIVED_SCOPED_NATIVE_SOURCE_QUALIFICATION'
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('uchc', 'ucns', 'edcm', 'rule-scorer', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('output already exists')
    report = qualify(NativeSubstrate(args.uchc,args.ucns,args.edcm),args.rule_scorer)
    with args.output.open('x',encoding='utf-8') as stream:
        json.dump(report,stream,ensure_ascii=True,sort_keys=True,indent=2,allow_nan=False)
        stream.write('\n')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

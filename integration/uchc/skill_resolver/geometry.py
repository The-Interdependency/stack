# ratios: loc_comments=32:4 imports_exports=2:2 calls_definitions=16:2
# SPDX-License-Identifier: MPL-2.0
"""Compose a skill selection and resolution from UCHC object records."""
import uchc_halving as halving
from uchc_construction.records import (
    BEARING, PROFILE, close_record, decode_record, encode_record,
    recover_record, replay_packet, tagged_parts,
)


def compose_bundle(packets: list[dict], resolution: dict, *, ucns_source_root=None) -> dict:
    """Place exact closed skill interiors and an independently closed decision in one bundle."""
    options = {"ucns_source_root": ucns_source_root}
    records = []
    for packet in packets:
        root = replay_packet(packet, **options)
        recover_record(root)
        records.append(root)
    order = halving.construct_sequence(
        (halving.construct_glyph("l", **options), *records),
        source=PROFILE, bearing=BEARING, **options,
    )
    decision = close_record(resolution, **options)
    bundle = halving.construct_sequence(
        (halving.construct_glyph("b", **options), order, decision),
        source=PROFILE, bearing=BEARING, **options,
    )
    return halving.closed_record(bundle, **options)


def replay_bundle(packet, *, ucns_source_root=None) -> tuple[list[dict], dict]:
    """Recover the ordered skill sequence and the resolution from one verified native graph."""
    root = replay_packet(packet, ucns_source_root=ucns_source_root)
    tag, children = tagged_parts(root)
    if tag != "b" or len(children) != 2:
        raise ValueError("expected a skill activation bundle")
    group, decision = children
    tag, records = tagged_parts(group)
    if tag != "l":
        raise ValueError("expected an ordered group of skills")
    return [recover_record(skill) for skill in records], recover_record(decision)
# ratios: loc_comments=32:4 imports_exports=2:2 calls_definitions=16:2

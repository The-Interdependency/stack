# ratios: loc_comments=79:40 imports_exports=5:10 calls_definitions=45:11
"""Source-native eligibility, fold-through speaker components and unchanged score use.

Run from Stack: python -m pytest -q research/edcm/tests/test_stac_correction.py
"""
# === CHECKS ===
# id: stac_native_archive_identity
#   proves: stac_native_archive
#   call: self::test_archive_hash_rejection
#   mutates: tmpdir only
#   cleanup: pytest tmpdir
# id: stac_layer_span_identity
#   proves: stac_native_archive
#   call: self::test_gold_layer_mismatch
#   mutates: none
#   cleanup: none
# id: stac_edge_eligibility
#   proves: stac_direct_relations
#   call: self::test_native_relation_eligibility
#   mutates: none
#   cleanup: none
# id: stac_cluster_bridge
#   proves: stac_cluster_scope
#   call: self::test_component_bridge
#   mutates: none
#   cleanup: none
# id: stac_score_scope
#   proves: stac_external_readout
#   call: self::test_unchanged_score_scope
#   mutates: monkeypatch native endpoint during isolated test
#   cleanup: pytest monkeypatch teardown
# id: stac_receipt_source_identity
#   proves: stac_external_readout
#   call: self::test_published_receipt_identity
#   mutates: none
#   cleanup: none
# id: stac_output_exclusive
#   proves: stac_frozen_output
#   call: self::test_exclusive_output
#   mutates: tmpdir only
#   cleanup: pytest tmpdir
# === END CHECKS ===
from hashlib import sha256
import json
from pathlib import Path

import pytest

from research.edcm import stac_correction as s


def unit(uid, kind, a, b, speaker=None):
    feat = "" if speaker is None else f'<feature name="Emitter">{speaker}</feature>'
    return f'<unit id="{uid}"><characterisation><type>{kind}</type><featureSet>{feat}</featureSet></characterisation><positioning><start><singlePosition index="{a}"/></start><end><singlePosition index="{b}"/></end></positioning></unit>'


def relation(uid, x, y, label):
    return f'<relation id="{uid}"><characterisation><type>{label}</type></characterisation><positioning><term id="{x}"/><term id="{y}"/></positioning></relation>'


def fixture():
    units = [
        unit("x", "Segment", 0, 1),
        unit("y", "Segment", 2, 3),
        unit("z", "Segment", 4, 5),
        unit("u", "Turn", 0, 1, "A"),
        unit("v", "Turn", 2, 3, "B"),
        unit("w", "Turn", 4, 5, "B"),
        unit("d", "Dialogue", 0, 5),
    ]
    links = [
        relation("r1", "x", "y", "Correction"),
        relation("r2", "y", "z", "Comment"),
        relation("r3", "z", "x", "Comment"),
        relation("r4", "x", "z", "Comment"),
        relation("r5", "x", "z", "Contrast"),
        relation("r6", "d", "y", "Comment"),
    ]
    common = "<annotations>" + "".join(units)
    return b"a b c", (common + "".join(links) + "</annotations>").encode(), (common + "</annotations>").encode()


def test_native_relation_eligibility():
    raw, discourse, units = fixture()
    doc = s.parse_document(raw, discourse, units, units)
    assert doc["selected"] == [("x", "y", 1)]
    assert doc["counts"] == {"Correction": 1, "same_speaker": 1, "nonforward_or_overlap": 1, "ambiguous_pair": 1, "other_label": 1, "non_segment_endpoint": 1}
    assert doc["endpoints"] == {"x": ("a", (0, 1)), "y": ("b", (2, 3))}


def test_gold_layer_mismatch():
    raw, discourse, units = fixture()
    with pytest.raises(ValueError, match="GOLD unit layer disagreement"):
        s.parse_document(raw, discourse, units.replace(b'index="1"', b'index="2"'), units)


def test_archive_hash_rejection(tmp_path):
    p = tmp_path / "archive.zip"
    p.write_bytes(b"not source bytes")
    with pytest.raises(ValueError, match="archive identity differs"):
        s.read_source(p, {"source": {"archive_sha256": "0"*64}})


def test_component_bridge():
    got = s.game_components({"a": {"first"}, "b": {"first", "second"}, "c": {"second"}, "d": {"third"}})
    assert got["a"] == got["b"] == got["c"]
    assert got["d"] != got["a"]


def test_unchanged_score_scope(monkeypatch):
    calls = []
    def endpoint(text):
        calls.append(text)
        return float(len(text)), 0.0, len(text), "test-graph"
    monkeypatch.setattr(s.c, "native_endpoint", endpoint)
    documents = [(0, "game1", [("x", "y", 1)], {"x": ("a", (0, 1)), "y": ("bb", (2, 4))})]
    ((values, labels, games, groups), _) = s.score_documents(documents, {"game1": "group"})
    assert sorted(calls) == ["a", "bb"]
    assert values.tolist() == [[1., 2., 1., -1., 0., 2]]
    assert labels.tolist() == [1] and games.tolist() == [0] and groups.tolist() == [0]


def test_published_receipt_identity():
    report = json.loads((s.PROTOCOL_PATH.parent / "evidence/stac-gold-correction-cross-corpus-v1.json").read_bytes())
    assert report["protocol_sha256"] == sha256(s.PROTOCOL_PATH.read_bytes()).hexdigest()
    assert report["instrument_sha256"] == sha256(Path(s.__file__).read_bytes()).hexdigest()
    assert report["canon_selection"] is None
    assert report["generalized_confirmation"].startswith("BLOCKED")
    assert report["source_inventory"] == json.loads(s.PROTOCOL_PATH.read_bytes())["source"]["expected_inventory"]
    assert report.pop("receipt_sha256") == s.c.e.digest(report)
def test_exclusive_output(tmp_path):
    output = tmp_path / "aggregate.json"
    s.write_aggregate(output, b"first")
    with pytest.raises(FileExistsError):
        s.write_aggregate(output, b"second")
    assert output.read_bytes() == b"first"
    alias = tmp_path / "alias.json"
    alias.symlink_to(output)
    with pytest.raises(FileExistsError):
        s.write_aggregate(alias, b"second")
    assert output.read_bytes() == b"first"
# ratios: loc_comments=79:40 imports_exports=5:10 calls_definitions=45:11

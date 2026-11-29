# ratios: loc_comments=122:26 imports_exports=10:5 calls_definitions=52:5
"""Falsifiers for the bounded Molweni source adapter and directed C candidate.

Run: python -m pytest -q research/edcm/tests/test_molweni_correction.py
"""

# === CHECKS ===
# id: molweni_source_occurrence_accounting
#   proves: molweni_source_exact
#   call: self::test_eligible_occurrence_accounting
#   mutates: none
#   cleanup: none
# id: molweni_source_identity_rejection
#   proves: molweni_source_exact
#   call: self::test_exact_partition_bytes_and_disjoint_ids
#   mutates: filesystem
#   cleanup: tempdir_teardown
# id: molweni_direction_and_window_isolation
#   proves: molweni_role_window
#   call: self::test_native_role_cosine_and_scope
#   mutates: none
#   cleanup: none
# id: molweni_ties_and_clusters
#   proves: molweni_cluster_auc
#   call: self::test_auc_weighted_ties_and_dialogue_bootstrap
#   mutates: none
#   cleanup: none
# === END CHECKS ===
import hashlib
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pytest

from research.edcm import epicycle_projection as e
from research.edcm import molweni_correction as c
from research.edcm import multiwoz_projection as m


def dialogue(ident="sample"):
    return {
        "id": ident,
        "edus": [
            {"speaker": "one", "text": "first"},
            {"speaker": "two", "text": "second"},
            {"speaker": "two", "text": "same"},
            {"speaker": "", "text": "unknown"},
            {"speaker": "three", "text": ""},
            {"speaker": "four", "text": "unrelated"},
        ],
        "relations": [
            {"x": 0, "y": 1, "type": "Correction"},
            {"x": 0, "y": 2, "type": "Comment"},
            {"x": 1, "y": 2, "type": "Comment"},
            {"x": 0, "y": 3, "type": "Correction"},
            {"x": 0, "y": 4, "type": "Comment"},
            {"x": 1, "y": 0, "type": "Comment"},
            {"x": 0, "y": 5, "type": "Comment"},
            {"x": 0, "y": 5, "type": "QAP"},
        ],
    }


def test_eligible_occurrence_accounting():
    row = dialogue()
    selected, counts = c.eligible_edges(row)
    assert selected == [(0, 1, 1), (0, 2, 0)]
    assert counts == {
        "Correction": 1,
        "Comment": 1,
        "same_speaker": 1,
        "unknown_speaker": 1,
        "empty_text": 1,
        "nonforward": 1,
        "ambiguous_pair": 1,
        "other_label": 1,
    }
    assert sum(counts.values()) == len(row["relations"])
    row["relations"][0]["x"] = -1
    with pytest.raises(ValueError, match="invalid relation"):
        c.eligible_edges(row)


def test_exact_partition_bytes_and_disjoint_ids():
    with TemporaryDirectory() as directory:
        tmp_path = Path(directory)
        (tmp_path / "DP").mkdir()
        files, inventory = {}, {}
        for split in c.PARTITIONS:
            relative = f"DP/{split}.json"
            raw = json.dumps([dialogue(split)]).encode()
            (tmp_path / relative).write_bytes(raw)
            files[relative] = hashlib.sha256(raw).hexdigest()
            inventory[split] = [1, 6, 8]
        spec = {"files": files, "expected_inventory": inventory}
        test, actual = c.read_source(tmp_path, spec)
        assert len(test) == 1 and actual["test"]["counts"] == [1, 6, 8]
        path = tmp_path / "DP/test.json"
        duplicate = json.dumps([dialogue("train")]).encode()
        path.write_bytes(duplicate)
        with pytest.raises(ValueError, match="source identity mismatch"):
            c.read_source(tmp_path, spec)
        files["DP/test.json"] = hashlib.sha256(duplicate).hexdigest()
        with pytest.raises(ValueError, match="overlapping source dialogue"):
            c.read_source(tmp_path, spec)
        with pytest.raises(ValueError, match="duplicate object key"):
            json.loads('{"x":1,"x":2}', object_pairs_hook=c.unique_object)


def test_native_role_cosine_and_scope():
    m.initialize()
    _, _, _, _, fields = e.prepared_origins()
    a, b = "café.\n  first", "but you said leave."
    endpoints = [c.native_endpoint(text) for text in (a, b)]
    for text, observed in zip((a, b), endpoints, strict=True):
        root, _ = m.replay(m.close_round(text), text)
        public = e.validate_record(e.geometry.closed_record(root), expected_text=text)
        direct = e.compare_fields(
            e.build_views(public)["recursive"], fields["C"]["recursive"]
        )
        assert observed[0] == pytest.approx(direct["cosine"], rel=1e-12, abs=1e-12)
        assert observed[2] == len(text)
    forward = c.role_scores(*endpoints)
    reverse = c.role_scores(*endpoints[::-1])
    assert forward[0] == -reverse[0] == forward[1] - forward[2]
    assert forward[3] == reverse[0]
    left = c.score_dialogues([((a, "unused", b, "later"), [(0, 2, 1)])])
    right = c.score_dialogues([((a, "changed", b, "later modified"), [(0, 2, 0)])])
    assert np.array_equal(left[0], right[0])
    assert left[1].tolist() != right[1].tolist()
    assert left[3] == right[3] == 2
    assert left[4] != right[4]  # label identity changes the chain, never the score


def test_auc_weighted_ties_and_dialogue_bootstrap():
    labels = np.array([1, 0, 1, 0])
    scores = np.array([0.0, 0.0, 1.0, 0.5])
    weights = np.array([1, 3, 2, 0])
    oracle_numer = sum(
        weights[i]
        * weights[j]
        * (1 if scores[i] > scores[j] else 0.5 if scores[i] == scores[j] else 0)
        for i in range(4)
        for j in range(4)
        if labels[i] == 1 and labels[j] == 0
    )
    assert c.auc(scores, labels, weights) == pytest.approx(oracle_numer / 9)
    assert math.isclose(c.auc(scores, labels) + c.auc(-scores, labels), 1)
    assert c.auc(scores, labels, np.array([1, 0, 1, 0])) is None
    # Each cluster contains only one label: a whole-cluster resample can lack a class.
    matrix = np.column_stack([scores, scores, scores, -scores, scores, scores])
    clusters = np.array([0, 1, 0, 1])
    a = c.summarize(matrix, labels, clusters, repetitions=100, seed=31)
    b = c.summarize(matrix, labels, clusters, repetitions=100, seed=31)
    assert a == b
    assert a["bootstrap_defined"] + a["bootstrap_undefined"] == 100
    assert a["bootstrap_undefined"] > 0
    assert a["scores"]["role_delta"]["auc"] + a["scores"]["reversed_roles"][
        "auc"
    ] == pytest.approx(1)
# ratios: loc_comments=122:26 imports_exports=10:5 calls_definitions=52:5

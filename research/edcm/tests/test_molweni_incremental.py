# ratios: loc_comments=123:53 imports_exports=7:9 calls_definitions=66:9
"""Falsifiers for the paired comparison and byte-exact historical replay gate.

Run from Stack: python -m pytest -q research/edcm/tests/test_molweni_incremental.py
"""

# === CHECKS ===
# id: molweni_incremental_ties
#   proves: molweni_incremental_paired_auc
#   call: self::test_tie_weighting
#   mutates: none
#   cleanup: none
# id: molweni_incremental_paired_identity
#   proves: molweni_incremental_paired_auc
#   call: self::test_paired_identity_and_roles
#   mutates: none
#   cleanup: none
# id: molweni_incremental_pairwise_cluster_oracle
#   proves: molweni_incremental_paired_auc
#   call: self::test_paired_cluster_bootstrap_oracle
#   mutates: none
#   cleanup: none
# id: molweni_incremental_incomplete_bootstraps
#   proves: molweni_incremental_paired_auc
#   call: self::test_single_class_bootstraps
#   mutates: none
#   cleanup: none
# id: molweni_incremental_missing_evidence
#   proves: molweni_incremental_no_score_imputation
#   call: self::test_missing_evidence_rejection
#   mutates: none
#   cleanup: none
# id: molweni_incremental_bytes
#   proves: molweni_incremental_historical_identity
#   call: self::test_exact_replay_rejects_drift
#   mutates: none
#   cleanup: none
# id: molweni_incremental_immutable_path
#   proves: molweni_incremental_immutable_inputs
#   call: self::test_output_path_guard
#   mutates: test tempdir only
#   cleanup: pytest tempdir
# id: molweni_incremental_exclusive_write
#   proves: molweni_incremental_immutable_inputs
#   call: self::test_exclusive_aggregate_creation
#   mutates: test tempdir only
#   cleanup: pytest tempdir
# id: molweni_incremental_published_receipt_identity
#   proves: molweni_incremental_historical_identity
#   call: self::test_published_receipt_source_identity
#   mutates: none
#   cleanup: none
# === END CHECKS ===
import hashlib
import json
from pathlib import Path

import numpy as np
import pytest

from research.edcm import molweni_incremental as i
from research.edcm import molweni_correction as c


def test_tie_weighting():
    kernel = i.pairwise_kernel(np.array([0., 1.]), np.array([0., 0.5]))
    assert np.array_equal(kernel, [[0.5, 0], [1, 1]])
    assert i.weighted_auc(kernel, np.array([1, 2]), np.array([3, 0])) == pytest.approx(7.5/9)
    assert i.weighted_auc(kernel, np.array([0, 0]), np.array([3, 0])) is None


def test_paired_identity_and_roles():
    labels = np.array([1, 0, 1, 0])
    cluster = np.array([0, 0, 1, 1])
    role = np.array([3., 0., 2., 1.])
    a = i.comparison(role, role, labels, cluster, repetitions=50)
    assert a["auc_difference"] == 0 and a["interval_95"] == [0, 0]
    b = i.comparison(role, -role, labels, cluster, repetitions=50)
    assert b["auc_difference"] == 1 and b["interval_95"] == [1, 1]
    r = i.comparison(-role, role, labels, cluster, repetitions=50)
    assert r["auc_difference"] == -1 and r["interval_95"] == [-1, -1]


def test_single_class_bootstraps():
    a = i.comparison([1, 0], [0, 1], [1, 0], [0, 1], repetitions=100, seed=42)
    assert a["bootstrap_undefined"] > 0
    assert a["bootstrap_defined"] + a["bootstrap_undefined"] == 100
    assert a == i.comparison([1, 0], [0, 1], [1, 0], [0, 1], repetitions=100, seed=42)


def test_missing_evidence_rejection():
    with pytest.raises(ValueError, match="missing score"):
        i.comparison([np.nan, 0], [0, 1], [1, 0], [0, 1])
    with pytest.raises(ValueError, match="missing class"):
        i.comparison([1, 0], [0, 1], [1, 1], [0, 1])
    with pytest.raises(ValueError, match="non-contiguous clusters"):
        i.comparison([1, 0], [0, 1], [1, 0], [0, 2])


def test_exact_replay_rejects_drift():
    historical = i.ORIGINAL_REPORT_PATH.read_bytes()
    original = json.loads(historical)
    frozen = json.loads(c.PROTOCOL_PATH.read_bytes())
    replay_args = {
        "frozen": frozen,
        "inventory": original["source_inventory"],
        "identity": original["producer_identity"],
        "endpoints": original["scored_endpoint_occurrences"],
        "chain": original["edge_evidence_chain_sha256"],
        "result": original["comparison"],
    }
    i.require_exact_replay(i.reconstruct_historical(**replay_args), historical)
    with pytest.raises(ValueError, match="original report bytes differ"):
        i.require_exact_replay(historical, historical + b"\n")
    replay_args["endpoints"] += 1
    with pytest.raises(ValueError, match="independent complete report replay differs"):
        i.require_exact_replay(i.reconstruct_historical(**replay_args), historical)
def test_paired_cluster_bootstrap_oracle():
    # Unequal cluster sizes and partially distinct ranks expose accidental edge
    # resampling, unpaired resampling, and subtraction of marginal endpoints.
    labels = np.array([1, 0, 0, 1, 1, 0])
    clusters = np.array([0, 0, 0, 1, 2, 2])
    role = np.array([3., 2., 0., 1., 0., 0.])
    response = np.array([2., 0., 1., 0., 3., 2.])
    repetitions, seed = 101, 123
    rng = np.random.default_rng(seed)
    deltas = []
    undefined = 0
    for _ in range(repetitions):
        drawn = rng.integers(0, 3, size=3)
        selected = np.concatenate([np.flatnonzero(clusters == j) for j in drawn])
        positive = selected[labels[selected] == 1]
        negative = selected[labels[selected] == 0]
        if not len(positive) or not len(negative):
            undefined += 1
            continue
        ranks = []
        for score in (role, response):
            count = sum(
                1 if score[p] > score[n] else 0.5 if score[p] == score[n] else 0
                for p in positive
                for n in negative
            )
            ranks.append(count / (len(positive) * len(negative)))
        deltas.append(ranks[0] - ranks[1])
    got = i.comparison(role, response, labels, clusters, repetitions, seed)
    assert got["bootstrap_undefined"] == undefined
    assert got["interval_95"] == pytest.approx(np.quantile(deltas, [0.025, 0.975]))
def test_output_path_guard(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    original = i.ORIGINAL_REPORT_PATH
    i.validate_output_path(tmp_path / "result.json", source, original)
    with pytest.raises(ValueError, match="inside upstream corpus"):
        i.validate_output_path(source / "DP" / "train.json", source, original)
    retained = tmp_path / "retained-receipt.json"
    retained.write_bytes(b"retained")
    symlink = tmp_path / "alias.json"
    symlink.symlink_to(retained)
    dangling = tmp_path / "dangling.json"
    dangling.symlink_to(tmp_path / "absent.json")
    hardlink = tmp_path / "hardlink.json"
    hardlink.hardlink_to(retained)
    for destination in (original, i.PROTOCOL_PATH, retained, symlink, dangling, hardlink):
        with pytest.raises(ValueError, match="aggregate destination already exists"):
            i.validate_output_path(destination, source, original)
    assert retained.read_bytes() == b"retained"
    assert dangling.is_symlink() and not dangling.exists()


def test_exclusive_aggregate_creation(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    output = tmp_path / "result.json"
    original = i.ORIGINAL_REPORT_PATH
    i.validate_output_path(output, source, original)
    i.write_aggregate(output, b"first")
    assert output.read_bytes() == b"first"
    # A destination that now exists must not be replaced at write time.
    with pytest.raises(FileExistsError):
        i.write_aggregate(output, b"second")
    assert output.read_bytes() == b"first"


def test_published_receipt_source_identity():
    report_path = i.PROTOCOL_PATH.parent / "evidence" / "molweni-role-subtraction-incremental-v1.json"
    raw = report_path.read_bytes()
    report = json.loads(raw)
    assert report["standing"].startswith("RETROSPECTIVE")
    assert report["canon_selection"] is None
    assert report["protocol_sha256"] == hashlib.sha256(i.PROTOCOL_PATH.read_bytes()).hexdigest()
    assert report["instrument_sha256"] == hashlib.sha256(Path(i.__file__).read_bytes()).hexdigest()
    assert report["historical_replay"]["report_file_sha256"] == i.ORIGINAL_FILE_SHA256
    digest = report.pop("receipt_sha256")
    assert digest == c.e.digest(report)
# ratios: loc_comments=123:53 imports_exports=7:9 calls_definitions=66:9

# ratios: loc_comments=157:48 imports_exports=8:10 calls_definitions=73:10
"""Retrospective role-subtraction increment on the frozen public Molweni test.

Run from Stack with the exact released producers:
python -m research.edcm.molweni_incremental --source-root /path/Molweni --output /tmp/molweni-incremental.json
Rerun with --verify /tmp/molweni-incremental.json to verify the aggregate bytes.
The original holdout point estimates were known before this comparison was
designed. No fitting, tuning, blind-replication claim, or new canon selection.
Raw source texts and row scores remain in process only.
"""

# === MODULE_BUILD ===
# id: stack_edcm_molweni_incremental
#   module_name: molweni_incremental
#   module_kind: experiment
#   owner: The-Interdependency/stack
#   summary: independently replay the exact historical native receipt and compare fixed roles against response-only on the same test
#   public_surface: CLI aggregate report and independent verification, comparison
#   internal_surface: exact historical receipt reconstruction, paired whole-dialogue bootstrap, weighted pairwise rank witness
#   auth_boundary: none
#   storage_boundary: source checkout read-only; explicit aggregate report write path
#   network_boundary: none
#   user_data_boundary: original public DP files; raw text, source IDs, speaker handles and per-edge predictions never emitted
#   admin_only: false
#   tests: research/edcm/tests/test_molweni_incremental.py
#   rollout: explicitly invoked retrospective Stack-local comparison; no activation
#   rollback: retire CLI; preserve the immutable original and derived aggregate receipts
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: molweni_incremental_paired_auc
#   given: aligned eligible edge labels, finite role and response scores, and exact dialogue clusters
#   then: same whole-dialogue resample weights for both ranks; tie contributes half; missing class resamples counted and omitted
#   class: correctness
# id: molweni_incremental_no_score_imputation
#   given: missing score, invalid cluster or class
#   then: fail closed; do not manufacture a neutral measurement
#   class: correctness
# id: molweni_incremental_historical_identity
#   given: verified source, original frozen instrument and exact producer runtime
#   then: reconstruct the complete original report bytes before emitting a separate retrospective aggregate
#   class: provenance
# id: molweni_incremental_immutable_inputs
#   given: explicit aggregate destination path
#   then: refuse existing or alias destinations and writes inside upstream corpus; create the new aggregate exclusively
#   class: provenance
# === END CONTRACTS ===
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from research.edcm import molweni_correction as c
from research.edcm import multiwoz_projection as m

PROTOCOL_PATH = Path(__file__).with_name("MOLWENI_INCREMENTAL_PROTOCOL.json")
ORIGINAL_REPORT_PATH = PROTOCOL_PATH.parent / "evidence" / "molweni-correction-window-v1.json"
ORIGINAL_FILE_SHA256 = "d109a14ed253502bcee79318f1778299448b14bb8aa789480dd979e060f098cb"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def pairwise_kernel(positive, negative):
    """Ranking witness: greater contributes 1; equality 1/2; lower 0."""
    return (positive[:, None] > negative[None, :]).astype(float) + 0.5 * (positive[:, None] == negative[None, :])


def weighted_auc(kernel, positive_weights, negative_weights):
    denom = positive_weights.sum() * negative_weights.sum()
    if not denom:
        return None
    return float(positive_weights @ kernel @ negative_weights / denom)


def comparison(role, response, labels, dialogue, repetitions=2000, seed=272729):
    role = np.asarray(role)
    response = np.asarray(response)
    labels = np.asarray(labels)
    dialogue = np.asarray(dialogue)
    require(role.ndim == response.ndim == labels.ndim == dialogue.ndim == 1, "expected 1-d aligned columns")
    require(role.shape == response.shape == labels.shape == dialogue.shape, "column shape mismatch")
    require(len(role) and np.isfinite(role).all() and np.isfinite(response).all(), "missing score")
    require(set(labels) == {0, 1}, "missing class")
    require(np.issubdtype(dialogue.dtype, np.integer), "cluster ids must be integers")
    clusters = len(set(dialogue))
    require(set(dialogue) == set(range(clusters)), "non-contiguous clusters")
    require(repetitions > 0, "no resamples")

    pos = labels == 1
    neg = labels == 0
    role_kernel = pairwise_kernel(role[pos], role[neg])
    response_kernel = pairwise_kernel(response[pos], response[neg])
    delta_kernel = role_kernel - response_kernel
    wp, wn = np.ones(pos.sum(), dtype=np.int64), np.ones(neg.sum(), dtype=np.int64)
    point_r = weighted_auc(role_kernel, wp, wn)
    point_y = weighted_auc(response_kernel, wp, wn)
    point = weighted_auc(delta_kernel, wp, wn)
    rng = np.random.Generator(np.random.PCG64(seed))
    diffs = []
    undefined = 0
    for _ in range(repetitions):
        weights = np.bincount(rng.integers(0, clusters, size=clusters), minlength=clusters)[dialogue]
        delta = weighted_auc(delta_kernel, weights[pos], weights[neg])
        if delta is None:
            undefined += 1
        else:
            diffs.append(delta)
    require(bool(diffs), "all replicates undefined")
    lo, hi = map(float, np.quantile(diffs, [0.025, 0.975]))
    return {
        "role_delta_auc": point_r,
        "response_only_auc": point_y,
        "auc_difference": point,
        "interval_95": [lo, hi],
        "dialogue_clusters": clusters,
        "positive": int(pos.sum()),
        "negative": int(neg.sum()),
        "bootstrap_defined": len(diffs),
        "bootstrap_undefined": undefined,
        "direction_diagnostic_only": "SUPPORT" if lo > 0 else "REJECT" if hi <= 0 else "UNRESOLVED",
        "margin_0.02_diagnostic_only": "SUPPORT" if lo > 0.02 else "REJECT" if hi <= 0.02 else "UNRESOLVED",
    }


def reconstruct_historical(frozen, inventory, identity, endpoints, chain, result):
    """Assemble the original report schema from freshly executed observations."""
    report = {
        "schema": "edcm.molweni-correction-window-report/1",
        "protocol_sha256": hashlib.sha256(c.PROTOCOL_PATH.read_bytes()).hexdigest(),
        "instrument_sha256": hashlib.sha256(Path(c.__file__).read_bytes()).hexdigest(),
        "native_evaluator_sha256": hashlib.sha256(Path(m.__file__).read_bytes()).hexdigest(),
        "producer_identity": identity,
        "source": frozen["source"],
        "source_inventory": inventory,
        "scored_partition": "test",
        "scored_endpoint_occurrences": endpoints,
        "edge_evidence_chain_sha256": chain,
        "comparison": result,
        "hmmm": frozen["hmmm"],
    }
    report["receipt_sha256"] = c.e.digest(report)
    return c.e.canonical(report) + b"\n"


def require_exact_replay(replayed, historical):
    """Reject missing/changed bytes, including harmless-looking serialization drift."""
    require(hashlib.sha256(historical).hexdigest() == ORIGINAL_FILE_SHA256, "original report bytes differ")
    require(replayed == historical, "independent complete report replay differs")


def experiment(source_root, historical_receipt=ORIGINAL_REPORT_PATH):
    protocol = json.loads(PROTOCOL_PATH.read_bytes(), object_pairs_hook=c.unique_object)
    historical = Path(historical_receipt).read_bytes()
    require(hashlib.sha256(historical).hexdigest() == ORIGINAL_FILE_SHA256, "original report bytes differ")
    original = json.loads(historical, object_pairs_hook=c.unique_object)
    require(original["receipt_sha256"] == protocol["original_receipt_sha256"], "original receipt identity differs")
    require(hashlib.sha256(c.PROTOCOL_PATH.read_bytes()).hexdigest() == protocol["original_protocol_sha256"], "historical protocol differs")
    require(hashlib.sha256(Path(c.__file__).read_bytes()).hexdigest() == protocol["original_instrument_sha256"], "historical instrument differs")
    frozen = json.loads(c.PROTOCOL_PATH.read_bytes(), object_pairs_hook=c.unique_object)
    dialogues, inventory = c.read_source(source_root, frozen["source"])
    identity, _ = m.initialize()
    values, labels, clusters, endpoints, chain = c.score_dialogues(dialogues)
    reproduced = c.summarize(values, labels, clusters)
    replayed = reconstruct_historical(frozen, inventory, identity, endpoints, chain, reproduced)
    require_exact_replay(replayed, historical)
    result = comparison(values[:, 0], values[:, 1], labels, clusters)
    require(abs(result["role_delta_auc"] - reproduced["scores"]["role_delta"]["auc"]) < 1e-15, "independent rank witness disagrees")
    require(abs(result["response_only_auc"] - reproduced["scores"]["response_only"]["auc"]) < 1e-15, "independent rank witness disagrees")
    report = {
        "schema": "edcm.molweni-role-subtraction-incremental-report/1",
        "standing": "RETROSPECTIVE DESCRIPTIVE ONLY; public original test; not fresh confirmatory evidence",
        "protocol_sha256": hashlib.sha256(PROTOCOL_PATH.read_bytes()).hexdigest(),
        "instrument_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "historical_replay": {
            "exact_complete_report_bytes": True,
            "report_file_sha256": hashlib.sha256(replayed).hexdigest(),
            "receipt_sha256": original["receipt_sha256"],
            "edge_evidence_chain_sha256": chain,
            "producer_identity": identity,
            "source_inventory_reconciled": True,
            "source_commit": frozen["source"]["commit"],
            "scored_endpoints": endpoints
        },
        "comparison": result,
        "canon_selection": None,
        "hmmm": ["Comparisons were designed after the original public AUCs became known.", "Fresh empirical replication and independent custody remain unresolved.", "Practical-benefit margin is provisional before fresh evaluation."]
    }
    report["receipt_sha256"] = c.e.digest(report)
    return report


def validate_output_path(destination, source_root, historical_receipt):
    """Reject existing/alias destinations before computing the native aggregate."""
    destination = Path(destination)
    require(
        not destination.exists() and not destination.is_symlink(),
        "aggregate destination already exists",
    )
    path = destination.resolve()
    require(not path.is_relative_to(Path(source_root).resolve()), "output is inside upstream corpus checkout")
    for frozen in (Path(historical_receipt), ORIGINAL_REPORT_PATH, PROTOCOL_PATH, c.PROTOCOL_PATH):
        require(path != frozen.resolve(), "output would overwrite frozen evidence")


def write_aggregate(destination, raw):
    """Exclusive creation preserves pre-existing files even after preflight."""
    with Path(destination).open("xb") as handle:
        handle.write(raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--historical-receipt", type=Path, default=ORIGINAL_REPORT_PATH)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output", type=Path)
    mode.add_argument("--verify", type=Path)
    args = parser.parse_args()
    if args.output is not None:
        validate_output_path(args.output, args.source_root, args.historical_receipt)
    raw = c.e.canonical(experiment(args.source_root, args.historical_receipt)) + b"\n"
    if args.output is not None:
        write_aggregate(args.output, raw)
    else:
        require(args.verify.read_bytes() == raw, "independent aggregate replay differs")


if __name__ == "__main__":
    main()
# ratios: loc_comments=157:48 imports_exports=8:10 calls_definitions=73:10

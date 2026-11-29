# ratios: loc_comments=265:37 imports_exports=11:11 calls_definitions=115:11
"""Bounded Molweni DP Correction-vs-Comment comparison; no raw data publication.

Run from Stack: python -m research.edcm.molweni_correction --source-root /path/Molweni --output /tmp/molweni-correction.json
Repeat with --verify /tmp/molweni-correction.json to independently replay.
"""

# === MODULE_BUILD ===
# id: stack_edcm_molweni_correction
#   module_name: molweni_correction
#   module_kind: instrument
#   owner: The-Interdependency/stack
#   summary: tests a fixed role-local C-origin candidate against source-native discourse labels
#   public_surface: CLI aggregate-only report and independent verification
#   internal_surface: bounded source adapter, native endpoint scoring, tie-aware cluster analysis
#   auth_boundary: none
#   storage_boundary: source checkout read-only; explicit aggregate output path
#   network_boundary: none
#   user_data_boundary: original public DP files; no source records or speaker values published
#   admin_only: false
#   tests: research/edcm/tests/test_molweni_correction.py
#   rollout: explicitly invoked Stack-local candidate only
#   rollback: retire this command while preserving frozen evidence
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: molweni_source_exact
#   given: frozen DP source bytes
#   then: complete source inventory, disjoint dialogue ids and relation accounting reconcile before scoring
#   class: provenance
# id: molweni_role_window
#   given: a unique forward cross-speaker Correction or Comment link
#   then: only exact x and y texts enter the fixed role-local score and the role reversal negates it
#   class: correctness
# id: molweni_cluster_auc
#   given: eligible labelled links
#   then: ties contribute one-half, each resample preserves all edges of sampled dialogues, no label-based fit occurs
#   class: correctness
# === END CONTRACTS ===
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path

import numpy as np
from edcm.measurement.metrics.compute import _compute_C
from research.edcm import epicycle_projection as e
from research.edcm import multiwoz_projection as m

PROTOCOL_PATH = Path(__file__).with_name("MOLWENI_CORRECTION_PROTOCOL.json")
SCORES = (
    "role_delta",
    "response_only",
    "antecedent_only",
    "reversed_roles",
    "maintained_c_response",
    "length_response",
)
TARGET = {"Correction": 1, "Comment": 0}
PARTITIONS = ("train", "dev", "test")
C_INDEX = e.AXES.index("C")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate object key")
        result[key] = value
    return result


def eligible_edges(dialogue):
    edus = dialogue["edus"]
    relations = dialogue["relations"]
    require(type(edus) is list and bool(edus), "invalid EDU sequence")
    require(type(relations) is list, "invalid relation sequence")
    for edu in edus:
        require(
            type(edu) is dict
            and set(edu) == {"text", "speaker"}
            and type(edu["text"]) is str
            and type(edu["speaker"]) is str,
            "invalid EDU schema",
        )
        # Invalid scalar sequences may not enter the native producer.
        edu["text"].encode("utf-8", errors="strict")
        edu["speaker"].encode("utf-8", errors="strict")
    for r in relations:
        require(
            type(r) is dict
            and set(r) == {"x", "y", "type"}
            and type(r["x"]) is int
            and type(r["y"]) is int
            and 0 <= r["x"] < len(edus)
            and 0 <= r["y"] < len(edus)
            and type(r["type"]) is str
            and bool(r["type"]),
            "invalid relation schema",
        )
    multiplicity = Counter((r["x"], r["y"]) for r in relations)
    counts, included = Counter(), []
    for r in relations:
        x, y, label = r["x"], r["y"], r["type"]
        if label not in TARGET:
            reason = "other_label"
        elif multiplicity[x, y] != 1:
            reason = "ambiguous_pair"
        elif x >= y:
            reason = "nonforward"
        elif not edus[x]["speaker"] or not edus[y]["speaker"]:
            reason = "unknown_speaker"
        elif edus[x]["speaker"] == edus[y]["speaker"]:
            reason = "same_speaker"
        elif not edus[x]["text"] or not edus[y]["text"]:
            reason = "empty_text"
        else:
            reason = label
            included.append((x, y, TARGET[label]))
        counts[reason] += 1
    require(sum(counts.values()) == len(relations), "relation accounting disagrees")
    return included, counts


def read_source(root, source):
    root = Path(root)
    payloads = {}
    for file, expected in source["files"].items():
        raw = (root / file).read_bytes()
        require(
            sha256(raw).hexdigest() == expected, "source identity mismatch: " + file
        )
        if file.endswith(".json"):
            payloads[file] = raw
    seen, inventory, test = set(), {}, []
    for split in PARTITIONS:
        data = json.loads(
            payloads.pop(f"DP/{split}.json"), object_pairs_hook=unique_object
        )
        require(type(data) is list, "invalid source partition")
        counts, labels = Counter(), Counter()
        utterances = links = 0
        for row in data:
            require(
                type(row) is dict
                and set(row) == {"id", "edus", "relations"}
                and type(row["id"]) is str
                and bool(row["id"]),
                "invalid dialogue schema",
            )
            require(row["id"] not in seen, "overlapping source dialogue ids")
            seen.add(row["id"])
            selected, accounting = eligible_edges(row)
            counts.update(accounting)
            labels.update(r["type"] for r in row["relations"])
            utterances += len(row["edus"])
            links += len(row["relations"])
            if split == "test" and selected:
                # Keep only the original turn strings and ordinal links in memory.
                test.append((tuple(edu["text"] for edu in row["edus"]), selected))
        actual = [len(data), utterances, links]
        require(
            actual == source["expected_inventory"][split],
            "source count differs: " + split,
        )
        require(
            sum(counts.values()) == links and sum(labels.values()) == links,
            "relation reconciliation differs",
        )
        inventory[split] = {
            "counts": actual,
            "label_counts": dict(labels),
            "eligibility": dict(counts),
        }
    return test, inventory


def native_endpoint(text):
    root, graph_digest = m.replay(m.close_round(text), text)
    cache = m.DisplayCache()
    coordinates, present = cache.addressed(root)
    full_norm = math.sqrt(cache.norm_squared(root))
    require(full_norm > 0 and present > 0, "undefined native C direction")
    cosine = float(coordinates @ m.BASIS[:, C_INDEX] / full_norm)
    require(math.isfinite(cosine) and abs(cosine) <= 1 + 1e-10, "invalid C cosine")
    return cosine, _compute_C(text, m.CANON), len(text), graph_digest


def role_scores(x, y):
    delta = y[0] - x[0]
    return delta, y[0], x[0], -delta, y[1], y[2]


def score_dialogues(dialogues):
    values, labels, clusters, endpoint_count = [], [], [], 0
    chain = sha256()
    for cluster, (texts, selected) in enumerate(dialogues):
        used = sorted({i for x, y, _ in selected for i in (x, y)})
        endpoints = {i: native_endpoint(texts[i]) for i in used}
        endpoint_count += len(endpoints)
        for x, y, label in selected:
            row = role_scores(endpoints[x], endpoints[y])
            values.append(row)
            labels.append(label)
            clusters.append(cluster)
            chain.update(
                e.canonical(
                    [cluster, x, y, label, endpoints[x][3], endpoints[y][3], row]
                )
            )
    return (
        np.array(values),
        np.array(labels),
        np.array(clusters),
        endpoint_count,
        chain.hexdigest(),
    )


def auc(score, labels, weights=None):
    if weights is None:
        weights = np.ones(len(score), dtype=np.int64)
    _, bins = np.unique(score, return_inverse=True)
    pos = np.bincount(bins, weights=weights * labels)
    neg = np.bincount(bins, weights=weights * (1 - labels))
    if not pos.sum() or not neg.sum():
        return None
    return float(pos @ (np.cumsum(neg) - 0.5 * neg) / (pos.sum() * neg.sum()))


def summarize(values, labels, clusters, *, repetitions=2000, seed=272729):
    require(
        len(values) == len(labels) == len(clusters) and len(values),
        "empty or malformed score table",
    )
    require(
        np.all(np.isfinite(values)) and set(labels) == {0, 1},
        "invalid or incomplete score classes",
    )
    n = len(np.unique(clusters))
    require(set(clusters) == set(range(n)), "invalid cluster ordinals")
    rng = np.random.default_rng(seed)
    bootstrap, undefined = [], 0
    for _ in range(repetitions):
        weights = np.bincount(rng.integers(0, n, size=n), minlength=n)[clusters]
        row = [auc(column, labels, weights) for column in values.T]
        if row[0] is None:
            undefined += 1
        else:
            bootstrap.append(row)
    require(bool(bootstrap), "all bootstrap resamples undefined")
    intervals = np.quantile(np.array(bootstrap), (0.025, 0.975), axis=0)
    result = {}
    for i, name in enumerate(SCORES):
        result[name] = {
            "auc": auc(values[:, i], labels),
            "interval_95": intervals[:, i].tolist(),
        }
    lo, hi = result["role_delta"]["interval_95"]
    standing = (
        "SURVIVED_LOCALLY"
        if lo > 0.5
        else "FALSIFIED_DIRECTION" if hi < 0.5 else "UNRESOLVED"
    )
    return {
        "scores": result,
        "primary_standing": standing,
        "bootstrap_defined": len(bootstrap),
        "bootstrap_undefined": undefined,
        "clusters": n,
        "positive": int(labels.sum()),
        "negative": int(len(labels) - labels.sum()),
    }


def experiment(source_root):
    protocol = json.loads(PROTOCOL_PATH.read_bytes(), object_pairs_hook=unique_object)
    test, inventory = read_source(source_root, protocol["source"])
    identity, _ = m.initialize()
    require(
        identity["work_graph_sha256"] == protocol["producer_work_graph_sha256"],
        "producer graph differs",
    )
    values, labels, clusters, endpoints, digest = score_dialogues(test)
    result = summarize(values, labels, clusters)
    expected = inventory["test"]["eligibility"]
    require(
        result["positive"] == expected["Correction"]
        and result["negative"] == expected["Comment"],
        "eligible test labels did not reconcile",
    )
    report = {
        "schema": "edcm.molweni-correction-window-report/1",
        "protocol_sha256": sha256(PROTOCOL_PATH.read_bytes()).hexdigest(),
        "instrument_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "native_evaluator_sha256": sha256(Path(m.__file__).read_bytes()).hexdigest(),
        "producer_identity": identity,
        "source": protocol["source"],
        "source_inventory": inventory,
        "scored_partition": "test",
        "scored_endpoint_occurrences": endpoints,
        "edge_evidence_chain_sha256": digest,
        "comparison": result,
        "hmmm": protocol["hmmm"],
    }
    report["receipt_sha256"] = e.digest(report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output", type=Path)
    mode.add_argument("--verify", type=Path)
    args = parser.parse_args()
    raw = e.canonical(experiment(args.source_root)) + b"\n"
    if args.output is not None:
        args.output.write_bytes(raw)
    else:
        require(args.verify.read_bytes() == raw, "independent report replay differs")


if __name__ == "__main__":
    main()
# ratios: loc_comments=265:37 imports_exports=11:11 calls_definitions=115:11

# ratios: loc_comments=125:37 imports_exports=12:5 calls_definitions=55:5
"""Bounded C-origin direction test on ANLI's pinned nonconversational R1 dev data.

Run: python -m research.edcm.anli_c_role --source-root /path/anli --output /tmp/anli.json
Repeat: python -m research.edcm.anli_c_role --source-root /path/anli --verify /tmp/anli.json
No private or licensed source text, record IDs or row scores in the receipt.
"""
# === MODULE_BUILD ===
# id: stack_edcm_anli_c_role
#   module_name: anli_c_role
#   module_kind: instrument
#   owner: The-Interdependency/stack
#   summary: tests the unchanged fixed C-origin direction against annotated nonconversational contradiction versus entailment
#   public_surface: aggregate-only report and replay CLI
#   internal_surface: source verification, eligibility census, exact context clustering, existing C projection and AUC
#   auth_boundary: none
#   storage_boundary: read-only licensed source files; aggregate output path
#   network_boundary: none
#   user_data_boundary: no redistribution or row-level output
#   admin_only: false
#   tests: research/edcm/tests/test_anli_c_role.py
#   rollout: explicitly invoked noncommercial Stack-local candidate
#   rollback: retire runner while preserving scoped aggregate evidence
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: anli_c_source_exact
#   given: frozen source bytes and one distinct gold-labelled context/statement pair per unique UID
#   then: source counts and eligible context clusters reconcile with frozen inventory before scoring
#   class: provenance
# id: anli_c_role_score
#   given: an eligible premise/hypothesis pair
#   then: scores depend only on its two exact texts and preserve the already-frozen directional scorer; equal contexts share one bootstrap cluster
#   class: correctness
# id: anli_c_exclusive_output
#   given: requested aggregate output path
#   then: existing evidence and licensed source checkout remain untouched
#   class: correctness
# === END CONTRACTS ===
from __future__ import annotations

import argparse
from collections import Counter
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path

import numpy as np
from research.edcm import epicycle_projection as e
from research.edcm import molweni_correction as c
from research.edcm import multiwoz_projection as m

PROTOCOL_PATH = Path(__file__).with_name("ANLI_C_ROLE_PROTOCOL.json")
TARGET = {"c": 1, "e": 0}
LABELS = set(TARGET) | {"n"}


def read_source(source_root, source):
    source_root = Path(source_root)
    payloads = {}
    for path, expected in source["files"].items():
        raw = (source_root / path).read_bytes()
        e.require(sha256(raw).hexdigest() == expected, "source bytes differ: " + path)
        payloads[path] = raw
    reader = csv.DictReader(StringIO(payloads[source["csv_path"]].decode("utf8"), newline=""),
                            strict=True)
    header = reader.fieldnames
    e.require(header and len(set(header)) == len(header) and
              {"context", "statement", "uid", "gold_label"} <= set(header),
              "invalid CSV header")
    ids, pairs, contexts = set(), set(), set()
    eligible, cluster_of = [], {}
    labels = Counter()
    endpoints = set()
    for row_index, row in enumerate(reader):
        e.require(None not in row and all(isinstance(v, str) for v in row.values()),
                  "malformed CSV row")
        x, y, uid, label = (row[key] for key in ("context", "statement", "uid", "gold_label"))
        e.require(x and y and uid and label in LABELS, "invalid source fields")
        e.require(uid not in ids and (x, y) not in pairs, "duplicate UID or pair")
        ids.add(uid)
        pairs.add((x, y))
        contexts.add(x)
        labels[label] += 1
        if label in TARGET:
            cluster = cluster_of.setdefault(x, len(cluster_of))
            eligible.append((row_index, x, y, TARGET[label], cluster))
            endpoints.update((x, y))
    inventory = {
        "rows": sum(labels.values()),
        "labels": dict(labels),
        "unique_uids": len(ids),
        "unique_pairs": len(pairs),
        "unique_contexts": len(contexts),
        "eligible": len(eligible),
        "eligible_context_clusters": len(cluster_of),
        "eligible_unique_endpoints": len(endpoints),
    }
    e.require(inventory == source["expected_inventory"], "source inventory differs")
    return eligible, inventory


def score_pairs(eligible):
    endpoints = {}
    chain = sha256()
    values, labels, clusters = [], [], []
    for ordinal, x, y, label, cluster in eligible:
        for text in (x, y):
            if text not in endpoints:
                endpoints[text] = c.native_endpoint(text)
        a, b = endpoints[x], endpoints[y]
        row = c.role_scores(a, b)
        values.append(row)
        labels.append(label)
        clusters.append(cluster)
        chain.update(e.canonical([ordinal, cluster, label, a[3], b[3], row]))
    return np.array(values), np.array(labels), np.array(clusters), len(endpoints), chain.hexdigest()


def experiment(source_root):
    protocol = json.loads(PROTOCOL_PATH.read_bytes(), object_pairs_hook=c.unique_object)
    eligible, inventory = read_source(source_root, protocol["source"])
    identity, _ = m.initialize()
    e.require(identity["work_graph_sha256"] == protocol["producer_work_graph_sha256"],
              "producer graph differs")
    values, labels, clusters, n_endpoints, digest = score_pairs(eligible)
    result = c.summarize(values, labels, clusters)
    e.require(result["positive"] == inventory["labels"]["c"] and
              result["negative"] == inventory["labels"]["e"] and
              result["clusters"] == inventory["eligible_context_clusters"] and
              n_endpoints == inventory["eligible_unique_endpoints"],
              "score inventory differs")
    report = {
        "schema": "edcm.anli-c-role-report/1",
        "protocol_sha256": sha256(PROTOCOL_PATH.read_bytes()).hexdigest(),
        "instrument_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "native_evaluator_sha256": sha256(Path(m.__file__).read_bytes()).hexdigest(),
        "fixed_molweni_c_scorer_sha256": sha256(Path(c.__file__).read_bytes()).hexdigest(),
        "producer_identity": identity,
        "source": protocol["source"],
        "source_inventory": inventory,
        "scored_partition": "R1 development annotation release",
        "pair_evidence_chain_sha256": digest,
        "comparison": result,
        "hmmm": protocol["hmmm"],
        "canon_selection": None,
    }
    return report | {"receipt_sha256": e.digest(report)}


def guard_output(source_root, target):
    """Refuse to alter a source checkout or replace existing evidence."""
    path = Path(target)
    e.require(not path.resolve().is_relative_to(Path(source_root).resolve()),
              "output cannot be inside licensed source checkout")
    e.require(not path.exists() and not path.is_symlink(), "output already exists")
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output", type=Path)
    mode.add_argument("--verify", type=Path)
    args = parser.parse_args()
    output = guard_output(args.source_root, args.output) if args.output is not None else None
    raw = e.canonical(experiment(args.source_root)) + b"\n"
    if output is not None:
        guard_output(args.source_root, output)
        with output.open("xb") as stream:
            stream.write(raw)
    else:
        e.require(args.verify.read_bytes() == raw, "independent report replay differs")


if __name__ == "__main__":
    main()
# ratios: loc_comments=125:37 imports_exports=12:5 calls_definitions=55:5

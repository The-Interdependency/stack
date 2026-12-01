# ratios: loc_comments=124:40 imports_exports=11:10 calls_definitions=62:10
"""Test endpoint-separability against frozen relational checkerboard controls.

Usage: python -m research.edcm.role_window_controls --output /tmp/role-window.json
Replay independently with --verify /tmp/role-window.json.
"""
# === MODULE_BUILD ===
# id: stack_edcm_role_window_controls
#   module_name: role_window_controls
#   module_kind: instrument
#   owner: The-Interdependency/stack
#   summary: tests whether fixed endpoint and joint scores preserve controlled relational distinctions
#   public_surface: aggregate receipt generation and replay CLI
#   internal_surface: checkerboard AUC, ordered native pairs, recursive field comparison
#   auth_boundary: none
#   storage_boundary: explicit receipt output path
#   network_boundary: none
#   user_data_boundary: synthetic fixture text only
#   admin_only: false
#   tests: research/edcm/tests/test_role_window_controls.py
#   rollout: Stack-local synthetic candidate only
#   rollback: retire runner while retaining sealed evidence
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: edcm_checkerboard_separability
#   given: a complete two-by-two endpoint score grid with balanced relational checkerboard labels
#   then: any endpoint-separable score yields tie-aware AUC one-half and cannot strictly separate
#   class: correctness
# id: edcm_role_scope_order
#   given: a signed ordered two-by-two scope grid
#   then: expansion must exceed both stable cells and both stable cells must exceed contraction to satisfy the frozen rule
#   class: correctness
# id: edcm_role_native_field
#   given: a closed native endpoint
#   then: recursive coordinates preserve all addressed vector occurrences and norm; self cosine is one
#   class: correctness
# id: edcm_role_sealed_output
#   given: an existing output path
#   then: refuse replacement and retain the exact existing bytes
#   class: provenance
# === END CONTRACTS ===
from __future__ import annotations

import argparse
from functools import lru_cache
from hashlib import sha256
import json
import math
from pathlib import Path
import platform

import numpy as np
from research.edcm import epicycle_projection as e
from research.edcm import multiwoz_projection as m

HERE = Path(__file__).resolve().parent
PROTOCOL = HERE / "ROLE_WINDOW_CONTROLS_PROTOCOL.json"
TOL = 1e-12


def auc(positive, negative):
    comparisons = [p - n for p in positive for n in negative]
    return sum(1 if d > TOL else 0 if d < -TOL else 0.5 for d in comparisons) / len(comparisons)


def cells_auc(cells, positive):
    pos = [cells[i][j] for i in range(2) for j in range(2)
           if (i == j) == (positive == "diagonal")]
    neg = [cells[i][j] for i in range(2) for j in range(2)
           if (i == j) != (positive == "diagonal")]
    value = auc(pos, neg)
    return {"auc": value, "strict_separation": min(pos) - max(neg) > TOL,
            "margin": min(pos) - max(neg)}


def scope_order(cells):
    stable = [cells[0][0], cells[1][1]]
    expansion, contraction = cells[0][1], cells[1][0]
    margin = min(expansion - max(stable), min(stable) - contraction)
    return {"expansion": expansion, "contraction": contraction, "stable": stable,
            "strict_order": margin > TOL, "margin": margin}


@lru_cache(maxsize=128)
def endpoint(text):
    obj = m.close_round(text)
    root, receipt = m.replay(obj, text)
    cache = m.DisplayCache()
    coordinates, present = cache.addressed(root, verify=True)
    norm = math.sqrt(cache.norm_squared(root))
    e.require(norm > 0 and present > 0, "undefined endpoint direction")
    scores = coordinates @ m.BASIS / norm
    fields = full_field(root, cache)
    return obj, receipt, scores, fields


def full_field(root, cache):
    """Obtain every local occurrence using the released native class identity."""
    fields, pending = {}, [((), root)]
    while pending:
        path, node = pending.pop()
        for role in ("placed", "additive"):
            fields[path, role] = cache.value(node, role)
        for i, (member, ray) in enumerate(zip(node.participants, node.rays, strict=True)):
            depth = node.depth(i)
            address = path + (depth,)
            fields[address, "ray"] = cache.value(node, "ray", depth)
            if isinstance(member, m.NATIVE.Closed):
                pending.append((address, member.interior))
    norm = math.fsum(abs(v)**2 for v in fields.values())
    e.require(math.isclose(norm, cache.norm_squared(root), rel_tol=1e-12), "recursive norm disagrees")
    return fields


def direct_cosine(a, b):
    numerator = math.fsum((a[key] * b[key].conjugate()).real for key in sorted(a.keys() & b.keys()))
    denominator = math.sqrt(math.fsum(abs(v)**2 for v in a.values()) *
                            math.fsum(abs(v)**2 for v in b.values()))
    e.require(denominator > 0, "undefined endpoint relation")
    return numerator / denominator


def joint(x, y, axis):
    obj = m.close_prefix([endpoint(x)[0], m.SEPARATOR, endpoint(y)[0]])
    root, receipt = m.replay(obj, x + "\n" + y)
    cache = m.DisplayCache()
    coordinates, present = cache.addressed(root, verify=True)
    norm = math.sqrt(cache.norm_squared(root))
    e.require(norm > 0 and present > 0, "undefined joint direction")
    value = float(coordinates @ m.BASIS[:, axis] / norm)
    return value, receipt


def evaluate(fixture):
    idx = e.AXES.index(fixture["axis"])
    scores = {name: [[None] * 2 for _ in range(2)] for name in ("delta", "joint", "direct")}
    receipts = []
    for i, x in enumerate(fixture["x"]):
        for j, y in enumerate(fixture["y"]):
            a, b = endpoint(x), endpoint(y)
            scores["delta"][i][j] = float(b[2][idx] - a[2][idx])
            scores["joint"][i][j], pair_receipt = joint(x, y, idx)
            scores["direct"][i][j] = direct_cosine(a[3], b[3])
            receipts.append([i, j, a[1], b[1], pair_receipt])
    mode = fixture["positive"]
    if mode == "signed":
        evaluations = {s: scope_order(scores[s]) for s in ("delta", "joint")}
    else:
        evaluations = {s: cells_auc(v, mode) for s, v in scores.items()}
        e.require(evaluations["delta"]["auc"] == 0.5, "separable score checkerboard invariant failed")
    return {"id": fixture["id"], "axis": fixture["axis"], "scores": scores,
            "evaluations": evaluations, "native_receipts": receipts}


def run():
    protocol = json.loads(PROTOCOL.read_bytes())
    identity, matrix = m.initialize()
    e.require(identity["work_graph_sha256"] == protocol["producer_work_graph_sha256"], "protocol work graph differs")
    fixtures = [evaluate(f) for f in protocol["fixtures"]]
    report = {
        "schema": "edcm.role-window-controls-receipt/1",
        "protocol_sha256": sha256(PROTOCOL.read_bytes()).hexdigest(),
        "instrument_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "native_evaluator_sha256": sha256(Path(m.__file__).read_bytes()).hexdigest(),
        "producer_identity": identity,
        "runtime": {"python": platform.python_version(), "numpy": np.__version__,
                    "platform": platform.system(), "machine": platform.machine()},
        "matrix": matrix,
        "results": fixtures,
        "hmmm": protocol["hmmm"],
        "canon_selection": None,
    }
    return report | {"receipt_sha256": e.digest(report)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--output", type=Path)
    target.add_argument("--verify", type=Path)
    args = parser.parse_args()
    data = e.canonical(run()) + b"\n"
    if args.output:
        with args.output.open("xb") as stream:
            stream.write(data)
    else:
        e.require(args.verify.read_bytes() == data, "independent receipt replay differs")


if __name__ == "__main__":
    main()

# ratios: loc_comments=124:40 imports_exports=11:10 calls_definitions=62:10

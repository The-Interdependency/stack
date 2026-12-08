# ratios: loc_comments=323:46 imports_exports=8:30 calls_definitions=137:32
"""Recover synthetic coefficient functions with exact independent probes and finite algebraic search.

Generate: python -m research.edcm.coefficient_function_search --output /tmp/coefficient-function.json
Replay: python -m research.edcm.coefficient_function_search --verify /tmp/coefficient-function.json
"""
# === MODULE_BUILD ===
# id: stack_edcm_coefficient_function_search
#   module_name: coefficient_function_search
#   module_kind: instrument
#   owner: The-Interdependency/stack
#   summary: exact synthetic coefficient extraction and finite-family law search
#   public_surface: generate/replay deterministic synthetic evidence
#   internal_surface: rational geometry, independent probes, RREF recovery, negative controls
#   auth_boundary: none
#   storage_boundary: exclusive receipt output; read-only frozen protocol or replay target
#   network_boundary: none
#   user_data_boundary: generated rational fixtures only
#   admin_only: false
#   tests: research/edcm/tests/test_coefficient_function_search.py
#   rollout: Stack-local mathematical synthetic witness only
#   rollback: retire instrument while preserving sealed receipt
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: coefficient_independent_probe
#   given: exact synthetic linear response to independent nonzero probe steps
#   then: centered differences recover all coefficients exactly and two step sizes agree
#   class: correctness
# id: coefficient_family_recovery
#   given: frozen finite rational feature family and discovery observations
#   then: rank, consistency, free variables and exact held-out residuals distinguish recoverable and failed laws
#   class: correctness
# id: coefficient_observational_alias
#   given: a discovery-null feature with a held-out nonzero value
#   then: two distinct coefficient functions fit discovery identically and disagree on validation
#   class: correctness
# id: coefficient_geometry_boundary
#   given: rational endpoint geometry and common scaling, swap, reflection, rotation, or zero radius
#   then: signed and unsigned geometric changes follow declared laws; undefined denominators remain typed
#   class: correctness
# id: coefficient_readout_sealed
#   given: an existing output path
#   then: refuse replacement and retain existing bytes exactly
#   class: provenance
# === END CONTRACTS ===
from __future__ import annotations

import argparse
from dataclasses import dataclass
from fractions import Fraction as Q
from hashlib import sha256
import itertools
import json
from pathlib import Path

PROTOCOL = Path(__file__).with_name("COEFFICIENT_FUNCTION_SEARCH_PROTOCOL.json")
CHANNELS = tuple(f"K{i:02}" for i in range(1, 12))


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode()


def digest(value):
    return sha256(canonical(value)).hexdigest()


def exact(value):
    if isinstance(value, Q):
        return str(value)
    if isinstance(value, (list, tuple)):
        return [exact(x) for x in value]
    if isinstance(value, dict):
        return {k: exact(v) for k, v in value.items()}
    return value


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def unit(t):
    return (1 - t * t) / (1 + t * t), 2 * t / (1 + t * t)


@dataclass(frozen=True)
class Pair:
    ra: Q
    rb: Q
    relative: Q
    global_angle: Q

    def endpoints(self):
        require(self.ra >= 0 and self.rb >= 0, "negative radius")
        gx, gy = unit(self.global_angle)
        tx, ty = unit(self.relative)
        p = self.ra * gx, self.ra * gy
        q = self.rb * (gx * tx - gy * ty), self.rb * (gx * ty + gy * tx)
        require(sum(a * a for a in p) == self.ra**2, "first radius norm mismatch")
        require(sum(a * a for a in q) == self.rb**2, "second radius norm mismatch")
        return p, q

    def record(self):
        return {"ra": self.ra, "rb": self.rb, "relative_t": self.relative, "global_t": self.global_angle,
                "endpoints": self.endpoints()}


def quotient(numerator, denominator):
    if denominator == 0:
        return {"standing": "undefined", "reason": "zero-denominator"}
    return {"standing": "defined", "value": numerator / denominator}


def features(pair):
    p, q = pair.endpoints()
    a, b = pair.ra, pair.rb
    D = p[0] * q[0] + p[1] * q[1]
    W = p[0] * q[1] - p[1] * q[0]
    T = a * b
    base = {"one": Q(1), "ra": a, "rb": b, "raw_dot": D, "raw_wedge": W,
            "abs_raw_wedge": abs(W), "grid_null": (a - 1) * (a - 2) * (a - 3)}
    names = ("c", "s", "ratio_sum", "ratio_diff", "c_ratio_sum", "s_ratio_diff",
             "c_ra", "c_rb", "s_ra", "s_rb", "abs_s", "abs_ratio_diff",
             "c_squared", "s_squared", "c_via_raw")
    if T == 0:
        return base | {name: None for name in names}
    c, s, plus, diff = D / T, W / T, a / b + b / a, a / b - b / a
    return base | {"c": c, "s": s, "ratio_sum": plus, "ratio_diff": diff,
                   "c_ratio_sum": c * plus, "s_ratio_diff": s * diff,
                   "c_ra": c * a, "c_rb": c * b, "s_ra": s * a, "s_rb": s * b,
                   "abs_s": abs(s), "abs_ratio_diff": abs(diff), "c_squared": c * c,
                   "s_squared": s * s, "c_via_raw": D / (a * b)}


def oracle(pair):
    """Independent synthetic response law, expressed via input parameters rather than measured features."""
    a, b, t = pair.ra, pair.rb, pair.relative
    require(a > 0 and b > 0, "coefficient oracle requires positive radii")
    c = (1 - t**2) / (1 + t**2)
    s = (2 * t) / (1 + t**2)
    return (Q(3, 2), (a + b) / 2, c, s, (a / b - b / a) / 2,
            a * b * c, a * b * s, c * (a / b + b / a), s * (a / b - b / a),
            (a + b) * c + (a - b) * s, 1 / (2 + c**2 + (a / b)**2))


def response(pair, probe, nonlinear=False):
    require(len(probe) == len(CHANNELS), "probe arity")
    b = pair.ra - pair.rb + (1 - pair.relative**2) / (1 + pair.relative**2)
    y = b + sum(v * h for v, h in zip(oracle(pair), probe, strict=True))
    return y + probe[0]**3 if nonlinear else y


def observe(pair, h, nonlinear=False):
    require(h != 0, "zero probe step")
    output = []
    for i in range(len(CHANNELS)):
        plus = tuple(h if j == i else Q(0) for j in range(len(CHANNELS)))
        minus = tuple(-v for v in plus)
        yp, ym = response(pair, plus, nonlinear), response(pair, minus, nonlinear)
        output.append({"plus": yp, "minus": ym, "coefficient": (yp - ym) / (2 * h)})
    return output


def coefficient_vector(observations):
    return tuple(row["coefficient"] for row in observations)


def recover(pair):
    first = observe(pair, Q(1, 2))
    repeat = observe(pair, Q(1, 7))
    vector = coefficient_vector(first)
    require(vector == coefficient_vector(repeat), "probe-step invariance failed")
    require(vector == oracle(pair), "independent probe extraction differs from synthetic truth")
    return vector, first, repeat


def grid(spec):
    return [Pair(Q(a), Q(b), Q(t), Q(spec["global_t"])) for a, b, t in
            itertools.product(spec["ra"], spec["rb"], spec["relative_t"])]


def checked_rows(matrix):
    """Copy a rectangular exact matrix before elimination."""
    rows = [list(row) for row in matrix]
    require(bool(rows) and bool(rows[0]), "empty matrix")
    require(all(len(row) == len(rows[0]) for row in rows), "ragged matrix")
    return rows


def eliminate(A, targets):
    """Reduce all target columns with the same row operations; pivot only in feature columns."""
    n = len(A[0])
    k = len(targets[0])
    require(len(A) == len(targets), "target row mismatch")
    require(all(len(row) == n for row in A) and all(len(row) == k for row in targets), "ragged input")
    augmented = checked_rows([list(a) + list(y) for a, y in zip(A, targets, strict=True)])
    pivots = []
    rank = 0
    for column in range(n):
        matching = next((i for i in range(rank, len(augmented)) if augmented[i][column] != 0), None)
        if matching is None:
            continue
        augmented[rank], augmented[matching] = augmented[matching], augmented[rank]
        scale = augmented[rank][column]
        augmented[rank] = [v / scale for v in augmented[rank]]
        for i, row in enumerate(augmented):
            if i == rank or row[column] == 0:
                continue
            multiple = row[column]
            augmented[i] = [v - multiple * r for v, r in zip(row, augmented[rank], strict=True)]
        pivots.append(column)
        rank += 1
    free = [i for i in range(n) if i not in pivots]
    nullspace = []
    for j in free:
        vector = [Q(0)] * n
        vector[j] = Q(1)
        for i, column in enumerate(pivots):
            vector[column] = -augmented[i][j]
        nullspace.append(vector)
    models = []
    for j in range(k):
        inconsistency = next((row[n + j] for row in augmented[rank:] if row[n + j] != 0), None)
        if inconsistency is not None:
            models.append({"standing": "inconsistent", "rref_witness": inconsistency})
        else:
            vector = [Q(0)] * n
            for i, column in enumerate(pivots):
                vector[column] = augmented[i][n + j]
            models.append({"standing": "exact_unique_on_basis" if not free else "exact_nonunique_on_basis",
                           "solution": vector})
    return {"rank": rank, "pivots": pivots, "free": free, "nullspace": nullspace, "models": models}


def matrix(rows, names):
    result = [[row[name] for name in names] for row in rows]
    require(all(isinstance(v, Q) for row in result for v in row), "undefined feature in admitted grid")
    return result


def dot(row, coefficients):
    return sum(a * b for a, b in zip(row, coefficients, strict=True))


def error_record(predicted, observed):
    errors = [p - o for p, o in zip(predicted, observed, strict=True)]
    return {"signed_errors": errors, "nonzero_count": sum(v != 0 for v in errors),
            "max_abs": max(map(abs, errors), default=Q(0))}


def family_search(names, discovered, discovery_values, validation, validation_values):
    A, V = matrix(discovered, names), matrix(validation, names)
    solved = eliminate(A, discovery_values)
    results = []
    for j, model in enumerate(solved["models"]):
        if model["standing"] == "inconsistent":
            results.append(model)
            continue
        solution = model["solution"]
        train = [dot(row, solution) for row in A]
        train_errors = error_record(train, [v[j] for v in discovery_values])
        require(train_errors["nonzero_count"] == 0, "reported exact solution failed discovery")
        test = [dot(row, solution) for row in V]
        test_errors = error_record(test, [v[j] for v in validation_values])
        results.append(model | {"nonzero_terms": {name: value for name, value in zip(names, solution, strict=True) if value},
                                "discovery_nonzero_errors": train_errors["nonzero_count"],
                                "validation": test_errors | {"predicted": test}})
    require(all(dot(row, v) == 0 for row in A for v in solved["nullspace"]), "claimed discovery kernel has nonzero residual")
    return {k: v for k, v in solved.items() if k != "models"} | {"features": names, "channels": dict(zip(CHANNELS, results, strict=True))}


def candidate_families(protocol):
    result = []
    baseline = {}
    for family in protocol["candidate_families"] + protocol["negative_families"]:
        names = family["features"] if "features" in family else baseline[family["extends"]] + family["append"]
        require(len(set(names)) == len(names), "duplicate feature name")
        result.append((family["id"], names))
        baseline[family["id"]] = names
    return result


def grid_observations(points):
    readouts = []
    for pair in points:
        vector, first, repeat = recover(pair)
        readouts.append({"geometry": pair.record(), "coefficient_vector": vector,
                         "probe_h_1_2": first, "probe_h_1_7": repeat})
    return readouts


def choose_discovery_models(families, protocol):
    selected = {}
    for j in CHANNELS:
        for family in protocol["candidate_families"]:
            name = family["id"]
            model = families[name]["channels"][j]
            if model["standing"] != "inconsistent":
                selected[j] = {"family": name, "standing": model["standing"], "nonzero_terms": model["nonzero_terms"],
                               "validation_nonzero_errors": model["validation"]["nonzero_count"],
                               "validation_max_abs_error": model["validation"]["max_abs"]}
                break
        else:
            selected[j] = {"standing": "outside_all_searched_candidate_families"}
    return selected


def alias_control(families, discovered, discovery_values, validation, validation_values):
    alias = families["discovery_alias"]
    names = alias["features"]
    base = alias["channels"]["K03"]["solution"]
    alias_index = names.index("grid_null")
    altered = list(base)
    altered[alias_index] += 1
    train, test = matrix(discovered, names), matrix(validation, names)
    base_train, altered_train = [dot(row, base) for row in train], [dot(row, altered) for row in train]
    base_test, altered_test = [dot(row, base) for row in test], [dot(row, altered) for row in test]
    training_identical = base_train == altered_train == [v[2] for v in discovery_values]
    require(training_identical and base_test != altered_test, "discovery-alias witness failed")
    return {"channel": "K03", "base_terms": dict(zip(names, base, strict=True)),
            "altered_terms": dict(zip(names, altered, strict=True)), "training_identical": training_identical,
            "heldout_truth": [v[2] for v in validation_values], "base_heldout": base_test,
            "altered_heldout": altered_test, "altered_heldout_errors": error_record(altered_test, [v[2] for v in validation_values])}


def redundancy_control(discovered, validation):
    points = discovered + validation
    require(all(row["c_squared"] + row["s_squared"] == 1 for row in points), "unit identity failed")
    require(all(row["c_via_raw"] == row["c"] for row in points), "duplicate coordinate identity failed")
    return {"algebraic_identities": ["c^2+s^2=1", "c_via_raw=c"],
            "exact_checks": len(points), "standing": "globally_equivalent_on_positive_radius_geometry"}


def varied_pairs(base):
    a, b, t, g = base.ra, base.rb, base.relative, base.global_angle
    require(1 - g * t != 0, "swap orientation parameter undefined")
    return {"base": base, "common_scale_2": Pair(2*a, 2*b, t, g),
            "common_scale_3": Pair(3*a, 3*b, t, g), "radius_a_only_2": Pair(2*a, b, t, g),
            "swap": Pair(b, a, -t, (g+t)/(1-g*t)), "reflection": Pair(a, b, -t, -g),
            "rotation": Pair(a, b, t, Q(2, 3)), "same_direction": Pair(a, b, Q(0), g),
            "opposed_sign": Pair(a, b, -t, g)}


def trajectory(protocol):
    spec = protocol["trajectory"]
    raw = spec["base"]
    base = Pair(Q(raw["ra"]), Q(raw["rb"]), Q(raw["relative_t"]), Q(raw["global_t"]))
    variants = varied_pairs(base)
    require(list(variants) == spec["variations"], "trajectory variation order differs")
    initial = recover(base)[0]
    records = {}
    for name, pair in variants.items():
        vector = recover(pair)[0]
        records[name] = {"geometry": pair.record(), "feature_values": features(pair),
                         "coefficients": dict(zip(CHANNELS, vector, strict=True)),
                         "signed_changes_from_base": dict(zip(CHANNELS, [v-o for v, o in zip(vector, initial, strict=True)], strict=True)),
                         "ratios_to_base": dict(zip(CHANNELS, [quotient(v, o) for v, o in zip(vector, initial, strict=True)], strict=True)),
                         "inverse_coefficients": dict(zip(CHANNELS, [quotient(Q(1), v) for v in vector], strict=True)),
                         "all_ordered_ratios": {i: {j: quotient(vector[k], vector[l]) for l, j in enumerate(CHANNELS)}
                                                for k, i in enumerate(CHANNELS)}}
    for scale in (2, 3):
        observed = records[f"common_scale_{scale}"]["coefficients"]
        expected = {channel: initial[j] * scale**spec["common_scale_degrees"][channel] for j, channel in enumerate(CHANNELS)}
        require(observed == expected, "common scale degree mismatch")
    require(records["rotation"]["coefficients"] == records["base"]["coefficients"], "global rotation invariance failed")
    a, b = base.endpoints()
    require(variants["swap"].endpoints() == (b, a), "true endpoint swap failed")
    f0, fs, fr = features(base), features(variants["swap"]), features(variants["reflection"])
    require(fs["s"] == -f0["s"] == fr["s"] and fs["c"] == f0["c"] == fr["c"], "oriented relation reversal failed")
    zero = Pair(Q(0), base.rb, base.relative, base.global_angle)
    fz = features(zero)
    require(fz["raw_dot"] == 0 and fz["raw_wedge"] == 0 and fz["c"] is None and fz["s"] is None, "zero boundary collapsed")
    return {"variations": records, "scale_degrees_verified": spec["common_scale_degrees"],
            "zero_boundary": {"geometry": zero.record(), "raw_dot": fz["raw_dot"], "raw_wedge": fz["raw_wedge"],
                              "normalized_direction": {"standing": "undefined", "reason": "zero radius"},
                              "two_radius_ratios": {"standing": "undefined", "reason": "zero radius"},
                              "coefficient_vector": {"standing": "undefined", "reason": "oracle requires positive radii"},
                              "inverse_of_zero": quotient(Q(1), Q(0))}}


def probe_controls(pair):
    truth = oracle(pair)
    changed = (truth[0]+1, truth[1]-1, *truth[2:])
    require(changed != truth and sum(changed) == sum(truth), "aggregate-null control failed")
    estimates = [coefficient_vector(observe(pair, h, nonlinear=True)) for h in (Q(1,2), Q(1,7))]
    require(estimates[0][0] - truth[0] == Q(1,4) and estimates[1][0] - truth[0] == Q(1,49), "nonlinear probe control failed")
    require(estimates[0][1:] == truth[1:] == estimates[1][1:], "nonlinear probe leaked onto other channels")
    return {"independent_probe_rank": len(CHANNELS), "one_all_ones_direction_rank": 1,
            "null_alternative": {"first_vector": truth, "other_vector": changed, "same_aggregate": sum(truth),
                                 "standing": "not_identified_by_aggregate_probe"},
            "nonlinear_response": {"linear_reference": truth, "h_1_2_estimate": estimates[0],
                                   "h_1_7_estimate": estimates[1], "standing": "linear_probe_step_invariance_falsified"}}


def experiment(protocol_path=PROTOCOL):
    protocol = json.loads(protocol_path.read_bytes())
    require(protocol["schema"] == "edcm.synthetic-coefficient-function-search/1", "wrong protocol schema")
    D, V = grid(protocol["discovery_grid"]), grid(protocol["validation_grid"])
    require(not set(D) & set(V), "discovery and validation overlap")
    disc_records, valid_records = grid_observations(D), grid_observations(V)
    Df, Vf = [features(p) for p in D], [features(p) for p in V]
    Dt = [r["coefficient_vector"] for r in disc_records]
    Vt = [r["coefficient_vector"] for r in valid_records]
    families = {name: family_search(names, Df, Dt, Vf, Vt) for name, names in candidate_families(protocol)}
    report = {"schema": "edcm.synthetic-coefficient-function-search-report/1", "standing": protocol["standing"],
              "protocol_sha256": sha256(protocol_path.read_bytes()).hexdigest(), "instrument_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
              "channels": list(CHANNELS), "discovery_points": len(D), "validation_points": len(V),
              "raw_discovery_readouts": disc_records, "raw_validation_readouts": valid_records,
              "families": families, "first_exact_discovery_representatives": choose_discovery_models(families, protocol),
              "finite_discovery_alias_control": alias_control(families, Df, Dt, Vf, Vt),
              "algebraic_redundancy_control": redundancy_control(Df, Vf),
              "controlled_trajectory": trajectory(protocol), "measurement_probe_controls": probe_controls(D[0]),
              "hmmm": protocol["hmmm"], "canon_selection": None}
    serialized = exact(report)
    serialized["receipt_sha256"] = digest(serialized)
    return serialized


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output", type=Path)
    mode.add_argument("--verify", type=Path)
    args = parser.parse_args()
    if args.output is not None and (args.output.exists() or args.output.is_symlink()):
        raise FileExistsError(args.output)
    result = canonical(experiment()) + b"\n"
    if args.output is not None:
        with args.output.open("xb") as target:
            target.write(result)
    else:
        require(args.verify.read_bytes() == result, "independent coefficient law-search replay differs")


if __name__ == "__main__":
    main()

# ratios: loc_comments=323:46 imports_exports=8:30 calls_definitions=137:32

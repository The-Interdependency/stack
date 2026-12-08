# ratios: loc_comments=453:49 imports_exports=15:25 calls_definitions=178:28
"""Frozen numerical coefficient audit of released EDCM native origin fields.

From Stack with exact research/edcm producers:
  OPENBLAS_NUM_THREADS=1 python -m research.edcm.origin_coefficients --output /tmp/origins.json
  OPENBLAS_NUM_THREADS=1 python -m research.edcm.origin_coefficients --verify /tmp/origins.json
"""
# === MODULE_BUILD ===
# id: stack_edcm_origin_coefficients
#   module_name: origin_coefficients
#   module_kind: instrument
#   summary: tests finite signed, normalized, dual and regularized coordinate operators against native origin fields and controlled transformations
#   owner: The-Interdependency/stack
#   public_surface: Basis, field_vector, evaluate, run, summarize, main
#   internal_surface: basis rank and nullspace, typed ratios, complete residuals, native local scaling, worst-direction perturbations
#   auth_boundary: none
#   storage_boundary: exclusive scratch receipt / summary files
#   network_boundary: none
#   user_data_boundary: synthetic frozen source fixtures only
#   admin_only: false
#   tests: research/edcm/tests/test_origin_coefficients.py
#   rollout: Stack-local numerical research only
#   rollback: retire operator candidate preserving receipt and original producer locks
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: edcm_coefficient_basis_identity
#   given: verified released native origin records and one declared view
#   then: matrix aligns all eleven columns to exact addressed support and rank/conditioning/nonuniqueness remain inspectable
#   class: correctness
# id: edcm_coefficient_typed_inverse
#   given: an eleven-coefficient readout including zeros or an unavailable normalized field
#   then: undefined ratios and reciprocals retain typed absence; no silent neutral value
#   class: correctness
# id: edcm_coefficient_reconstruction
#   given: a finite native or mathematical control field and declared coefficient operator
#   then: signed coefficients, basis units and complete reconstruction residual including off-support energy are reported
#   class: correctness
# id: edcm_coefficient_transformations
#   given: frozen uniform coordinate scales, shared orientation and separately reconstructed native local radii
#   then: each proposed invariant is evaluated at its declared grain without converting geometric distinction to semantic metric
#   class: correctness
# id: edcm_coefficient_provenance
#   given: protocol-bound producer, runtime, source identity and explicit output paths
#   then: complete canonical receipt replays independently and existing files remain untouched
#   class: provenance
# === END CONTRACTS ===
from __future__ import annotations
import argparse
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
from importlib import metadata
import json
import math
import os
from pathlib import Path
import platform
import re
import subprocess

import numpy as np
from research.edcm import epicycle_projection as e

PROTOCOL = Path(__file__).with_name("ORIGIN_COEFFICIENT_PROTOCOL.json")
PROTOCOL_BYTES = PROTOCOL.read_bytes()
p = json.loads(PROTOCOL_BYTES)
NUM = p["numeric"]
ATOL = NUM["absolute_tolerance"]
RTOL = NUM["relative_tolerance"]
AXES = tuple(p["axis_order"])
OPS = tuple(p["operators"])
OP_BY_ID = {op["id"]: op for op in OPS}


def close(a, b):
    return bool(np.allclose(a, b, atol=ATOL, rtol=RTOL))


def norm(x):
    return float(np.linalg.norm(x))


def array(z):
    return np.asarray(z, dtype=np.float64)


def field_vector(field, support):
    """Zero-extend addressed observations numerically, retain structural absence."""
    values = array([v for key in support
                    for z in [field[key].value if key in field else 0j]
                    for v in (z.real, z.imag)])
    keys = set(support)
    outside = math.sqrt(math.fsum(abs(entry.value)**2 for key, entry in field.items() if key not in keys))
    return values, outside, {"basis_addresses": len(support), "present": sum(k in field for k in keys),
                             "outside_addresses": sum(k not in keys for k in field)}


@dataclass
class Basis:
    support: tuple
    A: np.ndarray
    B: np.ndarray
    column_norms: np.ndarray
    rank: int
    singular: np.ndarray
    U: np.ndarray
    V: np.ndarray
    raw_rank: int
    raw_singular: np.ndarray
    linear: dict

    @classmethod
    def from_fields(cls, fields):
        support = tuple(sorted(set().union(*(field.keys() for field in fields))))
        matrix = np.column_stack([field_vector(field, support)[0] for field in fields])
        return cls.from_matrix(support, matrix)

    @classmethod
    def from_matrix(cls, support, matrix):
        require = e.require
        require(support and len(support)==len(set(support)), "invalid coefficient support")
        matrix = array(matrix)
        require(matrix.shape == (2 * len(support), len(AXES)), "invalid native origin matrix shape")
        require(np.all(np.isfinite(matrix)), "nonfinite origin matrix")
        norms = np.linalg.norm(matrix, axis=0)
        require(np.all(norms > 0), "zero native origin column")
        unit = matrix / norms
        U, s, Vt = np.linalg.svd(unit, full_matrices=True)
        raw_s = np.linalg.svd(matrix, compute_uv=False)
        rank = int(np.sum(s > s[0] * NUM["rcond"]))
        raw_rank = int(np.sum(raw_s > raw_s[0] * NUM["rcond"]))
        V = Vt.T
        left, right = U[:, :len(s)], V[:, :len(s)]
        def filtered(gain):
            return (right * gain) @ left.T
        cutoff = lambda r: np.divide(1, s, out=np.zeros_like(s), where=s > s[0]*r)
        operators = {
            "direct_signed": unit.T,
            "direct_cosine": unit.T,
            "dual_signed": filtered(cutoff(NUM["rcond"])),
            "dual_raw": np.linalg.pinv(matrix, rcond=NUM["rcond"]),
            "dual_relative": filtered(cutoff(NUM["rcond"])),
            "ridge_1e-6": filtered(s/(s*s+OP_BY_ID["ridge_1e-6"]["lambda"])),
            "ridge_1e-3": filtered(s/(s*s+OP_BY_ID["ridge_1e-3"]["lambda"])),
            "truncated_1e-3": filtered(cutoff(OP_BY_ID["truncated_1e-3"]["rcond"])),
        }
        require(set(operators)==set(OP_BY_ID), "coefficient operator protocol differs")
        return cls(support, matrix, unit, norms, rank, s, U, V, raw_rank, raw_s, operators)

    def record(self):
        gram = self.B.T @ self.B
        offdiag = gram - np.eye(len(AXES))
        return {"addresses": [[list(path), role] for path, role in self.support],
                "raw_columns": self.A.T.tolist(), "unit_columns": self.B.T.tolist(),
                "column_norms": self.column_norms.tolist(), "unit_gram": gram.tolist(),
                "maximum_absolute_off_diagonal": float(np.max(np.abs(offdiag))),
                "rank": self.rank, "nullity": len(AXES)-self.rank,
                "unit_singular_values": self.singular.tolist(),
                "raw_singular_values": self.raw_singular.tolist(), "raw_rank": self.raw_rank,
                "condition_full_column": float(self.singular[0]/self.singular[-1])
                if self.rank == len(AXES) else None,
                "condition_full_column_status": "NUMERIC" if self.rank == len(AXES) else "NA_RANK_DEFICIENT",
                "condition_retained": float(self.singular[0]/self.singular[self.rank-1]),
                "rank_sweep": [{"rcond": r,
                                "unit": int(np.sum(self.singular > self.singular[0]*r)),
                                "raw": int(np.sum(self.raw_singular > self.raw_singular[0]*r))}
                               for r in NUM["rank_sweep"]]}


def typed_ratios(c):
    if c is None:
        return {"inverse": [None]*len(AXES), "ratio_matrix": [[None]*len(AXES) for _ in AXES],
                "denominator_status": ["NA_COEFFICIENT"]*len(AXES), "threshold": None}
    c = array(c)
    e.require(c.shape==(len(AXES),) and np.all(np.isfinite(c)), "invalid coefficient vector")
    threshold = NUM["ratio_denominator_tolerance"] * max(1, float(np.max(np.abs(c))))
    defined = np.abs(c) > threshold
    return {"inverse": [float(1/v) if ok else None for v, ok in zip(c, defined)],
            "ratio_matrix": [[float(n/d) if ok else None for d,ok in zip(c,defined)] for n in c],
            "denominator_status": ["NUMERIC" if ok else "NA_ZERO_OR_NEAR_ZERO" for ok in defined],
            "threshold": threshold}


def evaluate(basis, x, outside, spec, ratios=True):
    """One finite operator; complete residual includes observation outside basis support."""
    x = array(x)
    e.require(x.shape==(2*len(basis.support),) and np.all(np.isfinite(x)), "invalid observation field")
    e.require(math.isfinite(outside) and outside>=0, "invalid off-support norm")
    name = spec["id"]
    e.require(OP_BY_ID.get(name)==spec,"coefficient operator differs from protocol")
    normalized = spec["target"] == "unit_full_x"
    full_norm = math.hypot(norm(x), outside)
    native_columns = basis.A if spec["basis"] == "A" else basis.B
    rank = basis.raw_rank if spec["basis"] == "A" else basis.rank
    defined = not normalized or full_norm > 0
    divisor = full_norm if normalized and defined else 1
    c = basis.linear[name] @ x / divisor if defined else None
    result = {"coefficient_status": "NUMERIC" if defined else "NA_ZERO_FULL_NORM",
              "coefficients": c.tolist() if defined else [None]*len(AXES),
              "coefficient_basis": spec["basis"], "target": spec["target"],
              "rank": rank,
              "unpenalized_coordinate_uniqueness": "UNIQUE_LEAST_SQUARES" if rank == len(AXES)
              else "NA_RANK_DEFICIENT",
              "operator_standing": spec["identification"],
              "full_target_norm": full_norm / divisor if defined else None}
    if defined:
        recon = native_columns @ c
        target = x / divisor
        support_residual = norm(target - recon)
        off_support = outside / divisor
        complete = math.hypot(support_residual, off_support)
        result.update({"support_residual": support_residual, "out_of_support_residual": off_support,
                       "full_residual": complete, "reconstruction_norm": norm(recon),
                       "relative_residual": complete/(full_norm/divisor) if full_norm else None,
                       "relative_residual_status": "NUMERIC" if full_norm else "NA_ZERO_FULL_NORM"})
    else:
        result.update({key: None for key in ("support_residual","out_of_support_residual","full_residual",
                                             "reconstruction_norm","relative_residual")})
        result["relative_residual_status"] = "NA_ZERO_FULL_NORM"
    if ratios:
        result["ratios"] = typed_ratios(c)
    e.require(c is None or np.all(np.isfinite(c)), "nonfinite coefficient")
    return result


def operators(basis, x, outside=0, ratios=True):
    return {spec["id"]: evaluate(basis, x, outside, spec, ratios) for spec in OPS}


def c_unit(result, basis, input_norm, unnormalize=False):
    """Express any defined result in B-column units; choose raw or unit observation."""
    if result["coefficient_status"] != "NUMERIC":
        return None
    c = array(result["coefficients"])
    if result["coefficient_basis"] == "A":
        c = c * basis.column_norms
    if result["target"] == "unit_full_x":
        return c * input_norm if unnormalize else c
    return c if unnormalize else c/input_norm if input_norm > 0 else None


def field_record(basis, field):
    x, outside, support = field_vector(field, basis.support)
    return {"support": support, "addressed_values": x.tolist(), "off_support_norm": outside,
            "full_norm": math.hypot(norm(x), outside), "operators": operators(basis,x,outside)}


def native_record(name, packet, root, bases, **info):
    return {"id": name, "metadata": info, "native_packet": packet,
            "native_packet_sha256": e.digest(packet),
            "views": {view: field_record(bases[view], field)
                      for view,field in e.build_views(root).items()}}


def construct_text_round(raw):
    terms = tuple(re.findall(r"\s+|\S+", raw))
    children = tuple(e.geometry.construct_text(term, source="edcm:observation-member") for term in terms)
    obj = e.geometry.construct_sequence(children, source="edcm:observation-round")
    packet = e.geometry.closed_record(obj)
    return packet, e.validate_record(packet,expected_text=raw,expected_terms=terms,
                                     expected_source="edcm:observation-round",radius=1)


def local_scale_prediction(field, scale):
    return {key: float(scale) * coord.value if key[0] == () or
            (key[1] == "ray" and len(key[0]) == 1) else coord.value
            for key,coord in field.items()}


def native_fixtures(records, specs, bases, frozen):
    fixtures, scale_checks, reversal_checks = [], [], []
    fv = p["native_fixtures"]
    for axis in AXES:
        packet, root = records[axis]
        source = "edcm:metric-origin:" + specs[axis]["canonical_id"]
        original = native_record("origin:"+axis,packet,root,bases,axis=axis)
        fixtures.append(original)
        terms = specs[axis]["terms"]
        rev_packet, rev = e.construct_terms(terms[::-1],source)
        reversed_record = native_record("reversed:"+axis,rev_packet,rev,bases,axis=axis)
        fixtures.append(reversed_record)
        old_views, rev_views = e.build_views(root), e.build_views(rev)
        reversal_checks.append({"axis": axis,
            "exact_additive_equal": root.additive_resultant.record()==rev.additive_resultant.record(),
            "views": {view: {"exact_fields_equal": e.compare_fields(old_views[view],rev_views[view])["exact_equal"],
                             "coefficient_differences": {op["id"]: norm(array(original["views"][view]["operators"][op["id"]]["coefficients"])-
                             array(reversed_record["views"][view]["operators"][op["id"]]["coefficients"]))
                             for op in OPS}}
                      for view in bases}})
        for value in NUM["native_root_radius"]:
            scale = Fraction(value)
            scaled_packet, scaled = e.construct_terms(terms,source,radius=scale)
            scaled_record = native_record("radius:"+value+":"+axis,scaled_packet,scaled,bases,axis=axis,radius=value)
            fixtures.append(scaled_record)
            scaled_views = e.build_views(scaled)
            comparisons = {}
            for view in bases:
                expected = local_scale_prediction(old_views[view],scale)
                actual = scaled_views[view]
                e.require(actual.keys()==expected.keys(),"native scale support changed")
                local_error = norm(array([v for k in sorted(actual) for z in [actual[k].value-expected[k]]
                                          for v in (z.real,z.imag)]))
                global_error = norm(array([v for k in sorted(actual) for z in [actual[k].value-float(scale)*old_views[view][k].value]
                                           for v in (z.real,z.imag)]))
                coeff_errors = {}
                for op in OPS:
                    original_c = array(original["views"][view]["operators"][op["id"]]["coefficients"])
                    scaled_c = array(scaled_record["views"][view]["operators"][op["id"]]["coefficients"])
                    factor = 1 if op["target"]=="unit_full_x" else float(scale)
                    coeff_errors[op["id"]] = norm(scaled_c-factor*original_c)
                comparisons[view] = {"local_field_error": local_error,
                    "local_prediction_pass": close([actual[k].value for k in sorted(actual)],
                                                   [expected[k] for k in sorted(actual)]),
                    "global_field_error": global_error, "global_coefficient_errors": coeff_errors}
            scale_checks.append({"axis":axis,"radius":value,
                "exact_placement_scaling": scaled.endpoint.record()==root.endpoint.scaled(scale).record(),
                "exact_additive_scaling": scaled.additive_resultant.record()==root.additive_resultant.scaled(scale).record(),
                "views": comparisons})
    cancel = fv["cancellation"]
    packet = e.geometry.closed_record(e.geometry.construct_text(cancel["text"],source="edcm:cancellation-control"))
    root = e.validate_record(packet,expected_text=cancel["text"])
    fixtures.append(native_record(cancel["id"],packet,root,bases,exact_additive_zero=not root.additive_resultant.terms))
    for probe in fv["text_probes"]:
        packet,root = construct_text_round(probe["text"])
        fixtures.append(native_record(probe["id"],packet,root,bases))
    origins = {axis:e.build_views(records[axis][1]) for axis in AXES}
    for fixture in frozen["fixtures"]:
        if not fixture.get("same_final_round"):
            continue
        for side in ("left","right"):
            observation,_ = e.observation(fixture[side],origins,{})
            last = observation["rounds"][-1]
            for grain,raw in (("round",fixture[side][-1]),("prefix","\n".join(fixture[side]))):
                packet = last["graphs"][grain]
                root = e.validate_record(packet,expected_text=raw)
                fixtures.append(native_record("history:"+fixture["id"]+":"+side+":"+grain,packet,root,bases,
                                               fixture=fixture["id"],side=side,grain=grain))
    return fixtures,scale_checks,reversal_checks


def one_hot(basis, origin_fixtures, view):
    errors, conversions, reconstructions = {}, [], []
    for axis_index, fixture in enumerate(origin_fixtures):
        data = fixture["views"][view]
        n = data["full_norm"]
        eye = np.eye(len(AXES))[axis_index]
        errors[fixture["id"]] = {op["id"]: norm(c_unit(data["operators"][op["id"]],basis,n)-eye) for op in OPS}
        unit_c = c_unit(data["operators"]["dual_signed"],basis,n,unnormalize=True)
        raw_c = c_unit(data["operators"]["dual_raw"],basis,n,unnormalize=True)
        conversions.append(norm(unit_c-raw_c))
        reconstructions.append(norm(basis.B @ (unit_c-raw_c)))
    return {"unit_coordinate_errors": errors,
            "maximum_errors": {op["id"]:max(row[op["id"]] for row in errors.values()) for op in OPS},
            "maximum_dual_unit_conversion_error":max(conversions),
            "maximum_dual_projection_difference":max(reconstructions)}


def dual_native_equivalence(basis, fixtures, view):
    """Projection equality is weaker than coefficient equality in deficient views."""
    comparisons = []
    for fixture in fixtures:
        data = fixture["views"][view]
        n = data["full_norm"]
        unit = c_unit(data["operators"]["dual_signed"],basis,n,unnormalize=True)
        raw = c_unit(data["operators"]["dual_raw"],basis,n,unnormalize=True)
        recon_unit, recon_raw = basis.B @ unit, basis.B @ raw
        comparisons.append({
            "id":fixture["id"],
            "unit_coefficient_difference":norm(unit-raw),
            "projection_difference":norm(recon_unit-recon_raw),
            "unit_coefficients_equal":close(unit,raw),
            "projections_equal":close(recon_unit,recon_raw),
        })
    return {
        "fixtures":comparisons,
        "all_projections_equal":all(r["projections_equal"] for r in comparisons),
        "all_unit_coefficients_equal":all(r["unit_coefficients_equal"] for r in comparisons),
        "maximum_projection_difference":max(r["projection_difference"] for r in comparisons),
        "maximum_unit_coefficient_difference":max(r["unit_coefficient_difference"] for r in comparisons),
    }


def common_rotation(matrix, theta):
    x,y = matrix[0::2].copy(),matrix[1::2].copy()
    result = matrix.copy()
    result[0::2] = math.cos(theta)*x-math.sin(theta)*y
    result[1::2] = math.sin(theta)*x+math.cos(theta)*y
    return result


def mathematical_controls(basis):
    mix = array(p["synthetic_fixtures"]["mixed_signed_coefficients"])
    x = basis.B @ mix
    mixed = operators(basis,x)
    recovered = {name: norm(c_unit(result,basis,norm(x),unnormalize=True)-mix) for name,result in mixed.items()}
    z = basis.V[:,-1] if basis.rank < len(AXES) else None
    null_record = None if z is None else {"nonzero_coefficient_difference":z.tolist(),
        "difference_norm":norm(z),"reconstruction_difference":norm(basis.B@z),
        "same_observation":close(basis.B@(mix+z),x)}
    scale_results, rotate_errors = [], []
    theta = math.tau*float(Fraction(NUM["common_rotation_turn"]))
    rotated_basis = Basis.from_matrix(basis.support,common_rotation(basis.A,theta))
    for label, control in [("mix",x)]+[(axis,basis.A[:,i]) for i,axis in enumerate(AXES)]:
        original = operators(basis,control,ratios=False)
        oriented = operators(rotated_basis,common_rotation(control,theta),ratios=False)
        rotate_errors.append({"id":label,"errors":{op["id"]:norm(array(original[op["id"]]["coefficients"])-array(oriented[op["id"]]["coefficients"]))
                                                   for op in OPS},
                              "pass":all(close(original[op["id"]]["coefficients"],oriented[op["id"]]["coefficients"]) for op in OPS)})
        for factor in NUM["uniform_coordinate_scale"]:
            scaled = operators(basis,factor*control,ratios=False)
            expected = {op["id"]:array(original[op["id"]]["coefficients"])*(math.copysign(1,factor)
                        if op["target"]=="unit_full_x" else factor) for op in OPS}
            scale_results.append({"id":label,"factor":factor,
                "errors":{op["id"]:norm(array(scaled[op["id"]]["coefficients"])-expected[op["id"]]) for op in OPS},
                "pass":all(close(scaled[op["id"]]["coefficients"],expected[op["id"]]) for op in OPS)})
    truth = basis.V[:,0]
    baseline = basis.B@truth
    b_results = operators(basis,baseline)
    pert = []
    condition = float(basis.singular[0]/basis.singular[basis.rank-1])
    for epsilon in NUM["perturbation_epsilons"]:
        changed = baseline+epsilon*norm(baseline)*basis.U[:,basis.rank-1]
        results = operators(basis,changed)
        deltas = {}
        for name,result in results.items():
            c0 = c_unit(b_results[name],basis,norm(baseline),unnormalize=True)
            c1 = c_unit(result,basis,norm(changed),unnormalize=True)
            deltas[name] = {"coefficient_change":norm(c1-c0),"error_from_truth":norm(c1-truth),
                            "relative_amplification":norm(c1-c0)/norm(truth)/epsilon}
        predicted = epsilon*condition
        measured = deltas["dual_signed"]["coefficient_change"]/norm(truth)
        pert.append({"epsilon":epsilon,"signal_relative_delta":norm(changed-baseline)/norm(baseline),
            "expected_dual_relative_change":predicted,"measured_dual_relative_change":measured,
            "prediction_pass": bool(math.isclose(measured,predicted,abs_tol=1e-8,rel_tol=1e-5)) if epsilon>=1e-10 else None,
            "operator_changes":deltas,"operators":results})
    return {"mixed_signed_truth":mix.tolist(),"mixed_operators":mixed,"mixed_errors_from_truth":recovered,
            "null_witness":null_record,"uniform_scaling":scale_results,"common_rotation":rotate_errors,
            "perturbation":{"truth":truth.tolist(),"baseline_operators":b_results,"rows":pert}}


def hypotheses(view, basis, identification, equivalence, controls, scale_checks, reversals):
    n = len(AXES)
    null = controls["null_witness"]
    error = identification["maximum_errors"]
    full = basis.rank == n
    check = lambda b: "SURVIVED" if b else "FALSIFIED"
    return {
        "arbitrary_eleven_coordinate_uniqueness": check(full and error["dual_signed"] <= RTOL),
        "nullspace_nonuniqueness": "NOT_APPLICABLE_FULL_RANK" if full else check(
            null["same_observation"] and null["difference_norm"] > 0.99),
        "direct_identifies_one_hot_coordinates": check(error["direct_signed"] <= RTOL),
        "dual_reconstructed_projection_equivalence": check(identification["maximum_dual_projection_difference"] <= RTOL and equivalence["all_projections_equal"]),
        "dual_unit_conversion_equivalence": check(identification["maximum_dual_unit_conversion_error"] <= RTOL and equivalence["all_unit_coefficients_equal"]) if full and basis.raw_rank == n else "NA_RANK_DEFICIENT",
        "uniform_coordinate_scale_covariance": check(all(x["pass"] for x in controls["uniform_scaling"])),
        "common_frame_rotation_invariance": check(all(x["pass"] for x in controls["common_rotation"])),
        "native_root_local_scale_prediction": check(all(x["exact_placement_scaling"] and x["exact_additive_scaling"]
                        and x["views"][view]["local_prediction_pass"] for x in scale_checks)),
        "native_reversal_additive_invariance": check(all(x["exact_additive_equal"] and
            x["views"][view]["exact_fields_equal"] and max(x["views"][view]["coefficient_differences"].values()) <= ATOL for x in reversals))
            if view=="additive" else "NOT_ASSERTED",
        "retained_dual_perturbation_prediction": check(all(x["prediction_pass"] is not False for x in controls["perturbation"]["rows"])),
        "semantic_metric_validity":"UNRESOLVED"
    }


def run():
    e.require(tuple(e.AXES)==AXES and tuple(e.VIEWS)==tuple(p["views"]), "axis/view drift")
    runtime = {"python":platform.python_version(),"numpy":np.__version__,"mpmath":metadata.version("mpmath"),
               "platform":platform.system(),"machine":platform.machine(),"openblas_num_threads":os.environ.get("OPENBLAS_NUM_THREADS")}
    e.require(runtime==p["runtime"],"numeric runtime differs")
    evidence, frozen, specs, records, fields = e.prepared_origins()
    identity = evidence["identity"]
    expected = p["identity"]
    e.require(identity["instrument_sha256"]==expected["epicycle_instrument_sha256"] and
            identity["protocol_sha256"]==expected["epicycle_protocol_sha256"] and
            identity["work_graph_sha256"]==expected["producer_work_graph_sha256"],"historical input drift")
    for name in ("edcm","ucns","uchc"):
        e.require(identity["producers"][name]["commit"]==expected[name+"_source_commit" if name=="uchc" else name+"_commit"],"producer commit drift")
    e.require(identity["producers"]["uchc"]["version"]==expected["uchc_version"] and
              identity["producers"]["uchc"]["wheel_sha256"]==expected["uchc_wheel_sha256"],"wheel drift")
    bases = {view: Basis.from_fields([fields[axis][view] for axis in AXES]) for view in e.VIEWS}
    fixtures, scale, reversals = native_fixtures(records,specs,bases,frozen)
    originals = [item for item in fixtures if item["id"].startswith("origin:")]
    result = {}
    for view,basis in bases.items():
        identification = one_hot(basis,originals,view)
        equivalence = dual_native_equivalence(basis,fixtures,view)
        controls = mathematical_controls(basis)
        result[view] = {"matrix":basis.record(),"one_hot":identification,"native_dual_equivalence":equivalence,
                        "mathematical_controls":controls,
                        "hypotheses":hypotheses(view,basis,identification,equivalence,controls,scale,reversals)}
    view_equivalence = {item["id"]:{view:c_unit(item["views"][view]["operators"]["dual_relative"],bases[view],item["views"][view]["full_norm"]).tolist()
                                  for view in e.VIEWS} for item in originals}
    report = {"schema":"edcm.origin-coefficient-receipt/1", "standing":p["standing"],
              "protocol_sha256":sha256(PROTOCOL_BYTES).hexdigest(),"instrument_sha256":sha256(Path(__file__).read_bytes()).hexdigest(),
              "producer_identity":identity,"runtime":runtime,"axis_order":list(AXES),"operators":p["operators"],
              "native_fixtures":fixtures,"native_scale_controls":scale,"native_reversal_controls":reversals,
              "views":result,"cross_view_unit_dual_coefficients":view_equivalence,"hmmm":p["hmmm"],"canon_selection":None}
    return report | {"receipt_sha256":e.digest(report)}


def summarize(report):
    data = {"schema":"edcm.origin-coefficient-summary/1","receipt_sha256":report["receipt_sha256"],
            "fixture_count":len(report["native_fixtures"]),"views":{},"hmmm":report["hmmm"]}
    for view,x in report["views"].items():
        controls = x["mathematical_controls"]
        data["views"][view] = {"rank":x["matrix"]["rank"],"nullity":x["matrix"]["nullity"],
            "condition_full_column":x["matrix"]["condition_full_column"],"condition_retained":x["matrix"]["condition_retained"],
            "rank_sweep":x["matrix"]["rank_sweep"],"one_hot_maximum_errors":x["one_hot"]["maximum_errors"],
            "dual_unit_conversion_error":x["one_hot"]["maximum_dual_unit_conversion_error"],
            "dual_projection_difference":x["one_hot"]["maximum_dual_projection_difference"],
            "native_dual_equivalence":{k:v for k,v in x["native_dual_equivalence"].items() if k!="fixtures"},
            "null_reconstruction_difference": None if controls["null_witness"] is None else controls["null_witness"]["reconstruction_difference"],
            "hypotheses":x["hypotheses"],"perturbations":[{"epsilon":row["epsilon"],
                "expected":row["expected_dual_relative_change"],"measured":row["measured_dual_relative_change"],
                "operator_changes":row["operator_changes"]} for row in controls["perturbation"]["rows"]]}
    return data


def output_target(path):
    """Preflight an exclusive path outside source repositories."""
    parent=path.parent.resolve(strict=True)
    probe=subprocess.run(["git","-C",str(parent),"rev-parse","--git-dir"],capture_output=True,check=False)
    e.require(probe.returncode!=0,"output must remain outside Git repositories")
    target=parent/path.name
    if target.exists() or target.is_symlink():
        raise FileExistsError("output already exists: "+str(target))
    return target


def output_targets(*paths):
    targets=[output_target(path) for path in paths if path is not None]
    e.require(len(set(targets))==len(targets),"duplicate output paths")
    return targets


def fresh_output(path,data):
    with output_target(path).open("xb") as f:
        f.write(data)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    target=parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--output",type=Path)
    target.add_argument("--verify",type=Path)
    parser.add_argument("--summary",type=Path)
    args=parser.parse_args()
    output_targets(args.output,args.summary)
    report=run()
    data=e.canonical(report)+b"\n"
    if args.output:
        fresh_output(args.output,data)
    else:
        e.require(args.verify.read_bytes()==data,"independent coefficient receipt differs")
    if args.summary:
        fresh_output(args.summary,e.canonical(summarize(report))+b"\n")


if __name__=="__main__":
    main()

# ratios: loc_comments=453:49 imports_exports=15:25 calls_definitions=178:28

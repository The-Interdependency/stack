"""Compare predefined representations on held-out element chains."""
import argparse
import hashlib
import io
import json
import platform
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import ExtraTreesClassifier, ExtraTreesRegressor

from features import feature_blocks

ROOT = Path(__file__).resolve().parent
FAMILIES = ("factors", "ordinals", "residue27", "residue360", "product")
TARGETS = {"stable": 0.005, "decay_mode": 0.010, "log10_half_life_s": 0.10}
CONTROLS = {
    "ordinals": "control_ordinals",
    "residue27": "control_residue27",
    "residue360": "control_residue360",
    "product": "control_product",
}
INPUTS = ["Z", "N", "A", "binding_kev_per_nucleon"]
TAIL = 0.05 / (2 * 36)


def held_out_elements():
    rng = np.random.default_rng(271828)
    return [int(rng.choice(np.arange(start, min(start + 4, 119))))
            for start in range(1, 119, 4)]


def classification_loss(target, labels, probabilities, y):
    """Include unit target mass even for a class unseen during fitting."""
    if target == "stable":
        index = np.flatnonzero(labels == 1)
        p = probabilities[:, index[0]] if len(index) else np.zeros(len(y))
        return (y - p) ** 2
    assigned = np.zeros(len(y))
    for i, label in enumerate(labels):
        mask = y == label
        assigned[mask] = probabilities[mask, i]
    return 1.0 + np.sum(probabilities ** 2, axis=1) - 2.0 * assigned


def fit_loss(target, x_train, y_train, x_test, y_test):
    params = dict(n_estimators=128, max_features=1.0, min_samples_leaf=3,
                  random_state=314159, n_jobs=1)
    if target == "log10_half_life_s":
        model = ExtraTreesRegressor(**params).fit(x_train, y_train)
        return np.abs(y_test - model.predict(x_test))
    model = ExtraTreesClassifier(**params).fit(x_train, y_train)
    return classification_loss(target, model.classes_, model.predict_proba(x_test), y_test)


def marginal_loss(target, y_train, y_test):
    if target == "log10_half_life_s":
        return np.abs(y_test - np.median(y_train))
    labels, counts = np.unique(y_train, return_counts=True)
    probs = np.broadcast_to(counts / len(y_train), (len(y_test), len(counts)))
    return classification_loss(target, labels, probs, y_test)


def matching_shuffle(block, training):
    shuffled = block.copy()
    for mask, seed in ((training, 57721), (~training, 57722)):
        shuffled[mask] = np.random.default_rng(seed).permutation(block[mask], axis=0)
    return shuffled


def equal_chain_losses(losses, elements):
    return np.array([losses[elements == z].mean() for z in np.unique(elements)])


def paired_interval(comparator, candidate, indices):
    deltas = comparator - candidate
    low, high = np.quantile(deltas[indices].mean(axis=1), [TAIL, 1.0 - TAIL])
    return {"gain": float(deltas.mean()), "lower": float(low), "upper": float(high)}


def verdict(physical, control, margin, n_elements, shuffled_gain):
    if n_elements < 10:
        return "UNRESOLVED"
    if physical["upper"] < margin or control["upper"] < 0:
        return "FALSIFIED"
    if physical["lower"] > margin and control["lower"] > 0 and physical["gain"] > shuffled_gain:
        return "SURVIVED"
    return "UNRESOLVED"


def endpoint(frame, target, margin):
    eligible = frame.binding_kev_per_nucleon.notna() & frame[target].notna()
    if target != "stable":
        eligible &= frame.stable.eq(0)
    cohort = frame.loc[eligible].reset_index(drop=True)
    training = ~cohort.Z.isin(held_out_elements()).to_numpy()
    y = cohort[target].to_numpy()
    z_test = cohort.Z.to_numpy()[~training]
    n_groups = len(np.unique(z_test))
    result = {
        "eligible": len(cohort), "excluded": len(frame) - len(cohort),
        "train_rows": int(training.sum()), "test_rows": int((~training).sum()),
        "train_elements": int(cohort.loc[training, "Z"].nunique()), "test_elements": n_groups,
        "minimum_gain": margin,
    }
    if training.all() or not training.any():
        return {**result, "status": "UNRESOLVED", "reason": "empty training or test cohort"}
    y_train, y_test = y[training], y[~training]
    if target != "log10_half_life_s":
        def support(values):
            keys, counts = np.unique(values, return_counts=True)
            return {str(k): int(v) for k, v in zip(keys, counts)}
        result["train_support"] = support(y_train)
        result["test_support"] = support(y_test)
    blocks = feature_blocks(cohort[INPUTS])
    physics = blocks["physics"]
    combined = np.column_stack([blocks[k] for k in FAMILIES])

    def evaluate(x, labels=y_train):
        return equal_chain_losses(fit_loss(target, x[training], labels, x[~training], y_test), z_test)

    baseline = evaluate(physics)
    shuffled_y = np.random.default_rng(161803).permutation(y_train)
    shuffled_base = evaluate(physics, shuffled_y).mean()
    shuffled_all = evaluate(np.column_stack((physics, combined)), shuffled_y).mean()
    shuffled_gain = float(shuffled_base - shuffled_all)
    result.update({
        "physics_loss": float(baseline.mean()),
        "marginal_loss": float(equal_chain_losses(marginal_loss(target, y_train, y_test), z_test).mean()),
        "shuffled_label_physics_loss": float(shuffled_base),
        "shuffled_label_all_loss": float(shuffled_all),
        "shuffled_label_gain": shuffled_gain,
    })
    indices = np.random.default_rng(141421).integers(n_groups, size=(50_000, n_groups))
    results = {}
    for family in (*FAMILIES, "all"):
        candidate = combined if family == "all" else blocks[family]
        if family in CONTROLS:
            control_name = CONTROLS[family]
            control = blocks[control_name]
        else:
            control_name = "within_partition_row_shuffle"
            control = matching_shuffle(candidate, training)
        augmented_loss = evaluate(np.column_stack((physics, candidate)))
        control_loss = evaluate(np.column_stack((physics, control)))
        versus_physics = paired_interval(baseline, augmented_loss, indices)
        versus_control = paired_interval(control_loss, augmented_loss, indices)
        results[family] = {
            "loss": float(augmented_loss.mean()), "control": control_name,
            "control_loss": float(control_loss.mean()), "versus_physics": versus_physics,
            "versus_control": versus_control,
            "decision": verdict(versus_physics, versus_control, margin, n_groups, shuffled_gain),
        }
    result["candidates"] = results
    return result


def run(path):
    source_bytes = path.read_bytes()
    source = pd.read_csv(io.BytesIO(source_bytes), keep_default_na=False, na_values=[""])
    missing = set(INPUTS + list(TARGETS)) - set(source)
    if missing:
        raise ValueError(f"missing columns {sorted(missing)}")
    frame = source.sort_values(["Z", "N"]).reset_index(drop=True)
    for key in ("Z", "N", "A"):
        values = frame[key].to_numpy(dtype=float)
        if not np.isfinite(values).all() or not (values == np.floor(values)).all():
            raise ValueError(f"invalid {key}")
    if (frame.duplicated(["Z", "N"]).any() or not frame.Z.between(1, 118).all() or
            not frame.N.ge(0).all() or not frame.A.eq(frame.Z + frame.N).all()):
        raise ValueError("inconsistent ground-state identity")
    if not frame.stable.dropna().isin([0, 1]).all():
        raise ValueError("invalid stability label")
    for key in ("binding_kev_per_nucleon", "log10_half_life_s"):
        if not np.isfinite(frame[key].dropna().to_numpy(dtype=float)).all():
            raise ValueError(f"invalid nonfinite value in {key}")
    return {
        "source_sha256": hashlib.sha256(source_bytes).hexdigest(),
        "protocol_sha256": hashlib.sha256((ROOT / "protocol.md").read_bytes()).hexdigest(),
        "runtime": {"python": platform.python_version(), "numpy": np.__version__,
                    "pandas": pd.__version__, "sklearn": sklearn.__version__},
        "source_rows": len(source), "reserved_atomic_numbers": held_out_elements(),
        "endpoints": {key: endpoint(frame, key, margin) for key, margin in TARGETS.items()},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = run(args.csv)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")

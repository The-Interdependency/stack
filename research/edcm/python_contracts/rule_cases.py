"""Frozen observations for the skill-lib #160 scorer; expectations never read candidate output."""

from copy import deepcopy
from dataclasses import dataclass


@dataclass
class Probe:
    name: str
    line: int | None
    args: tuple
    fields: dict | None = None
    error_text: str | None = None
    function: str = "identify"
    whole_return: bool = False


def studies(example):
    """Line numbers address assertions in the pinned tests/test_identify_rules.py."""
    first, separating, held = example["cases"]
    strict, replace = example["hypotheses"]
    both = [strict, replace]

    def rows(*cases):
        return {**example, "cases": list(cases)}

    def invalid(observed):
        return rows(first, {**separating, "observed": observed}, held)

    identified = {"status": "IDENTIFIED", "discovery_survivors": [strict]}
    yield Probe("decoder-study", 41, (example,), identified)
    # ASCII/UTF-8 stream transport is observed separately by the original CLI witness.
    unicode_study = deepcopy(example)
    unicode_study["hypotheses"][0] = "α"
    for case in unicode_study["cases"]:
        case["predictions"] = {"α" if name == strict else name: outcome
                               for name, outcome in case["predictions"].items()}
    yield Probe("unicode-label", 52, (unicode_study,), {"status": "IDENTIFIED", "discovery_survivors": ["α"]})

    sole = {**example, "hypotheses": [strict], "cases": [
        {**case, "predictions": {strict: case["predictions"][strict]}} for case in example["cases"]]}
    yield Probe("sole-rule", 60, (sole,), {"status": "UNRESOLVED"})
    for i, label in ((0, "discovery"), (-1, "validation")):
        altered = deepcopy(sole)
        case = altered["cases"][i]
        case["observed"] = "refused" if case["observed"] == "decoded" else "decoded"
        yield Probe("sole-fails-" + label, 66, (altered,), {"status": "FALSIFIED"})

    yield Probe("first-occurrence", 71, (rows(held, first, separating, first),), {"discovery_trace": [
        {"case": "41", "remaining": 2, "eliminated": []},
        {"case": "80", "remaining": 1, "eliminated": [replace]}]})
    yield Probe("reversed-discovery", 75, (rows(separating, first, held),), {"discovery_trace": [
        {"case": "80", "remaining": 1, "eliminated": [replace]},
        {"case": "41", "remaining": 1, "eliminated": []}]})
    yield Probe("100-repeats", 83, (rows(*([first] * 100), held),), {
        "repeat_invariant": True, "discovery_observations": 100, "discovery_contexts": 1,
        "discovery_signatures": 1, "discovery_survivors": both,
        "validation_survivors": [strict], "status": "UNRESOLVED"})
    yield Probe("failed-holdout", 96, (rows(first, separating, {**held, "observed": "decoded"}),), {
        "status": "FALSIFIED", "discovery_survivors": [strict], "validation_survivors": [],
        "validation_failures": [{"case": "e282", "hypothesis": strict, "predicted": "refused", "observed": "decoded"}]})
    yield Probe("missing-holdout", 105, (rows(first, separating),),
                {"status": "UNRESOLVED", "discovery_survivors": [strict]})
    yield Probe("no-discovery-survivor", 108, (rows({**first, "observed": "refused"}, separating),),
                {"status": "FALSIFIED", "discovery_survivors": []})
    for value in (None, {}, [], "refuse", False):
        yield Probe("invalid-observation-" + type(value).__name__, 115, (invalid(value),))
    missing = deepcopy(example)
    del missing["cases"][1]["observed"]
    yield Probe("missing-observation", 117, (missing,))
    missing = deepcopy(example)
    del missing["cases"][2]["predictions"][replace]
    yield Probe("missing-prediction", 120, (missing,))
    yield Probe("leaked-context", 126, (rows(first, separating, held, {**first, "split": "validation"}),),
                error_text="both discovery and validation")
    yield Probe("conflicting-repeat", 129, (rows(first, separating, held, {**first, "observed": "refused"}),),
                error_text="conflicting repeat")
    yield Probe("duplicate-field", 133, ([("hypotheses", ["x"]), ("hypotheses", ["y"])],),
                error_text="duplicate JSON field", function="_unique_fields")

    yield Probe("ordered-distinct-fields", None, ([("z", 1), ("a", 2)],),
                fields={"z": 1, "a": 2}, function="_unique_fields", whole_return=True)

    # The upstream repeat test uses one ID. ASCII A and B are different contexts
    # with the same measured strict/replacement decoder predictions.
    ordinary = bytes.fromhex("42")
    if ordinary.decode("utf-8", "strict") != "B" or ordinary.decode("utf-8", "replace") != "B":
        raise ValueError("independent decoder witness for context 42 failed")
    other = {"id": "42", "split": "discovery", "predictions": {strict: "decoded", replace: "decoded"},
             "observed": "decoded"}
    yield Probe("different-ids-same-signature", None, (rows(first, other, separating, held),), {
        "discovery_observations": 3, "discovery_contexts": 3, "discovery_signatures": 2})
    for key, values in (("hypotheses", ["  "]), ("outcomes", ["decoded", "decoded"])):
        yield Probe("invalid-" + key, None, ({**example, key: values},),
                    error_text=f"{key} must be a nonempty list of distinct names")
    yield Probe("no-discovery-context", None, (rows(held),), error_text="at least one discovery case")
    # Both candidates can fail both holdouts. Each failure must keep its own address.
    validation = [{**held, "id": key, "predictions": {strict: "decoded", replace: "decoded"}}
                  for key in ("80", "e282")]
    yield Probe("two-by-two-holdouts", None, (rows(first, *validation),), {
        "status": "FALSIFIED", "validation_failures": [
            {"case": key, "hypothesis": label, "predicted": "decoded", "observed": "refused"}
            for key, label in (("80", strict), ("80", replace), ("e282", strict), ("e282", replace))]})

"""Exhaust the two-octet domain of the three reconstructed qualification variants."""

from itertools import product

from .semantics import prepare


VARIANTS = ("original", "refactor", "mutant")
# Separately sampled invalid inputs. No claim of exhausting all Python integers.
OUTSIDE = ((-1, 0), (-1, 255), (256, 0), (256, 255),
           (0, -1), (255, -1), (0, 256), (255, 256), (-1, 256), (256, -1))


def _outcome(invoke, pair):
    try:
        return ("return", invoke(pair))
    except ValueError as exc:
        return ("raise", type(exc).__name__, str(exc))


def _measure(engine, name, source):
    # qualify() supplies the three local fixtures after UCHC source recovery.
    # Both syntax and default values are admitted before compiling a reference.
    interpreted = prepare(source, "big_endian_pair")
    namespace = {"__builtins__": {"ValueError": ValueError}}
    exec(compile(source, "fixtures/byte_order.py", "exec"), namespace)
    reference = namespace["big_endian_pair"]
    passed = failed = diagonal = 0
    first_witness = None
    for first, second in product(range(256), repeat=2):
        pair = (first, second)
        expected = int.from_bytes(bytes(pair), "big")
        observed = interpreted(pair)
        runtime = reference(*pair)
        if not engine.compare(observed, runtime).equal:
            raise AssertionError(f"evaluator divergence: {name} {pair} {observed!r} {runtime!r}")
        match = engine.compare(observed, expected)
        should_fail = name == "mutant" and first != second
        if match.equal == should_fail:
            raise AssertionError(f"unexpected qualification verdict: {name} {pair} {observed!r} vs {expected!r}")
        if match.equal:
            passed += 1
            diagonal += first == second
        else:
            failed += 1
            if first_witness is None:
                first_witness = {"input": list(pair), "expected": expected, "observed": observed,
                                 "cpython": runtime, "edcm_similarity": match.similarity}
    boundaries = []
    for pair in OUTSIDE:
        try:
            bytes(pair)
        except ValueError:
            pass
        else:
            raise AssertionError(f"invalid-octet control admitted by bytes(): {pair}")
        observed = _outcome(interpreted, pair)
        runtime = _outcome(lambda args: reference(*args), pair)
        # bytes supplies the independent domain rejection; the fixture owns its message.
        expected = ("raise", "ValueError", "octet out of range")
        if not engine.compare(observed, expected).equal or not engine.compare(observed, runtime).equal:
            raise AssertionError(f"invalid-boundary disagreement: {name} {pair} {observed!r} {runtime!r}")
        boundaries.append({"input": list(pair), "exception": observed[1], "message": observed[2]})
    if passed + failed != 65_536 or diagonal != 256 or failed != (65_280 if name == "mutant" else 0):
        raise AssertionError("ordered-pair coverage or sensitivity differs from the declared protocol")
    return {"pairs": passed + failed, "pass": passed, "fail": failed, "equal_octet_pass": diagonal,
            "cpython_agreement": passed + failed, "first_counterexample": first_witness,
            "invalid_boundary_samples": boundaries}


def exhaust_octets(engine, variants: dict[str, str]) -> dict:
    """Compare all 256 × 256 inputs per variant and keep invalid samples separate."""
    if set(variants) != set(VARIANTS):
        raise ValueError(f"qualification requires exactly {VARIANTS}")
    return {
        "scope": "all ordered pairs of two unsigned octets",
        "independent_expectation": "int.from_bytes(bytes((first, second)), 'big')",
        "variants": {name: _measure(engine, name, variants[name]) for name in VARIANTS},
    }

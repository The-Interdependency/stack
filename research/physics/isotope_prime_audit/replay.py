"""Verify the frozen source table, refit all models and compare the saved receipt."""
import argparse
import hashlib
import json
import math
import tempfile
from pathlib import Path

import model


def compare(expected, actual, path="receipt"):
    if isinstance(expected, dict) and isinstance(actual, dict):
        if set(expected) != set(actual):
            raise ValueError(f"{path}: different fields")
        for key, value in expected.items():
            compare(value, actual[key], f"{path}.{key}")
    elif isinstance(expected, float) and isinstance(actual, (int, float)):
        if not math.isclose(expected, actual, abs_tol=1e-10, rel_tol=1e-10):
            raise ValueError(f"{path}: {actual} differs from {expected}")
    elif actual != expected:
        raise ValueError(f"{path}: {actual!r} differs from {expected!r}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, help="also rebuild CSV from the two pinned AMDC files")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory() as dirname:
        csv_path = root / "data.csv"
        if args.cache is not None:
            import subprocess
            import sys

            csv_path = Path(dirname) / "data.csv"
            subprocess.run([sys.executable, str(root / "data.py"), "--cache", str(args.cache),
                            "--output", str(csv_path)], check=True)
        expected = json.loads((root / "results.json").read_text())
        if hashlib.sha256(csv_path.read_bytes()).hexdigest() != expected["source_sha256"]:
            raise ValueError("cohort digest differs from the frozen receipt")
        actual = model.run(csv_path)
        # Environment versions are printed separately, while decisions, holdout,
        # source identities, and numerical results are all compared.
        print("Reference runtime", expected.pop("runtime"))
        print("Replay runtime", actual.pop("runtime"))
        compare(expected, actual)
    print("Verified all three endpoints, controls, intervals and decisions.")


if __name__ == "__main__":
    main()

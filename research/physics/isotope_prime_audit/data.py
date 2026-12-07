"""Build the frozen ground-state cohort from IAEA/AMDC NUBASE2020 and AME2020."""
import argparse
import csv
import hashlib
import json
import math
import re
import urllib.request
from collections import Counter
from pathlib import Path

BASE = "https://www-nds.iaea.org/amdc/ame2020/"
SOURCES = {
    "nubase_4.mas20.txt": "1585a5eea86c5e17e90307c7e6e786d060049c4039e392a261ff6db977df9859",
    "mass_1.mas20.txt": "e8599c6d7f724fac91934e59f1b9de8fb8f63e820f4b39456b790665ed2a3307",
}
FIELDS = ["Z", "N", "A", "binding_kev_per_nucleon", "stable", "decay_mode", "log10_half_life_s"]
YEAR = 31556926
SECONDS = {"s": 1, "m": 60, "h": 3600, "d": 86400, "y": YEAR}
SECONDS.update({p + "s": 10.0**e for p, e in zip("munpfazy", range(-3, -25, -3))})
SECONDS.update({p + "y": YEAR * 10**e for p, e in zip("kMGTPEZY", range(3, 25, 3))})
# Transitions sharing the initial transformation have one family. The delayed
# emission sub-branches (e.g. B-n) overlap their inclusive parent (B-).
FAMILIES = {"B-": "beta_minus", "B+": "beta_plus_or_ec", "EC": "beta_plus_or_ec",
            "e+": "beta_plus_or_ec", "A": "alpha", "SF": "spontaneous_fission",
            "n": "particle_emission", "2n": "particle_emission", "3n": "particle_emission",
            "p": "particle_emission", "2p": "particle_emission", "3p": "particle_emission",
            "2B-": "double_beta", "2B+": "double_beta"}
NUMBER = r"(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"
BRANCH = re.compile(r"([^=]+)=(" + NUMBER + r")(?:\s+\d+(?:\.\d+)?)?(?:\[gs=\d+,m=\d+\])?")


def sources(cache):
    """Validate the complete byte stream before creating or using a cache entry."""
    cache.mkdir(parents=True, exist_ok=True)
    texts = []
    for name, digest in SOURCES.items():
        path = cache / name
        if path.exists():
            data = path.read_bytes()
        else:
            with urllib.request.urlopen(BASE + name, timeout=90) as response:
                data = response.read()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"{name} differs from pinned SHA-256")
        if not path.exists():
            path.write_bytes(data)
        texts.append(data.decode("utf-8"))
    return texts


def binding_energies(text):
    result = {}
    for line in text.splitlines():
        if not line[14:19].strip().isdigit() or not re.fullmatch(r"[ 0][- 0-9]{3}[ 0-9]{15}", line[:19]):
            continue
        n, z, a = (int(line[i:j]) for i, j in [(4, 9), (9, 14), (14, 19)])
        if n + z != a or (z, a) in result:
            raise ValueError(f"Invalid AME key {(n, z, a)}")
        field = line[54:67].strip()
        result[z, a] = float(field) if re.fullmatch(r"-?" + NUMBER, field) else ""
    return result


def majority_family(branches):
    winners = set()
    for branch in branches.split(";"):
        match = BRANCH.fullmatch(branch.strip())
        if match and match[1] in FAMILIES and float(match[2]) > 50:
            winners.add(FAMILIES[match[1]])
    return winners.pop() if len(winners) == 1 else ""


def observed_branch(branches):
    for branch in branches.split(";"):
        branch = branch.strip()
        if branch.startswith("IS") or "#" in branch:
            continue
        if re.fullmatch(r"[^=]+=[ ]*\?", branch):
            return True
        match = re.fullmatch(r"[^=~<>?]+[=~>]\s*(" + NUMBER + r")(?:\s.*|\[.*\])?", branch)
        if match and float(match[1]) > 0:
            return True
    return False


def endpoints(line):
    half, unit = line[69:78].strip(), line[78:80].strip()
    if half == "stbl":
        return 1, "", ""
    mode = majority_family(line[119:209])
    if re.fullmatch(NUMBER, half):
        seconds = float(half) * SECONDS[unit]
        return 0, mode, format(math.log10(seconds), ".12g")
    # A finite upper limit or independently observed decay branch establishes decay.
    # A lower limit alone is compatible with observational stability.
    limit = line[81:88].strip()
    observed = (mode or observed_branch(line[119:209])
                or re.fullmatch(r"[<~]" + NUMBER, half)
                or re.fullmatch(r"<" + NUMBER + r"\s*[A-Za-z]+", limit))
    return (0 if observed else ""), mode, ""


def build(nubase, ame):
    masses = binding_energies(ame)
    rows, seen, counts = [], set(), Counter()
    for line in nubase.splitlines():
        if line.startswith("#"):
            continue
        counts["nubase_states"] += 1
        if line[7] != "0":
            counts["non_ground_state"] += 1
            continue
        z, a = int(line[4:7]), int(line[:3])
        if z == 0:
            counts["free_neutron"] += 1
            continue
        if not line[114:118].strip():
            counts["no_discovery_year"] += 1
            continue
        key = z, a
        if key in seen or a < z:
            raise ValueError(f"Invalid NUBASE key {key}")
        seen.add(key)
        stable, mode, half = endpoints(line)
        energy = masses.get(key, "")
        if energy == "":
            counts["missing_or_estimated_binding"] += 1
        rows.append(dict(zip(FIELDS, (z, a - z, a, energy, stable, mode, half))))
    counts["discovered_ground_states"] = len(rows)
    counts["ame_rows"] = len(masses)
    counts["missing_ame_key"] = len(seen - masses.keys())
    for field in ("stable", "decay_mode", "log10_half_life_s"):
        counts["eligible_" + field] = sum(
            row[field] != "" and row["binding_kev_per_nucleon"] != "" for row in rows
        )
    return rows, dict(sorted(counts.items()))


def main():
    here = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=here / ".data-cache")
    parser.add_argument("--output", type=Path, default=here / "data.csv")
    args = parser.parse_args()
    rows, counts = build(*sources(args.cache))
    with args.output.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(counts, indent=2))


if __name__ == "__main__":
    main()

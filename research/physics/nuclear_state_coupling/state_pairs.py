"""Audit state labels in a SHA-256 pinned NUBASE2020 table.

Replay: python state_pairs.py /path/to/nubase_4.mas20.txt
Discovery year and the record/ordering flags define matched ground/isomer
pairs. Half-life, decay mode, spin, parity and excitation never determine
the initial cohort. Counts for each feature then require both values.
"""
import argparse
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re

SOURCE = "https://www-nds.iaea.org/amdc/ame2020/nubase_4.mas20.txt"
SHA256 = "1585a5eea86c5e17e90307c7e6e786d060049c4039e392a261ff6db977df9859"
JP = re.compile(r"(\d+(?:/2)?)([+-])(\*)?(?:\s+T=\d+(?:/2)?)?")
DECIMAL = re.compile(r"\d+(?:\.\d+)?")

@dataclass(frozen=True)
class State:
    z: int
    a: int
    index: int
    spin: Fraction | None
    parity: str | None
    spin_measured: bool
    excitation: Decimal | None

def parse_state(line):
    if line.startswith("#") or not line.strip():
        return None
    # Slots 1,2 are unequivocally isomers according to the release schema.
    # Higher slots may also encode other types of state.
    if (line[7] not in "012" or int(line[4:7]) == 0 or line[67] == "*"
            or not line[114:118].strip()):
        return None
    index = int(line[7])
    jp = JP.fullmatch(line[88:102].strip())
    field = line[42:54].strip()
    energy = Decimal(0) if index == 0 else (
        Decimal(field) if DECIMAL.fullmatch(field) else None
    )
    return State(int(line[4:7]), int(line[:3]), index,
                 Fraction(jp[1]) if jp else None, jp[2] if jp else None,
                 bool(jp and jp[3]), energy)

def separation(pairs, key):
    return {"pairs": len(pairs), "distinct": sum(key(g) != key(m) for g, m in pairs)}

def analyze(lines):
    groups = defaultdict(dict)
    for line in lines:
        state = parse_state(line)
        if state is None:
            continue
        group = groups[state.z, state.a]
        if state.index in group:
            raise ValueError(f"duplicate state {state.z}, {state.a}, {state.index}")
        group[state.index] = state
    pairs = [(group[0], group[i]) for group in groups.values() if 0 in group
             for i in (1, 2) if i in group]
    definite = [(g, m) for g, m in pairs if g.spin is not None and m.spin is not None]
    direct = [(g, m) for g, m in definite if g.spin_measured and m.spin_measured]
    ex_known = [(g, m) for g, m in pairs if m.excitation is not None]
    jp = lambda s: (s.spin, s.parity)
    result = {
        "total_pairs": len(pairs),
        "composition": separation(pairs, lambda s: (s.z, s.a-s.z)),
        "evaluated_excitation_keV": separation(ex_known, lambda s: s.excitation),
        "equal_Jpi": [{"Z": m.z, "A": m.a, "state": m.index,
                       "Jpi": str(m.spin) + m.parity,
                       "excitation_keV": str(m.excitation) if m.excitation is not None else None}
                      for g, m in definite if jp(g) == jp(m)],
    }
    for name, selected in [("definite", definite), ("direct_spin", direct)]:
        result[name] = {
            "spin": separation(selected, lambda s: s.spin),
            "parity": separation(selected, lambda s: s.parity),
            "Jpi": separation(selected, jp),
        }
    return result

def audit(path):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA256:
        raise ValueError(f"NUBASE2020 digest differs from {SHA256}")
    return analyze(raw.decode().splitlines())

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    print(json.dumps(audit(parser.parse_args().source), indent=2))

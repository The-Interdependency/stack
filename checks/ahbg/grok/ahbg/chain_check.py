#!/usr/bin/env python3
"""Spec-derived check for ahbg/grok/ahbg/chain.py (Phase 2 rebuild).

Claim under test
  ahbg/README.md:187 (erinepshovel-code, 36c0c43): "Event log + persistence --
  append-only game events sufficient to restore and replay a plane."
  chain.py:1 docstring: "Append-only hash-chained chronicle".
  This file covers only the append-only chronicle part of that claim. Restoring and
  replaying a plane also needs keep.py and patch.py, which stay in archive/.

Declared construction
  Each record links to its predecessor by the SHA-256 of the predecessor's
  canonical JSON payload {schema, seq, turn, kind, data, prev}. The first record
  links to 64 zeros. The archived chronicle archive/ahbg/grok/EVENTS.jsonl uses
  this wire format (19 records, checked independently in Phase 2).

What this check proves
  W  wire: every stored link equals an independently computed SHA-256 of the
     predecessor's canonical payload, so the links are what persisted
     events.jsonl files carry.
  T  tamper evidence: changing data, kind, turn or seq of any record that has a
     successor, deleting a middle record, swapping neighbours, or splicing in a
     forged record makes verify() raise.
  A  append-only: append() assigns seq = current length. Mutating the caller's
     dict afterwards does not change a stored record.
  L  lines() refuses a tampered chain. Its lines parse back into records that
     verify and give the same digests.
  Out of scope (not claimed by the spec): truncating the tail, or rewriting
  the whole chain, is not detectable without an external anchor. In AHBG that
  anchor is keep.py's turn.end state digest, and keep.py is not restored.

Sensitivity
  The same property suite runs against mutated copies of chain.py that
  substitute weaker mechanisms: unlinked prev, a digest that omits data, verify
  without the hash check, a non-cryptographic CRC32 link, and an aliased
  (uncopied) data dict. Every substitute must be rejected. If any substitute
  passes, this check fails, because then it cannot tell the declared
  construction from a substitute.

Exit 0 only when the real module passes and every substitute is rejected.
"""

from __future__ import annotations

import hashlib
import json
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
TARGET = ROOT / "ahbg" / "grok" / "ahbg" / "chain.py"
ZERO = "0" * 64


def _canonical(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def _independent_link(rec, schema: str) -> str:
    payload = {
        "schema": schema,
        "seq": rec.seq,
        "turn": rec.turn,
        "kind": rec.kind,
        "data": rec.data,
        "prev": rec.prev,
    }
    return hashlib.sha256(_canonical(payload).encode("utf-8")).hexdigest()


def _load(source: str, name: str) -> types.ModuleType:
    mod = types.ModuleType(name)
    mod.__file__ = str(TARGET)
    sys.modules[name] = mod
    try:
        exec(compile(source, str(TARGET), "exec"), mod.__dict__)
    except Exception:
        del sys.modules[name]
        raise
    return mod


def _build(m, n: int = 9):
    chain = m.Chain()
    chain.append(m.KIND_PLANE_INIT, 0, {"field": {"seed": 7, "tiles": ["CENTER", "RING_0"], "units": []}})
    for t in range(1, n):
        chain.append(m.KIND_TURN_BEGIN, t, {"turn": t})
        chain.append(m.KIND_MOVE, t, {"unit_id": f"U{t % 3}", "from_tile_id": "CENTER", "to_tile_id": f"RING_{t % 6}"})
        chain.append(m.KIND_TURN_END, t, {"turn": t, "state_digest": hashlib.sha256(str(t).encode()).hexdigest()})
    return chain


def _raises(fn) -> bool:
    try:
        fn()
    except Exception:
        return True
    return False


def _with(m, chain, records):
    c = m.Chain()
    c.records = list(records)
    return c


def suite(m) -> list[str]:
    """Return the list of violated properties (empty means pass)."""

    try:
        return _suite(m)
    except Exception as exc:  # a crash is a violation, never a pass
        return [f"crash: {type(exc).__name__}: {exc}"]


def _suite(m) -> list[str]:
    bad: list[str] = []
    chain = _build(m)
    recs = chain.records
    if len(recs) < 10:
        return ["setup: chain too short"]

    # W: wire links
    if recs[0].prev != ZERO:
        bad.append("W: genesis prev is not 64 zeros")
    for i in range(1, len(recs)):
        if recs[i].prev != _independent_link(recs[i - 1], m.SCHEMA):
            bad.append(f"W: record {i} prev is not SHA-256 of canonical predecessor payload")
            break
    if _raises(chain.verify):
        bad.append("W: untampered chain does not verify")

    # T: tamper evidence for every record that has a successor
    Rec = type(recs[0])
    for i in range(len(recs) - 1):
        r = recs[i]
        variants = {
            "data": Rec(seq=r.seq, turn=r.turn, kind=r.kind, data={**r.data, "forged": True}, prev=r.prev),
            "kind": Rec(seq=r.seq, turn=r.turn, kind=r.kind + ".x", data=r.data, prev=r.prev),
            "turn": Rec(seq=r.seq, turn=r.turn + 1, kind=r.kind, data=r.data, prev=r.prev),
        }
        for label, forged in variants.items():
            mutated = list(recs)
            mutated[i] = forged
            if not _raises(_with(m, chain, mutated).verify):
                bad.append(f"T: {label} change at record {i} not detected")
                break
    for i in (1, len(recs) // 2):
        if not _raises(_with(m, chain, recs[:i] + recs[i + 1:]).verify):
            bad.append(f"T: deletion of record {i} not detected")
        swapped = list(recs)
        swapped[i], swapped[i + 1] = swapped[i + 1], swapped[i]
        if not _raises(_with(m, chain, swapped).verify):
            bad.append(f"T: swap at {i} not detected")
    # splice: forged record that copies a valid prev, inserted with renumbered seqs
    spliced = recs[:3] + [Rec(seq=3, turn=recs[3].turn, kind=m.KIND_MOVE, data={"unit_id": "X"}, prev=recs[3].prev)]
    for j, r in enumerate(recs[3:], start=4):
        spliced.append(Rec(seq=j, turn=r.turn, kind=r.kind, data=r.data, prev=r.prev))
    if not _raises(_with(m, chain, spliced).verify):
        bad.append("T: spliced forged record not detected")

    # A: append-only semantics
    c2 = m.Chain()
    caller = {"unit_id": "A0", "from_tile_id": "CENTER", "to_tile_id": "RING_0"}
    first = c2.append(m.KIND_MOVE, 1, caller)
    d0 = _independent_link(first, m.SCHEMA)
    caller["to_tile_id"] = "RING_3"
    if _independent_link(c2.records[0], m.SCHEMA) != d0:
        bad.append("A: mutating caller data after append changed the stored record")
    second = c2.append(m.KIND_MOVE, 1, {"x": 1})
    if (first.seq, second.seq) != (0, 1):
        bad.append("A: seq is not assigned as the append position")
    if second.prev != d0:
        bad.append("A: second record does not link to the first")

    # L: lines refuse tamper; lines round-trip
    lines = chain.lines()
    rebuilt = m.Chain()
    for line in lines:
        raw = json.loads(line)
        rebuilt.records.append(Rec(seq=raw["seq"], turn=raw["turn"], kind=raw["kind"], data=raw["data"], prev=raw["prev"]))
    if _raises(rebuilt.verify) or [r.digest() for r in rebuilt.records] != [r.digest() for r in recs]:
        bad.append("L: serialized lines do not reload into an identical verified chain")
    tampered = list(recs)
    tampered[2] = Rec(seq=2, turn=recs[2].turn, kind=recs[2].kind, data={"forged": 1}, prev=recs[2].prev)
    if not _raises(_with(m, chain, tampered).lines):
        bad.append("L: lines() serialized a tampered chain")
    return bad


SUBSTITUTES = {
    "unlinked prev (plain append-only list)": [
        ('prev = self.records[-1].digest() if self.records else "0" * 64', 'prev = "0" * 64'),
        ('            if record.prev != expect:\n                raise ValueError("chronicle hash chain broken")\n', ""),
    ],
    "digest omits data": [
        ("        return _digest(_dump(self.payload()))",
         "        return _digest(_dump({k: v for k, v in self.payload().items() if k != \"data\"}))"),
    ],
    "verify checks sequence only": [
        ('            if record.prev != expect:\n                raise ValueError("chronicle hash chain broken")\n', ""),
    ],
    "non-cryptographic CRC32 link": [
        ('    return hashlib.sha256(text.encode("utf-8")).hexdigest()',
         '    import zlib\n    return format(zlib.crc32(text.encode("utf-8")), "08x") * 8'),
    ],
    "aliased caller data (no copy)": [
        ("data=dict(data)", "data=data"),
    ],
}


def main() -> int:
    source = TARGET.read_text(encoding="utf-8")
    real = suite(_load(source, "_chain_real"))
    print(f"real chain.py: {'PASS' if not real else 'FAIL'}")
    for v in real:
        print("   ", v)
    ok = not real
    for label, edits in SUBSTITUTES.items():
        mutated = source
        for old, new in edits:
            if old not in mutated:
                print(f"substitute '{label}': CANNOT APPLY (source changed); check must be revised")
                ok = False
                break
            mutated = mutated.replace(old, new)
        else:
            violations = suite(_load(mutated, "_chain_sub"))
            caught = bool(violations)
            print(f"substitute '{label}': {'REJECTED' if caught else 'NOT DETECTED'}"
                  + (f" ({violations[0]})" if caught else ""))
            ok = ok and caught
    print("RESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

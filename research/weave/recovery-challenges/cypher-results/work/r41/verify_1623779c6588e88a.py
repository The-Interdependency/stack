#!/usr/bin/env python3
"""Standalone forward re-encode check for recovered v2 file 1623779c6588e88a.bin."""
import hashlib
import sys
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
WIRE_PATH = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/workspace/cypher/v2/blind/files/1623779c6588e88a.bin")
MSG_PATH = HERE / "hits" / "1623779c6588e88a_JWIXCJWIXC_t5_r3_a5.msg"
CORPUS_PATH = HERE / "hits" / "1623779c6588e88a_JWIXCJWIXC_t5_r3_a5.corpus.hex"

EXPECTED_WIRE_SHA256 = "edba86aefd9421e5d9ec8d994845577ab5db2c862d8c310c4467292b91ddcabb"
EXPECTED_MSG_SHA256 = "0f1c32180ec11425fd2c29768538dd0b19f2e88b0dca6e3562a7350726bd93a6"

sys.path[:0] = ["/workspace/cypher/v2", "/workspace/cypher/src"]
_o = types.ModuleType("operations")
_o.bits = lambda data: tuple((b >> s) & 1 for b in data for s in range(7, -1, -1))
_o.packed = lambda v: bytes(sum(v[i + k] << (7 - k) for k in range(8)) for i in range(0, len(v), 8))
sys.modules["operations"] = _o
import transport_cases as tc  # wraps pinned public weave source in /workspace/cypher/src

wire = WIRE_PATH.read_bytes()
msg = MSG_PATH.read_bytes()
corpus_hex = CORPUS_PATH.read_text().strip()

wire_sha = hashlib.sha256(wire).hexdigest()
msg_sha = hashlib.sha256(msg).hexdigest()
assert wire_sha == EXPECTED_WIRE_SHA256, f"wire sha mismatch: {wire_sha}"
assert msg_sha == EXPECTED_MSG_SHA256, f"msg sha mismatch: {msg_sha}"

params = {
    "perm_seed": 0,
    "shift_by": 0,
    "window_size": 3,
    "window_step": 1,
    "initial_lanes": 3,
    "thread_count": 5,
    "lane_rotation": 3,
    "inter_arity": 5,
    "corpus_hex": corpus_hex,
    "corpus_bit_offset": 0,
}
wire2 = tc.run(msg, list("JWIXCJWIXC"), params)
assert wire2 == wire, "forward re-encode did not reproduce wire bit-for-bit!"
print(f"OK: wire exact match ({len(wire)} bytes, sha256={wire_sha})")
print(f"OK: msg verified ({len(msg)} bytes, sha256={msg_sha})")

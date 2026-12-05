"""Copy the complete stdin byte stream unchanged to stdout and exit zero.

The separate byte_echo.contract.json owns the observable process obligations.
Run with the check-program command; no decoding is part of this contract.
"""

import sys

raw = sys.stdin.buffer.read()
sys.stdout.buffer.write(raw)
raise SystemExit(0)

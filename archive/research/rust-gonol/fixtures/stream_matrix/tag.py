"""Fold ASCII case and mark each resulting letter a."""
import sys

message = sys.stdin.buffer.read()
message = message.lower()
message = message.replace(b'a', b'Q')
sys.stdout.buffer.write(message)

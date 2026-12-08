"""Lowercase ASCII and replace spaces with hyphens in a binary stream."""
import sys

payload = sys.stdin.buffer.read()
payload = payload.lower()
payload = payload.replace(b" ", b"-")
sys.stdout.buffer.write(payload)

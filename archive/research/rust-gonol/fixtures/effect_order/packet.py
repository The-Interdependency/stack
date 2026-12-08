import os
import sys


def take():
    return (os.read(0, 1) or b"\x00")[0]


def put(value):
    sys.stdout.buffer.write(bytes((value,)))
    sys.stdout.buffer.flush()
    return value


def diff(left, right):
    return (left - right) % 256


# Echo the first pair, append its unsigned difference, then copy the third byte.
put(diff(put(take()), put(take())))
put(take())

"""Authored review fixture for byte order and octet limits."""


def big_endian_pair(first, second):
    """Interpret two octets as one unsigned big-endian integer.

    """
    if first < 0 or first > 255 or second < 0 or second > 255:
        raise ValueError('octet out of range')
    return first * 256 + second

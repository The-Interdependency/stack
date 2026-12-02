"""Authored review fixture for byte order and octet limits."""


def big_endian_pair(first, second):
    """Interpret two octets as one unsigned big-endian integer.

    >>> big_endian_pair(0, 235)
    235
    >>> big_endian_pair(195, 171)
    50091
    >>> big_endian_pair(255, 255)
    65535
    >>> big_endian_pair(-1, 0)
    Traceback (most recent call last):
    ...
    ValueError: octet out of range
    >>> big_endian_pair(0, 256)
    Traceback (most recent call last):
    ...
    ValueError: octet out of range
    """
    if first < 0 or first > 255 or second < 0 or second > 255:
        raise ValueError('octet out of range')
    return first * 256 + second

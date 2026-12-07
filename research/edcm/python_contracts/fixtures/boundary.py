"""Authored review fixture for resource admission."""


def within_capacity(used, limit):
    """Admit a nonnegative request up to and including its capacity.

    >>> within_capacity(0, 0)
    True
    >>> within_capacity(3, 4)
    True
    >>> within_capacity(4, 4)
    True
    >>> within_capacity(5, 4)
    False
    >>> within_capacity(-1, 4)
    False
    """
    return 0 <= used <= limit

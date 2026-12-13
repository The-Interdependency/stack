"""Authored review fixture for resource admission."""


def within_capacity(used, limit):
    """Admit a nonnegative request up to and including its capacity.

    """
    return 0 <= used <= limit

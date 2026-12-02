"""Authored review fixture for ordered participant contributions."""


def append_round(prior, current):
    """Add a round after earlier contributions, retaining repeated occurrences.

    >>> append_round(['a', 'a'], ['b', 'a'])
    ['a', 'a', 'b', 'a']
    >>> append_round(['b', 'a'], [])
    ['b', 'a']
    >>> append_round([], ['a', 'b'])
    ['a', 'b']
    """
    return prior + current

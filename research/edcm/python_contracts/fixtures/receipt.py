"""Authored review fixture for revision-sensitive instruction delivery."""


def needs_refresh(expected, retained):
    """A caller needs fresh instructions when its receipt misses this revision.

    >>> needs_refresh('r2', {'base': 'r1'})
    True
    >>> needs_refresh('r2', {'base': 'r2'})
    False
    >>> needs_refresh('r2', {'other': 'r2'})
    True
    """
    return retained.get('base') != expected

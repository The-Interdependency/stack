"""Authored review fixture for revision-sensitive instruction delivery."""


def needs_refresh(expected, retained):
    """A caller needs fresh instructions when its receipt misses this revision.

    """
    return retained.get('base') != expected

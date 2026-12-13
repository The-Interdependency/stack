"""Authored review fixture for ordered participant contributions."""


def append_round(prior, current):
    """Add a round after earlier contributions, retaining repeated occurrences.

    """
    return prior + current

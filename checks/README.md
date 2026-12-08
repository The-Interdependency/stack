# Spec-derived checks

Each file restored from `archive/` comes back with one check here, at the same
relative path: `checks/<original dir>/<module>_check.py`.

A check is written from the spec, never from the old tests. It runs the
declared properties against the real file. It then runs the same properties
against substitutes: mutated copies of the file that put standard or weaker
mechanisms in place of the declared construction. The check passes only when
the real file passes and every substitute is rejected.

Run one check with `python3 checks/<path>_check.py`. Exit code 0 means pass.

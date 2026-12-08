# ratios: loc_comments=55:5 imports_exports=7:3 calls_definitions=23:5
"""Load digest-verified Tree-sitter source snapshots for the UCHC forge."""

import hashlib
import json
import os
import tempfile
from http.client import HTTPException
from pathlib import Path
from urllib.request import urlopen


PINS = json.loads(Path(__file__).with_name("pins.json").read_bytes())


class SourceError(ValueError):
    """A pinned source could not be obtained or verified."""


def _pin(language):
    try:
        return PINS[language]
    except KeyError:
        raise SourceError(f"no grammar pin for {language!r}") from None


def _verify(data, artifact, language):
    digest = hashlib.sha256(data).hexdigest()
    if digest != artifact["sha256"]:
        raise SourceError(
            f"{language}/{artifact['path']} SHA-256 {digest} differs from {artifact['sha256']}"
        )
    return data


def load_artifact(language, cache_dir, path, *, offline=False):
    """Return verified bytes for a pinned path. Only a cache miss permits a download."""
    pin = _pin(language)
    artifacts = [pin, pin["parser"], pin["scanner"], pin["license"], *pin["headers"]]
    artifact = next((entry for entry in artifacts if entry and entry["path"] == path), None)
    if not artifact:
        raise SourceError(f"no {language} artifact pin for {path!r}")
    version = Path(cache_dir) / f"{language}-{pin['commit']}"
    cached = version / ("grammar.json" if path == pin["path"] else path)
    try:
        return _verify(cached.read_bytes(), artifact, language)
    except FileNotFoundError:
        if offline:
            raise SourceError(f"missing offline {language} artifact at {cached}") from None
    except OSError as error:
        raise SourceError(f"cannot read {cached}: {error}") from error

    project = pin["repository"].removeprefix("https://github.com/")
    url = f"https://raw.githubusercontent.com/{project}/{pin['commit']}/{path}"
    try:
        with urlopen(url, timeout=60) as response:
            data = _verify(response.read(), artifact, language)
    except (OSError, HTTPException) as error:
        raise SourceError(f"cannot download {url}: {error}") from error
    # A concurrent reader may see a missing file, but never a partial download.
    try:
        cached.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=cached.parent) as scratch:
            staged = Path(scratch) / "download"
            staged.write_bytes(data)
            os.replace(staged, cached)
    except OSError as error:
        raise SourceError(f"cannot write {cached}: {error}") from error
    return data


def load_grammar(language, cache_dir, *, offline=False):
    """Return the full generated grammar from one authenticated upstream commit."""
    data = load_artifact(language, cache_dir, _pin(language)["path"], offline=offline)
    return json.loads(data)
# ratios: loc_comments=55:5 imports_exports=7:3 calls_definitions=23:5

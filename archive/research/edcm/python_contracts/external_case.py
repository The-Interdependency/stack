"""An upstream, source-owned holdout from CPython's installed standard library."""

import ast
import hashlib
import sysconfig
from dataclasses import dataclass
from pathlib import Path


REVISION = "2c2462afc5d978d31f3d073001fc202d269917ff"  # CPython v3.12.16
FILE = "Lib/difflib.py"
BLOB = "33e7e6c165aa0c12c779331927c3a40f3b09d9e2"
FILE_SHA256 = "3eb2d371b4a171b063921de6bbf115108bc39de8bf72866315868ce2599213b7"
NAME = "IS_CHARACTER_JUNK"


@dataclass(frozen=True)
class ExternalFixture:
    source: str
    source_id: str
    line_offset: int
    variants: dict[str, str]
    source_sha256: str
    git_blob: str = BLOB
    revision: str = REVISION


def external_fixture(path: Path | None = None) -> ExternalFixture:
    """Read the exact upstream definition including its four original doctests.

    The offset maps a one-based line of the extracted fragment to its original
    line in Lib/difflib.py. No module is imported to locate the definition.
    """
    if path is None:
        path = Path(sysconfig.get_path("stdlib")) / "difflib.py"
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != FILE_SHA256:
        raise ValueError(f"requires exact CPython v3.12.16 {FILE}, git blob {BLOB}")
    text = raw.decode("utf-8")
    definitions = [
        node for node in ast.parse(text).body
        if isinstance(node, ast.FunctionDef) and node.name == NAME
    ]
    if len(definitions) != 1:
        raise ValueError(f"expected a single {NAME} definition")
    definition = definitions[0]
    offset = definition.lineno - 1
    source = "".join(text.splitlines(keepends=True)[offset:definition.end_lineno])
    original_return = "    return ch in ws\n"
    if source.count(original_return) != 1:
        raise ValueError("upstream membership return changed")
    return ExternalFixture(
        source=source,
        source_id=f"cpython/{FILE}#{NAME}",
        line_offset=offset,
        variants={
            "original": source,
            "refactor": source.replace(original_return, "    return (ch in ws)\n"),
            "mutant": source.replace(original_return, '    return ch in ws or ch == "\\n"\n'),
        },
        source_sha256=hashlib.sha256(source.encode("utf-8")).hexdigest(),
    )

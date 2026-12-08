# ratios: loc_comments=43:1 imports_exports=7:1 calls_definitions=20:2
"""Check every Java file in the pinned Termux Git tree and print replay evidence."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from java_gonol import construct, replay
from java_gonol.source import PROFILE, UCNS_COMMIT

TERMUX = "3df69d1da197dd9bd71a3bafd902dffd720576b4"


def qualify(checkout):
    def git(*args):
        return subprocess.check_output(["git", "--no-replace-objects", "-C", str(checkout), *args])

    manifest = sha256()
    count = byte_count = scalar_count = unit_count = 0
    for entry in git("ls-tree", "-r", "-z", TERMUX).split(b"\0"):
        if not entry.endswith(b".java"):
            continue
        metadata, raw_path = entry.split(b"\t", 1)
        mode, kind, blob = metadata.decode("ascii").split()
        path = raw_path.decode("utf-8")
        if kind != "blob" or mode not in {"100644", "100755"}:
            raise ValueError(f"expected a regular Java source file at {path}")
        data = git("cat-file", "blob", blob)
        record = construct(data, source_id=path)
        if replay(record, original=data) != data or record["translation"]["status"] != "ok":
            raise ValueError(f"physical or translated source failed at {path}")
        row = [path, blob, record["source_sha256"], record["receipt"]]
        manifest.update((json.dumps(row, ensure_ascii=True, separators=(",", ":")) + "\n").encode("ascii"))
        count += 1
        byte_count += len(data)
        scalar_count += len(record["occurrences"])
        unit_count += len(record["translation"]["units"])
    if not count:
        raise ValueError("no Java sources in the pinned tree")
    return {
        "repository": "The-Interdependency/termux-app", "commit": TERMUX,
        "profile": PROFILE, "ucns_commit": UCNS_COMMIT, "files": count,
        "source_bytes": byte_count, "physical_scalars": scalar_count,
        "translated_utf16_units": unit_count, "ordered_file_manifest_sha256": manifest.hexdigest(),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    print(json.dumps(qualify(parser.parse_args().checkout), indent=2, sort_keys=True))
# ratios: loc_comments=43:1 imports_exports=7:1 calls_definitions=20:2

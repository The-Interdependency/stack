# ratios: loc_comments=82:9 imports_exports=8:2 calls_definitions=37:2
"""Replay pinned Termux WcWidth source and check its observable behavior on a JVM.

Usage: python qualify_termux_behavior.py PATH_TO_TERMUX_GIT_CHECKOUT
Requires Java 21 with the jdk.compiler module. The checkout supplies Git objects
only. The two compilations use verified bytes and one fixed single-character edit.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile

from java_gonol import construct, replay


TERMUX = "3df69d1da197dd9bd71a3bafd902dffd720576b4"
SOURCE = "terminal-emulator/src/main/java/com/termux/terminal/WcWidth.java"
DIGEST = "68fc84a28813b13e4a1dfec8d9acbd9d7bd2a6cea62fe2f38319d1eca6cca776"
BOUNDARY = b"ucs < 0x0A0"

# Expected terminal columns, including Termux's policy for C0/C1 controls.
WIDTHS = {
    **dict.fromkeys(range(0x20), 0),
    **dict.fromkeys(range(0x20, 0x7F), 1),
    **dict.fromkeys(range(0x7F, 0xA0), 0),
    0x00A0: 1, 0x00AD: 1, 0x0301: 0, 0x2060: 0, 0x4E2D: 2,
    0xFE0F: 0, 0x1D11E: 1, 0x1F600: 2, 0x20000: 2, 0xE0100: 0,
}

DRIVER = """
import com.termux.terminal.WcWidth;

public class WidthProbe {
    public static void main(String[] args) {
        for (String arg : args) {
            int point = Integer.parseInt(arg);
            String padded = "x" + new String(Character.toChars(point)) + "y";
            System.out.println(WcWidth.width(point) + " " +
                    WcWidth.width(padded.toCharArray(), 1));
        }
        // A, combining acute, wide CJK, supplementary variation selector, B.
        int[] sequence = {65, 0x301, 0x4e2d, 0xe0100, 66};
        char[] chars = new String(sequence, 0, sequence.length).toCharArray();
        System.out.println(WcWidth.zeroWidthCharsCount(chars, 0, chars.length) + " " +
                WcWidth.zeroWidthCharsCount(chars, 1, 3) + " " +
                WcWidth.zeroWidthCharsCount(chars, 3, 5));
    }
}
"""


def observe(data):
    """Run the two width overloads and three range counts in a fresh directory."""
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        (root / "WcWidth.java").write_bytes(data)
        (root / "WidthProbe.java").write_text(DRIVER, encoding="utf-8")
        subprocess.run([
            "java", "--module", "jdk.compiler/com.sun.tools.javac.Main",
            "-proc:none", "-source", "21", "-target", "21", "-encoding", "UTF-8",
            "-classpath", ".", "-d", ".", "WcWidth.java", "WidthProbe.java",
        ], cwd=root, check=True)
        output = subprocess.check_output(
            ["java", "-cp", ".", "WidthProbe", *map(str, WIDTHS)], cwd=root, text=True,
        ).splitlines()
    if len(output) != len(WIDTHS) + 1:
        raise ValueError("JVM probe did not return every expected observation")
    if output[-1] != "2 1 1":
        raise ValueError(f"unexpected combining-character counts: {output[-1]}")
    return {
        f"U+{point:04X}": line for (point, expected), line in zip(WIDTHS.items(), output[:-1], strict=True)
        if line != f"{expected} {expected}"
    }


def qualify(checkout):
    source = subprocess.check_output(
        ["git", "--no-replace-objects", "-C", str(checkout), "show", f"{TERMUX}:{SOURCE}"]
    )
    if sha256(source).hexdigest() != DIGEST or source.count(BOUNDARY) != 1:
        raise ValueError("pinned Termux class or mutation site differs")
    mutated = source.replace(BOUNDARY, b"ucs <= 0x0A0")
    results = {}
    for label, data, expected in (("original", source, {}), ("inclusive_limit", mutated, {"U+00A0": "0 0"})):
        record = construct(data, source_id=SOURCE)
        recovered = replay(record, original=data)
        if recovered != data:
            raise ValueError("UCHC did not reproduce the source bytes")
        differences = observe(recovered)
        if differences != expected:
            raise ValueError(f"{label} produced unexpected disagreements: {differences}")
        results[label] = {"receipt": record["receipt"], "width_disagreements": differences}
    return {
        "repository": "The-Interdependency/termux-app", "commit": TERMUX,
        "source": SOURCE, "source_sha256": DIGEST, "width_code_points": len(WIDTHS),
        "width_overloads": 2, "count_ranges": 3, "results": results,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    print(json.dumps(qualify(parser.parse_args().checkout), indent=2, sort_keys=True))
# ratios: loc_comments=82:9 imports_exports=8:2 calls_definitions=37:2

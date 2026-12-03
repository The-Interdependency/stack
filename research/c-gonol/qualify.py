# ratios: loc_comments=99:9 imports_exports=10:2 calls_definitions=47:3
"""Recover the pinned Termux C tree and observe its bootstrap through a host JVM."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from c_gonol import construct, replay

TERMUX = "3df69d1da197dd9bd71a3bafd902dffd720576b4"
BOOTSTRAP = "app/src/main/cpp/termux-bootstrap.c"
BOOTSTRAP_SHA256 = "cb9ffc558569a025d9e563c1cad1bba096fae3cfae177bbc47fc8293adb23558"
BLOB = bytes.fromhex("00017f80feff")
COPY = b"SetByteArrayRegion(env, ret, 0, blob_size, blob)"
DRIVER = """
package com.termux.app;
public class TermuxInstaller {
    public static native byte[] getZip();
    private static native void setLength(int length);
    public static void main(String[] args) {
        System.load(args[0]);
        for (int n = 0; n <= 6; n++) {
            setLength(n);
            System.out.println(java.util.HexFormat.of().formatHex(getZip()));
        }
    }
}
"""
# The extra sentinel keeps the deliberately shifted copy in bounds at every length.
FIXTURE = """
#include <jni.h>
jbyte blob[] = {0, 1, 127, -128, -2, -1, 33};
int blob_size;
JNIEXPORT void JNICALL Java_com_termux_app_TermuxInstaller_setLength(
        JNIEnv *env, jclass cls, jint length) {
    (void)env; (void)cls;
    blob_size = length;
}
"""


def observe(source, include, java):
    """Compile recovered C into a shared library and return its Java byte arrays."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "bootstrap.c").write_bytes(source)
        (root / "fixture.c").write_text(FIXTURE, encoding="utf-8")
        (root / "TermuxInstaller.java").write_text(DRIVER, encoding="utf-8")
        lib = root / "libfixture.so"
        subprocess.run(["cc", "-std=c17", "-Wall", "-Wextra", "-Werror", "-shared", "-fPIC",
                        "-I", str(include), "-I", str(include / "linux"), "bootstrap.c", "fixture.c",
                        "-o", str(lib)], cwd=root, check=True, stdout=sys.stderr)
        jvm = [java, "-XX:-UsePerfData", "-Xlog:all=warning:stderr"]
        subprocess.run([*jvm, "--module", "jdk.compiler/com.sun.tools.javac.Main", "-d", ".",
                        "TermuxInstaller.java"], cwd=root, check=True, stdout=sys.stderr)
        result = subprocess.check_output([*jvm, "-cp", ".", "com.termux.app.TermuxInstaller", str(lib)],
                                         cwd=root, text=True)
        return result.splitlines()


def qualify(checkout):
    """Bind every .c input to its Git object, then exercise only the fixed bootstrap."""
    def git(*args):
        return subprocess.check_output(["git", "--no-replace-objects", "-C", str(checkout), *args])

    rows = []
    bootstrap = None
    for entry in git("ls-tree", "-rz", TERMUX).split(b"\0"):
        if not entry.endswith(b".c"):
            continue
        header, filename = entry.split(b"\t", 1)
        mode, kind, blob = header.decode("ascii").split()
        path = filename.decode("utf-8")
        if kind != "blob" or mode != "100644":
            raise ValueError(f"expected a regular source file at {path}")
        original = git("cat-file", "blob", blob)
        record = construct(original, source_id=path)
        recovered = replay(record, original=original)
        if recovered != original:
            raise ValueError(f"physical source failed at {path}")
        rows.append({"path": path, "blob": blob, "bytes": len(original),
                     "source_sha256": sha256(original).hexdigest(), "receipt": record["receipt"]})
        if path == BOOTSTRAP:
            bootstrap = recovered

    if bootstrap is None or sha256(bootstrap).hexdigest() != BOOTSTRAP_SHA256 or bootstrap.count(COPY) != 1:
        raise ValueError("pinned bootstrap witness drift")
    java = shutil.which("java")
    if java is None:
        raise ValueError("host JDK required")
    include = Path(os.environ.get("UCHC_JNI_INCLUDE", Path(java).resolve().parents[1] / "include"))
    if not (include / "jni.h").is_file() or not (include / "linux/jni_md.h").is_file():
        raise ValueError("Linux JNI headers required in JDK/include or UCHC_JNI_INCLUDE")
    expected = [BLOB[:length].hex() for length in range(len(BLOB) + 1)]
    observed = observe(bootstrap, include, java)
    if observed != expected:
        raise ValueError(f"unexpected getZip result: {observed}")
    shifted = bootstrap.replace(COPY, COPY[:-1] + b" + 1)")
    mutant = observe(shifted, include, java)
    shifted_expected = [(BLOB[1:] + b"!")[:length].hex() for length in range(len(BLOB) + 1)]
    if mutant != shifted_expected:
        raise ValueError(f"unexpected mutated getZip result: {mutant}")
    return {"repository": "The-Interdependency/termux-app", "commit": TERMUX, "files": rows,
            "source_bytes": sum(row["bytes"] for row in rows),
            "behavior": {"entry": "com.termux.app.TermuxInstaller.getZip", "source": BOOTSTRAP,
                         "fixture_blob_hex": BLOB.hex(), "expected_prefixes_hex": expected,
                         "observed_prefixes_hex": observed, "shifted_copy_prefixes_hex": mutant,
                         "mutation_source_sha256": sha256(shifted).hexdigest()}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    print(json.dumps(qualify(parser.parse_args().checkout), indent=2, sort_keys=True))
# ratios: loc_comments=99:9 imports_exports=10:2 calls_definitions=47:3

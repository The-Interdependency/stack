# ratios: loc_comments=12:1 imports_exports=4:1 calls_definitions=6:1
"""Compile and execute a fixed C++23 fixture with its own test main."""
import os
from pathlib import Path
import subprocess
import tempfile


def run_fixed_witness(source, driver, *compiler_flags):
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "module.cpp"
        exe = Path(directory) / "witness"
        path.write_text(source + driver)
        subprocess.run([os.environ.get("CXX", "c++"), "-std=c++23", "-Wall",
                        "-Wextra", "-pedantic-errors", *compiler_flags, str(path), "-o", str(exe)], check=True)
        subprocess.run([str(exe)], check=True)
# ratios: loc_comments=12:1 imports_exports=4:1 calls_definitions=6:1

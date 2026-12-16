# ratios: loc_comments=48:14 imports_exports=6:1 calls_definitions=25:1
"""Compare recovered C and Rust functions across a Linux host's native ABI."""
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import os
import sys
import rust_gonol


C_FUNCTION = b"""unsigned int measure(void) {
    unsigned int count = 4294967295U;
    return count + 1U;
}
"""
RUST_FUNCTION = b"""pub fn measure() -> u32 {
    let count: u32 = 4294967295;
    count.wrapping_add(1)
}
"""
RUST_BRIDGE = """mod recovered;
#[no_mangle]
pub extern "C" fn rust_result() -> u32 { recovered::measure() }
"""
C_DRIVER = r"""#include <limits.h>
#include <stdint.h>
#include <inttypes.h>
#include <stdio.h>
_Static_assert(UINT_MAX == UINT32_MAX, "32-bit unsigned int required");
extern unsigned int measure(void);
extern uint32_t rust_result(void);
int main(void) {
    printf("%u %" PRIu32 "\n", measure(), rust_result());
    return 0;
}
"""


def qualify():
    """Use explicit glue to observe both results in one C process."""
    # C and Rust may require different UCNS installations. Exchange only
    # the recovered source and return value across the process boundary.
    c_script = """
import json, sys
sys.path.insert(0, sys.argv[1])
import c_gonol
source = sys.stdin.buffer.read()
frame = c_gonol.construct(source, source_id="measure.c", bindings=True)
data = c_gonol.replay(frame, original=source)
print(json.dumps([data.decode("utf-8"), frame["uint_function"]["return_value"]]))
"""
    interpreter = os.environ.get("STACK_C_PYTHON", sys.executable)
    flags = ["-I"] if "STACK_C_PYTHON" in os.environ else []
    command = [interpreter, *flags, "-c", c_script, str(Path(__file__).resolve().parents[1] / "c-gonol")]
    recovered_c, c_value = json.loads(subprocess.check_output(command, input=C_FUNCTION))
    if recovered_c.encode("utf-8") != C_FUNCTION:
        raise ValueError("C ABI source recovery mismatch")
    observations = []
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "measure.c").write_bytes(recovered_c.encode("utf-8"))
        (root / "driver.c").write_text(C_DRIVER, encoding="ascii")
        (root / "bridge.rs").write_text(RUST_BRIDGE, encoding="ascii")
        mutated = RUST_FUNCTION.replace(b"wrapping_add(1)", b"wrapping_add(2)")
        for label, source, expected in [("original", RUST_FUNCTION, [0, 0]),
                                        ("rust_add_two", mutated, [0, 1])]:
            record = rust_gonol.construct(source, source_id="recovered.rs", bindings=True)
            (root / "recovered.rs").write_bytes(rust_gonol.replay(record, original=source))
            subprocess.run(["rustc", "--edition=2021", "--crate-type=cdylib",
                            "bridge.rs", "-o", "libbridge.so"], cwd=root, check=True)
            subprocess.run(["cc", "-std=c17", "-pedantic-errors", "measure.c", "driver.c",
                            "-L.", "-lbridge", "-Wl,-rpath,$ORIGIN", "-o", "probe"],
                           cwd=root, check=True)
            output = subprocess.check_output(["./probe"], cwd=root, text=True)
            native = [int(value) for value in output.split()]
            predicted = [c_value,
                         record["u32_function"]["return_value"]]
            if native != expected or predicted != expected:
                raise ValueError(f"{label}: expected {expected}, native {native}, UCHC {predicted}")
            observations.append({"case": label, "native": native, "uchc": predicted})
    return observations


if __name__ == "__main__":
    print(json.dumps(qualify(), sort_keys=True))
# ratios: loc_comments=48:14 imports_exports=6:1 calls_definitions=25:1

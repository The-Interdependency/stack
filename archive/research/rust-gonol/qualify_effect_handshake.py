# ratios: loc_comments=122:9 imports_exports=11:8 calls_definitions=73:8
"""Check cross-language effects on live POSIX pipes and inherited file offsets.

The peer withholds each next input until it sees the preceding output. A separate
reader retains the unused input suffix. Run with the dependencies and native
toolchains used by qualify_effect_order.py.
"""
import argparse
import json
import os
from pathlib import Path
import select
import subprocess
import sys
from tempfile import TemporaryDirectory, TemporaryFile
from time import monotonic

from qualify_effect_order import EXTENSIONS, FIXTURE, OWNER_FIXTURES, build, forge
from qualify_stream_files import require


# Source computes put(diff(put(take()), put(take()))) followed by put(take()).
# The signed difference 42 - 240 wraps to 58 in the byte domain.
PHASES = ((b"\x2a", b"\x2a"), (b"\xf0", b"\xf0\x3a"), (b"\x00", b"\x00"))
INPUT = b"\x2a\xf0\x00"
OUTPUT = b"\x2a\xf0\x3a\x00"
SUFFIX = b"unconsumed\x00\xff"


def read_exact(pipe, count, label):
    deadline = monotonic() + 15
    data = bytearray()
    while len(data) < count:
        ready, _, _ = select.select([pipe], [], [], max(0, deadline - monotonic()))
        require(ready, f"{label} timed out after {data.hex()}")
        chunk = os.read(pipe.fileno(), count - len(data))
        require(chunk, f"{label} closed after {data.hex()}")
        data.extend(chunk)
    return bytes(data)


def handshake(command):
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, bufsize=0) as process:
        try:
            observed = []
            for sent, expected in PHASES:
                process.stdin.write(sent)
                data = read_exact(process.stdout, len(expected), f"{command[0]} after {sent.hex()}")
                require(data == expected, f"reply {data.hex()} differs from {expected.hex()}")
                observed.append(data.hex())
            rest, stderr = process.communicate(timeout=15)
            require(process.returncode == 0 and not rest and not stderr, f"unexpected process tail {rest!r} {stderr!r}")
            return observed
        finally:
            if process.poll() is None:
                process.kill()


def consume_packet(command, source):
    result = subprocess.run(command, stdin=source, capture_output=True, timeout=15, check=True)
    require(result.stdout == OUTPUT and not result.stderr, f"{command[0]} changed the packet")


def pipe_suffix(command):
    read_fd, write_fd = os.pipe()
    with os.fdopen(read_fd, "rb", buffering=0) as source:
        with os.fdopen(write_fd, "wb", buffering=0) as writer:
            writer.write(INPUT + SUFFIX)
        consume_packet(command, source)
        return source.read()


def check_consumption(command):
    remaining = pipe_suffix(command)
    require(remaining == SUFFIX, f"{command[0]} left {remaining.hex()} in the shared pipe")
    with TemporaryFile(buffering=0) as source:
        prefix = b"skip-this-prefix"
        source.write(prefix + INPUT + SUFFIX)
        source.seek(len(prefix))
        consume_packet(command, source)
        offset = source.tell()
        file_suffix = source.read()
        require(offset == len(prefix) + len(INPUT) and file_suffix == SUFFIX,
                f"{command[0]} left file offset {offset} and suffix {file_suffix.hex()}")
    return {"pipe_suffix_hex": remaining.hex(), "file_initial_offset": len(prefix),
            "file_final_offset": offset, "file_suffix_hex": file_suffix.hex()}


def read_ahead_control(work):
    source = FIXTURE.read_text(encoding="utf-8")
    primitive = "os.read(0, 1)"
    require(source.count(primitive) == 1, "cannot locate the one-byte read")
    seed = work / "read_ahead_control.py"
    seed.write_text(source.replace(primitive, "sys.stdin.buffer.read(1)"), encoding="utf-8")
    remaining = pipe_suffix([sys.executable, "-I", str(seed)])
    require(not remaining, "read-ahead control did not consume the trailing pipe bytes")
    return {"pipe_suffix_hex": remaining.hex(), "batch_stdout_hex": OUTPUT.hex()}


def no_flush_control(work):
    # Signal over a separate descriptor *after* the first buffered stdout write.
    # This synchronizes the observation without guessing interpreter startup time.
    source = FIXTURE.read_text(encoding="utf-8")
    flush = "    sys.stdout.buffer.flush()"
    require(source.count(flush) == 1, "cannot locate Python put flush")
    seed = work / "buffered_control.py"
    seed.write_text(source.replace(flush, "    sys.stderr.buffer.write(b'!')\n    sys.stderr.buffer.flush()"),
                    encoding="utf-8")
    with subprocess.Popen([sys.executable, "-I", str(seed)], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0) as process:
        try:
            process.stdin.write(INPUT[:1])
            require(read_exact(process.stderr, 1, "buffered control") == b"!", "missing write marker")
            ready, _, _ = select.select([process.stdout], [], [], 0)
            require(not ready, "no-flush control unexpectedly sent the first reply")
            tail, more_markers = process.communicate(input=INPUT[1:], timeout=15)
            require(process.returncode == 0 and tail == OUTPUT and more_markers == b"!!!",
                    "buffered control changed the batch output or write count")
            return {"stdout_before_second_input_hex": "", "batch_stdout_hex": tail.hex()}
        finally:
            if process.poll() is None:
                process.kill()


def qualify(work):
    origin = OWNER_FIXTURES["typescript"]
    summaries = {}
    for language, suffix in EXTENSIONS.items():
        directory = work / language
        directory.mkdir()
        target = directory / ("packet" + suffix)
        if language == "typescript":
            target.write_bytes(origin.read_bytes())
        else:
            forge("translate", origin, target)
        command = build(target, language)
        summaries[language] = {"replies_hex": handshake(command), **check_consumption(command)}
    return {"source": origin.name, "input_phases_hex": [sent.hex() for sent, _ in PHASES],
            "languages": summaries, "no_flush_control": no_flush_control(work),
            "read_ahead_control": read_ahead_control(work)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build-dir", type=Path, help="new directory for emitted files and native builds")
    args = parser.parse_args()
    if args.build_dir:
        args.build_dir.mkdir(parents=True, exist_ok=False)
        report = qualify(args.build_dir.resolve())
    else:
        with TemporaryDirectory() as temporary:
            report = qualify(Path(temporary))
    print(json.dumps(report, indent=2))
# ratios: loc_comments=122:9 imports_exports=11:8 calls_definitions=73:8

#!/python/bin/python3.13
"""Test-only initramfs overlay. Drop only CAP_SYS_BOOT and witness PID 1 reaping a real child."""
import ctypes
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, '/kit/src')
import guest


def drop_boot_capability():
    # Linux v3 capability ABI. Keep every unrelated bit for the real observer and assembler.
    libc = ctypes.CDLL(None, use_errno=True)
    header = (ctypes.c_uint32 * 2)(0x20080522, 0)
    sets = (ctypes.c_uint32 * 6)()
    def checked(result):
        if result < 0:
            raise OSError(ctypes.get_errno(), 'capability setup failed')
    checked(libc.capget(header, sets))
    checked(libc.prctl(24, 22, 0, 0, 0))  # PR_CAPBSET_DROP, CAP_SYS_BOOT
    for i in range(3):
        sets[i] &= ~(1 << 22)
    checked(libc.capset(header, sets))


def witness_reaper():
    child = os.fork()
    if child == 0:
        os._exit(0)
    if os.fork() == 0:
        try:
            while Path(f'/proc/{child}').exists():
                time.sleep(.05)
            print('WITNESS ' + json.dumps({
                'parent': os.getppid(), 'reaped_child': child,
                'boot_id': Path('/proc/sys/kernel/random/boot_id').read_text().strip()
            }), flush=True)
        finally:
            os._exit(0)


def run():
    if os.getpid() != 1:
        raise RuntimeError('disposable guest PID 1 only')
    original_emit = guest.emit
    def observe(event, **fields):
        original_emit(event, **fields)
        # /proc is available after the original boot event. Both denied operations
        # are the actual kernel calls made by the normal harness.
        if event == 'boot' and 'probe_stage=load' in Path('/proc/cmdline').read_text().split():
            drop_boot_capability()
        if event == 'reboot' and 'probe_stage=enter' in Path('/proc/cmdline').read_text().split():
            drop_boot_capability()
        if event == 'transition_failed':
            witness_reaper()
    guest.emit = observe
    guest.main()


if __name__ == '__main__':
    run()

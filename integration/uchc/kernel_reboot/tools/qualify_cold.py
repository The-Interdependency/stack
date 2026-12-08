"""Qualify firmware selection and reboot denial on one emulated machine. See ../README.md."""
import argparse
from collections import Counter
from contextlib import contextmanager
import fcntl
from datetime import datetime, timezone
import gzip
import itertools
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

TOOLS = Path(__file__).resolve().parent
KIT = TOOLS.parent
sys.path.insert(0, str(KIT / 'src'))
from boot_volume import digest, provision, promote
from composer import DIGEST, frame
from validate import verify


def require(condition, message):
    if not condition:
        raise ValueError(message)


def put_json(path, data):
    path.write_text(json.dumps(data, indent=2) + '\n')


def records(text, prefix):
    return [json.loads(line[len(prefix):]) for line in text.splitlines() if line.startswith(prefix)]


def machine(arch, work, out, name, *, direct=None, volume=None, deny=False):
    """Each call owns one QEMU process. Keep firmware, serial and power evidence outside the guest."""
    qroot = Path(os.getenv('QEMU_ROOT', '/usr'))
    bootroot = Path(os.getenv('BOOT_ROOT', '/usr'))
    serial = out / (name + '.serial.log')
    qmp = out / (name + '.qmp.jsonl')
    errors = out / (name + '.stderr.log')
    serial.write_bytes(b'')
    x86 = arch == 'x86_64'
    args = [str(qroot / 'bin' / ('qemu-system-' + arch)),
            '-machine', 'pc,accel=tcg' if x86 else 'virt,accel=tcg,gic-version=2',
            '-cpu', 'max' if x86 else 'cortex-a57', '-m', '768M', '-smp', '1',
            '-nodefaults', '-display', 'none', '-nic', 'none', '-monitor', 'none', '-no-reboot',
            '-qmp', 'stdio', '-serial', 'file:' + str(serial),
            '-L', os.environ.get('QEMU_DATA_DIR', str(qroot / 'share/qemu'))]
    if x86:
        bios = os.environ.get('QEMU_BIOS', str(qroot / 'share/seabios/bios-256k.bin'))
        args += ['-bios', bios, '-chardev', 'file,id=bios,path=' + str(out / (name + '.firmware.log')),
                 '-device', 'isa-debugcon,iobase=0x402,chardev=bios']
    elif volume is not None:
        args += ['-bios', str(bootroot / 'lib/u-boot/qemu_arm64/u-boot.bin')]
    if direct is not None:
        kernel, initrd, entry = direct
        console = 'ttyS0' if x86 else 'ttyAMA0'
        args += ['-kernel', str(kernel), '-initrd', str(initrd), '-append',
                 f'console={console},115200 panic=-1 nokaslr loglevel=6 {entry}']
        device = 'virtio-blk-pci' if x86 else 'virtio-blk-device'
        for index, disk in enumerate(('guest.disk', 'initrd.disk')):
            args += ['-drive', f'if=none,id=d{index},format=raw,file={work / disk}' +
                     (',readonly=on' if index == 1 else ''), '-device', f'{device},drive=d{index}']
    else:
        require(volume is not None, 'cold boot requires a firmware volume')
        args += ['-drive', f'if=none,id=boot,readonly=on,format=raw,file={volume}',
                 '-device', 'virtio-blk-pci,drive=boot,bootindex=1']
    started = datetime.now(timezone.utc).isoformat()
    host = {'start_utc': started, 'argv': args}
    with qmp.open('wb') as monitor, errors.open('wb') as stderr:
        with subprocess.Popen(args, stdin=subprocess.PIPE, stdout=monitor, stderr=stderr) as proc:
            host['pid'] = proc.pid
            def command(cmd):
                proc.stdin.write((json.dumps({'execute': cmd}) + '\n').encode())
                proc.stdin.flush()
            try:
                command('qmp_capabilities')
                # Same per-VM bound as boot.py. An intentionally live PID 1 needs a host stop.
                deadline = time.monotonic() + 240
                if deny:
                    while proc.poll() is None:
                        raw = serial.read_text(errors='replace')
                        if '"event": "pid1_alive"' in raw and '\nWITNESS {' in raw:
                            command('quit')
                            break
                        if 'Kernel panic' in raw:
                            raise ValueError('denial caused a panic')
                        if time.monotonic() >= deadline:
                            raise TimeoutError('missing denial/liveness witnesses')
                        time.sleep(.1)
                rc = proc.wait(timeout=max(.01, deadline - time.monotonic()))
                require(rc == 0, f'{name}: QEMU exit {rc}, see {errors}')
            finally:
                if proc.poll() is None:
                    proc.kill()
                host['exit_status'] = proc.wait()
                host['end_utc'] = datetime.now(timezone.utc).isoformat()
                put_json(out / (name + '.host.json'), host)
    shutdowns = [event['data']['reason'] for event in records(qmp.read_text(), '')
                 if event.get('event') == 'SHUTDOWN']
    require(shutdowns == (['host-qmp-quit'] if deny else ['guest-shutdown']), f'{name}: {shutdowns}')
    return serial


def reset_disk(work, meta, first, initrd):
    for path, data in [('guest.disk', frame(meta) + first.read_bytes()), ('initrd.disk', initrd.read_bytes())]:
        (work / path).write_bytes(data + b'\0' * (-len(data) % 512))


def cold_result(path, arch, rule, live, observed_boots):
    text = path.read_text(errors='replace')
    events = records(text, 'HARNESS ')
    require([e['event'] for e in events] == ['cold_boot', 'dispatch', 'isolation', 'cold_completed'],
            'incomplete cold boot')
    boot, dispatch, isolation, final = events
    boot_id = boot['boot_id']
    require(boot['pid'] == 1 and boot['cores'] == 1 and boot['arch'] == arch and boot_id
            and boot_id not in observed_boots and all(e['boot_id'] == boot_id for e in events),
            'cold process/boot identity')
    observed_boots.add(boot_id)
    require(boot['rule'] == dispatch['rule'] == final['rule'] == rule, 'cold boot entry')
    filename = '/FIRST.KRN' if rule == 'oldest' else '/NEXT.KRN'
    loader = 'Loading ' if arch == 'x86_64' else 'Retrieving file: '
    require(loader + filename in text and re.findall(r'UCHC active scheduler text ([a-f0-9]{64})', text) == [live],
            'bootloader selection or running native instructions differ')
    require(isolation['observed'] == 'child SIGSEGV, parent byte 0x51', 'cold isolation')
    pairs = dispatch['pairs']
    orders = Counter({''.join(p): 3 for p in itertools.permutations('ABC')})
    require(Counter(wake for wake, _ in pairs) == orders
            and all(run == (wake if rule == 'oldest' else wake[::-1]) for wake, run in pairs),
            'cold dispatch matrix differs')
    return {'rule': rule, 'file': filename, 'boot_id': boot_id, 'running_text_hex': live,
            'matched_trials': len(pairs), 'wake_CAB': dict(pairs)['CAB']}


def probe_archive(initrd, target):
    def entry(name, mode, data):
        fields = [1, mode, 0, 0, 1, 0, len(data), 0, 0, 0, 0, len(name) + 1, 0]
        header = b'070701' + b''.join(f'{v:08x}'.encode() for v in fields) + name.encode() + b'\0'
        return header + b'\0' * (-len(header) % 4) + data + b'\0' * (-len(data) % 4)
    base = initrd.read_bytes()
    overlay = entry('denied_init', 0o100755, (TOOLS / 'denied_init.py').read_bytes()) + entry('TRAILER!!!', 0, b'')
    target.write_bytes(base + b'\0' * (-len(base) % 4) + gzip.compress(overlay, mtime=0))


def denied_result(path, stage):
    text = path.read_text(errors='replace')
    events = records(text, 'HARNESS ')
    before = ['boot', 'dispatch', 'isolation', 'rebuilt'] + (['reboot'] if stage == 'reboot' else [])
    names = [e['event'] for e in events]
    require(names[:len(before) + 1] == before + ['transition_failed']
            and names[len(before) + 1:] and set(names[len(before) + 1:]) == {'pid1_alive'},
            'denial sequence failed')
    failed = events[len(before)]
    boot_id = events[0]['boot_id']
    require(failed['pid'] == 1 and failed['stage'] == stage and failed['errno'] == 1
            and failed['errno_name'] == 'EPERM' and failed['boot_id'] == boot_id
            and failed['kexec_loaded'] == ('1' if stage == 'reboot' else '0')
            and all(not int(failed[key], 16) & (1 << 22) for key in ('cap_eff', 'cap_prm', 'cap_bnd')),
            'denial at wrong boundary')
    witness, = records(text, 'WITNESS ')
    require(witness['parent'] == 1 and witness['boot_id'] == boot_id and witness['reaped_child'] > 1
            and all(e['pid'] == 1 and e['boot_id'] == boot_id and e['stage'] == stage
                    for e in events[len(before) + 1:])
            and 'Kernel panic' not in text and 'HARNESS_FAILURE' not in text, 'PID 1 liveness failed')
    return {'stage': stage, 'boot_id': boot_id, 'errno': 'EPERM', 'staged': failed['kexec_loaded'],
            'reaped_child': witness['reaped_child'], 'qmp_shutdown': 'host-qmp-quit'}


@contextmanager
def attempt(out, arch):
    # Retain previous attempts and keep unrelated files in their original location.
    out.mkdir(parents=True, exist_ok=True)
    fd = os.open(out, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        marker = out / 'attempt.json'
        phases = ('builder', 'before-grant', 'after-denial', 'after-grant', 'deny-load', 'deny-enter')
        suffixes = ('serial.log', 'firmware.log', 'qmp.jsonl', 'host.json', 'stderr.log')
        owned = [marker, out / 'summary.json']
        owned.extend(out / f'{phase}.{suffix}' for phase in phases for suffix in suffixes)
        existing = [p for p in owned if os.path.lexists(p)]
        if existing:
            if not marker.is_file() or json.loads(marker.read_text()).get('runner') != 'uchc-cold/1':
                raise FileExistsError(f'Unrecognized files in reserved output paths at {out}; use a fresh directory')
            archive = Path(tempfile.mkdtemp(prefix='previous-', dir=out))
            for p in existing:
                p.rename(archive / p.name)
        put_json(marker, {'runner': 'uchc-cold/1', 'arch': arch, 'start_utc': datetime.now(timezone.utc).isoformat()})
        yield
    finally:
        os.close(fd)


def qualify(arch, images, out):
    first = images / arch / 'first.kernel'
    initial = first.with_name('first.json')
    initrd = images / (arch + '.cpio.gz')
    source = json.loads(initial.read_text())
    meta = source['meta']
    require(meta['arch'] == arch and DIGEST(first.read_bytes()) == meta['sha256']
            and DIGEST(initrd.read_bytes()) == meta['initrd_sha256'], 'input identity')
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        reset_disk(work, meta, first, initrd)
        volume = work / 'boot.disk'
        initial_volume = provision(arch, volume, first, initial, initrd)
        warm = machine(arch, work, out, 'builder', direct=(first, initrd, 'rdinit=/init'))
        disk = work / 'guest.disk'
        receipt = verify(arch, first, source, initrd, disk, warm)
        seen = set(receipt['boot_ids'])
        cold = {}
        def observe(phase, idx):
            path = machine(arch, work, out, phase, volume=volume)
            cold[phase] = cold_result(path, arch, ('oldest', 'newest')[idx],
                                      receipt['running_text_hex'][idx], seen)

        observe('before-grant', 0)
        # The fixture is the consenting operator of the freshly provisioned temporary volume.
        grant = {'arch': arch, 'candidate_sha256': receipt['successor_sha256'],
                 'volume_sha256': initial_volume['volume_sha256']}
        # Falsify one real successor dispatch while preserving the valid operator grant.
        altered = work / 'altered.log'
        raw = warm.read_text()
        changed = raw.replace('["ABC", "CBA"]', '["ABC", "ABC"]', 1)
        require(changed != raw, 'missing successor trial for negative control')
        altered.write_text(changed)
        rejections = {}
        for case, authority, evidence in [('missing_grant', None, warm),
                                          ('wrong_kernel', dict(grant, candidate_sha256='0' * 64), warm),
                                          ('false_dispatch', grant, altered)]:
            try:
                promote(arch, volume, first, initial, initrd, disk, evidence, authority)
            except ValueError as exc:
                rejections[case] = str(exc)
            else:
                raise ValueError(f'{case}: invalid promotion succeeded')
            require(digest(volume) == initial_volume['volume_sha256'], 'denied volume mutated')
        observe('after-denial', 0)
        updated = promote(arch, volume, first, initial, initrd, disk, warm, grant)
        require(updated['default'] == 'newest' and updated['kernel_sha256'] == receipt['successor_sha256']
                and updated['volume_sha256'] == digest(volume)
                and updated['volume_sha256'] != initial_volume['volume_sha256'], 'promotion receipt')
        observe('after-grant', 1)
        alternate = work / 'probe.gz'
        probe_archive(initrd, alternate)
        denials = []
        for probe, stage in [('load', 'kexec_file_load'), ('enter', 'reboot')]:
            reset_disk(work, meta, first, initrd)
            path = machine(arch, work, out, 'deny-' + probe, deny=True,
                           direct=(first, alternate, 'rdinit=/denied_init probe_stage=' + probe))
            denials.append(denied_result(path, stage))
        result = {'arch': arch, 'warm_verification': receipt, 'original_volume': initial_volume,
                  'refusals': rejections, 'fixture_grant': grant, 'promotion': updated,
                  'cold_boots': cold, 'privilege_denials': denials}
        put_json(out / 'summary.json', result)
        return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('arch', choices=['x86_64', 'aarch64'])
    parser.add_argument('--images', type=Path, default=KIT / 'images')
    parser.add_argument('--output', type=Path, default=KIT / 'results' / 'cold')
    args = parser.parse_args()
    output = args.output.resolve() / args.arch
    with attempt(output, args.arch):
        qualify(args.arch, args.images.resolve(), output)

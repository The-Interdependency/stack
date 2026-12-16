"""Provision a VM boot volume or atomically promote an operator-authorized guest kernel.

Run this on the host after the builder QEMU process has exited. Keep the volume
directory and operator grants host-owned and attach the volume read-only to guests.
Use --help for command arguments. A JSON grant supplied by the invoking operator
binds arch, volume_sha256 (current boot medium) and candidate_sha256 (new kernel).
"""

import argparse
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import struct
import subprocess
import tempfile

from validate import read_disk, verify


ARCHES = ('x86_64', 'aarch64')
SECTOR = 512
PARTITION_START = 2048
OFFSET = PARTITION_START * SECTOR


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def config_path(arch):
    return '/syslinux.cfg' if arch == 'x86_64' else '/extlinux/extlinux.conf'


def config(arch, promoted):
    default = 'newest' if promoted else 'oldest'
    console = 'ttyS0' if arch == 'x86_64' else 'ttyAMA0'
    directive = 'KERNEL' if arch == 'x86_64' else 'LINUX'
    lines = ['SERIAL 0 115200'] if arch == 'x86_64' else []
    lines += ['DEFAULT ' + default, 'PROMPT 0', 'TIMEOUT 10']
    entries = [('oldest', 'FIRST.KRN')]
    if promoted:
        entries.insert(0, ('newest', 'NEXT.KRN'))
    for rule, filename in entries:
        lines += ['LABEL ' + rule, f'  {directive} /{filename}', '  INITRD /INITRD.GZ',
                  f'  APPEND console={console},115200 rdinit=/init panic=-1 nokaslr loglevel=6 uchc.cold={rule}']
    return ('\n'.join(lines) + '\n').encode()


def fat_device(image):
    return f'{image}@@{OFFSET}'


def copy_to_fat(device, source, destination):
    subprocess.run(['mcopy', '-o', '-i', device, source, '::' + destination], check=True)


def extract(volume, destination, name):
    subprocess.run(['mcopy', '-o', '-i', fat_device(volume), '::' + name, destination], check=True)


def inspect_volume(arch, volume, temp, images, config_bytes):
    # Read via the filesystem on the finished disk, including its partition offset.
    readback = temp / 'readback'
    for name, checksum in images.items():
        extract(volume, readback, '/' + name)
        if digest(readback) != checksum:
            raise ValueError(f'boot volume readback differs for {name}')
    extract(volume, readback, config_path(arch))
    if readback.read_bytes() != config_bytes:
        raise ValueError('bootloader configuration differs')


@contextmanager
def transaction(volume):
    if volume.is_symlink():
        raise ValueError('boot volume must be a regular host file')
    # The directory inode remains stable across replacements. Both commands take
    # the same lock, including provisioning before the first volume inode exists.
    parent = os.open(volume.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(parent, fcntl.LOCK_EX)
        if os.path.lexists(volume) and not stat.S_ISREG(volume.lstat().st_mode):
            raise ValueError('boot volume must be a regular host file')
        with tempfile.TemporaryDirectory(prefix='.uchc-boot-', dir=volume.parent) as temp:
            yield Path(temp), parent
    finally:
        os.close(parent)


def original_inputs(arch, first, initial, initrd, temp):
    if arch not in ARCHES:
        raise ValueError('unsupported architecture')
    receipt = json.loads(initial.read_bytes())
    meta = receipt['meta']
    if meta['arch'] != arch or meta['rule'] != 'oldest' or meta['generation'] != 0:
        raise ValueError('initial receipt does not describe this machine and original policy')
    checksums = {}
    for name, source, key in [('FIRST.KRN', first, 'sha256'), ('INITRD.GZ', initrd, 'initrd_sha256')]:
        dest = temp / name
        shutil.copyfile(source, dest)
        checksums[name] = digest(dest)
        if checksums[name] != meta[key]:
            raise ValueError(f'input differs from initial receipt for {name}')
    return receipt, checksums


def build_original(arch, temp):
    root = Path(os.environ.get('BOOT_ROOT', '/usr'))
    partition = temp / 'partition'
    first = temp / 'FIRST.KRN'
    initrd = temp / 'INITRD.GZ'
    # Reserve space for the equal-length successor plus FAT tables and bootloader.
    payload = first.stat().st_size * 2 + initrd.stat().st_size
    mib = 1024 * 1024
    size = max(96, (payload + payload // 8) // mib + 8) * mib
    with partition.open('wb') as stream:
        stream.truncate(size)
    subprocess.run(['mkfs.fat', '-F', '32', '-h', str(PARTITION_START), '-n', 'UCHCBOOT', partition],
                   check=True, stdout=subprocess.DEVNULL)
    if arch == 'x86_64':
        subprocess.run(['syslinux', '--install', partition], check=True)
        copy_to_fat(partition, root / 'lib/syslinux/modules/bios/ldlinux.c32', '/ldlinux.c32')
    else:
        subprocess.run(['mmd', '-i', partition, '::/extlinux'], check=True)
    cfg = temp / 'config'
    cfg.write_bytes(config(arch, False))
    copy_to_fat(partition, cfg, config_path(arch))
    copy_to_fat(partition, first, '/FIRST.KRN')
    copy_to_fat(partition, initrd, '/INITRD.GZ')

    mbr = bytearray(SECTOR)
    if arch == 'x86_64':
        bootstrap = (root / 'lib/syslinux/mbr/mbr.bin').read_bytes()
        if not 0 < len(bootstrap) <= 446:
            raise ValueError('invalid size for MBR bootstrap')
        mbr[:len(bootstrap)] = bootstrap
    chs = bytes.fromhex('feffff')  # LBA-addressed FAT32 partition
    mbr[446:462] = struct.pack('<B3sB3sII', 0x80, chs, 0x0c, chs, PARTITION_START, size // SECTOR)
    mbr[510:] = bytes.fromhex('55aa')
    image = temp / 'volume'
    with image.open('xb') as dest, partition.open('rb') as source:
        dest.write(mbr)
        dest.seek(OFFSET)
        shutil.copyfileobj(source, dest)
    return image


def publish(arch, volume, image, parent, kernel_sha256, create):
    checksum = digest(image)
    image.chmod(0o600)
    with image.open('rb') as stream:
        os.fsync(stream.fileno())
    if create:
        os.link(image, volume)  # atomic create, including against a pre-existing target
    else:
        os.replace(image, volume)
    try:
        os.fsync(parent)
    except OSError as exc:
        raise OSError(f'boot volume installed ({checksum}); directory durability unconfirmed: {exc}') from exc
    return {'arch': arch, 'default': 'oldest' if create else 'newest',
            'kernel_sha256': kernel_sha256, 'volume_sha256': checksum,
            'status': 'provisioned' if create else 'promoted'}


def provision(arch, volume, first, initial, initrd):
    with transaction(volume) as (temp, parent):
        if volume.exists():
            raise FileExistsError(f'volume already provisioned: {volume}')
        _, images = original_inputs(arch, first, initial, initrd, temp)
        image = build_original(arch, temp)
        inspect_volume(arch, image, temp, images, config(arch, False))
        return publish(arch, volume, image, parent, images['FIRST.KRN'], create=True)


def check_grant(arch, grant):
    keys = {'arch', 'candidate_sha256', 'volume_sha256'}
    if not isinstance(grant, dict) or set(grant) != keys or grant['arch'] != arch:
        raise ValueError('host authorization missing or wrong architecture')
    for key in ('candidate_sha256', 'volume_sha256'):
        if not isinstance(grant[key], str) or not re.fullmatch('[0-9a-f]{64}', grant[key]):
            raise ValueError('invalid authorization digest: ' + key)


def read_operator_grant(path):
    # Check the opened inode itself. The privileged CLI must not accept a
    # guest-owned or shared-writable file as the operator's authorization.
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as stream:
        info = os.fstat(stream.fileno())
        if (not stat.S_ISREG(info.st_mode) or info.st_uid not in (0, os.geteuid())
                or info.st_mode & (stat.S_IWGRP | stat.S_IWOTH)):
            raise ValueError('grant must be a regular file controlled by the host operator')
        return json.load(stream)


def promote(arch, volume, first, initial, initrd, guest_disk, warm_log, grant):
    check_grant(arch, grant)
    with transaction(volume) as (temp, parent):
        image = temp / 'volume'
        shutil.copyfile(volume, image)
        if digest(image) != grant['volume_sha256']:
            raise ValueError('authorization is stale or refers to another active volume')
        receipt, images = original_inputs(arch, first, initial, initrd, temp)
        inspect_volume(arch, image, temp, images, config(arch, False))
        # Verification and publication consume the same private snapshots, even
        # if an input path is changed after the snapshot is taken.
        disk = temp / 'guest-output'
        log = temp / 'warm.log'
        shutil.copyfile(guest_disk, disk)
        shutil.copyfile(warm_log, log)
        result = verify(arch, temp / 'FIRST.KRN', receipt, temp / 'INITRD.GZ', disk, log)
        if grant['candidate_sha256'] != result['successor_sha256']:
            raise ValueError('verified guest kernel differs from host authorization')
        with disk.open('rb') as stream:
            _, successor = read_disk(stream)
        kernel = temp / 'NEXT.KRN'
        kernel.write_bytes(successor)
        images['NEXT.KRN'] = result['successor_sha256']
        copy_to_fat(fat_device(image), kernel, '/NEXT.KRN')
        cfg = temp / 'config'
        cfg.write_bytes(config(arch, True))
        copy_to_fat(fat_device(image), cfg, config_path(arch))
        inspect_volume(arch, image, temp, images, cfg.read_bytes())
        return publish(arch, volume, image, parent, result['successor_sha256'], create=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    for command in ('provision', 'promote'):
        sub = commands.add_parser(command)
        sub.add_argument('--arch', choices=ARCHES, required=True)
        paths = {'volume': 'Host-owned boot volume, attached read-only to the VM.',
                 'first': 'Original kernel image.', 'initial': 'Trusted first.json build receipt.',
                 'initrd': 'Original initramfs.'}
        if command == 'promote':
            paths.update({'guest-disk': 'Output disk of a completed, powered-off guest.',
                          'warm-log': 'Host-captured serial log of the two verified warm boots.',
                          'grant': 'Operator-supplied host JSON with arch, volume_sha256 and candidate_sha256.'})
        for name, help_text in paths.items():
            sub.add_argument('--' + name, type=Path, required=True, help=help_text)
    args = vars(parser.parse_args())
    command = args.pop('command')
    try:
        if command == 'promote':
            args['grant'] = read_operator_grant(args['grant'])
            receipt = promote(**args)
        else:
            receipt = provision(**args)
        print(json.dumps(receipt, sort_keys=True))
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f'{command}: {exc}\n')


if __name__ == '__main__':
    main()

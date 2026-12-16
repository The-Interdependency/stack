# Two kernels rebuilt by their running harness

A standalone harness assembled Linux-based kernels for x86-64 and ARM64 from Linux 6.12.12 and Zephyr 4.1.0. The first image for each machine was assembled on the build host. Each guest then ran the harness as PID 1, changed the equal-priority wakeup rule, used UCHC to select and compile its replacement, wrote a complete bootable successor to its virtual disk, and rebooted into those bytes using the Linux kexec system call. Each machine used a single uninterrupted QEMU process and one virtual CPU.

## Observations

| Wake order | First kernel, both architectures | Guest-built successor, both architectures |
|---|---|---|
| A B C | A B C | C B A |
| C A B | C A B | B A C |
| B A C | B A C | C A B |

Three distinct Linux processes ran with SCHED_FIFO priority 20 and blocked on separate pipes. The harness verified their blocked states, raised its own priority to 60, woke all three in a known order, then blocked. Each worker wrote its own identity to the observation pipe as soon as it ran. The harness exercised all six permutations three times per boot. All 72 observations matched the requested policy. This experiment deliberately changes ordinary tail placement for equal-priority real-time wakeups. It does not establish starvation freedom, throughput, or multicore behavior.

The kernel printed 32 bytes from its executing scheduler function on each boot. Those bytes agreed with the assembler output and corresponding on-disk kernel. Both guests reported new boot IDs after kexec. The root filesystem and observer were byte-identical across the two boots of each machine. As a separate memory-isolation check, a child tried to read a page mapped only in its parent, faulted with SIGSEGV, and the parent retained its byte.

In separate cold boots, changing only the policy label told each guest to expect newest-first. All 18 observations on each architecture remained oldest-first and the harness reported the mismatch. A source control renamed the Zephyr function and recovered exactly the same machine code. Replacing its implementation with the opposite operation made the compiler refuse the newest-first request.

## Promote a guest-built kernel for cold boot

The host provisions a boot disk with the original kernel as its default. The
guest writes its candidate to a separate scratch disk. After the builder exits,
the host can independently replay its verification and promote the exact image
authorized by the operator. The resulting Syslinux (x86-64) or U-Boot extlinux
(ARM64) configuration makes the successor the default on subsequent cold boots
and retains the original as a selectable entry.

Run these commands from this directory on the trusted Linux host using the
images produced by `tools/qualify.sh`. Use a host-owned directory for the boot
volume, original inputs, captured serial log and operator authorization. The
guest receives read-only access to the boot volume. The operator invoking the
CLI supplies authorization through the host's file permissions. The grant is
ordinary JSON in a regular file owned by the operator or root, with group and
other write permission disabled. Its digests bind the decision to specific bytes.

```sh
arch=x86_64  # or aarch64
first=images/$arch/first.kernel
initial=images/$arch/first.json
rd=images/$arch.cpio.gz
volume=images/$arch/boot.disk
python3 tools/boot_volume.py provision --arch "$arch" --volume "$volume" \
  --first "$first" --initial "$initial" --initrd "$rd"
python3 replay.py "$arch" --output results
```

The provision receipt gives the current `volume_sha256`. Verify the candidate
in `results/$arch.json`, then place the approved values in a host-controlled
`grant.json`. The three fields are `arch`, `volume_sha256` (the installed boot
disk), and `candidate_sha256` (the approved successor kernel). Apply it with:

```sh
python3 tools/boot_volume.py promote --arch "$arch" --volume "$volume" \
  --first "$first" --initial "$initial" --initrd "$rd" \
  --guest-disk "results/$arch-guest.disk" --warm-log "results/$arch.log" \
  --grant grant.json
```

Promotion verifies private snapshots of the guest output and boot log, checks
the executing scheduler bytes and all worker orders, and reads the kernel,
initramfs and configuration back from the staged boot filesystem. It atomically
replaces the active volume and returns its new digest. A missing or stale grant,
wrong candidate or failed verification preserves the current default. A reused
grant is rejected as stale. Keep the boot disk attached
read-only as the firmware's boot device. A normal cold start supplies no QEMU
`-kernel`, `-initrd` or `-append` override. Run
`python3 tools/qualify_cold.py "$arch" --images images --output results/cold`
to exercise the complete workflow on a disposable volume.

## Observe a denied reboot

When Linux denies kernel loading, entry into a staged kernel, or poweroff, PID 1
records the operation, errno, boot ID, capability masks and whether a kernel is
staged. It stays in the running guest, sleeping between signals, reaping children
and periodically emitting a liveness record. The authorized host can stop that
guest through QEMU. The qualification removes the actual boot capability before
load and again in a separate guest after staging, before entry. In each case a
child witnesses the reaper and the host records its own termination request.

The CI artifacts include the firmware/serial output, QMP events, launch arguments,
process exit records and an architecture-specific summary in `results/cold/`.
The loader filename, live scheduler instructions and worker observations provide
three checks of what a cold boot actually ran. The [captured two-machine
run](evidence/cold-boot/) includes the observed process orders and privilege
denials. Each architecture kept oldest-first for 18 original and 18 post-refusal
trials, then ran newest-first in all 18 post-promotion trials. Both denied
operations on each machine ended with a host-observed live PID 1.

## What the harness builds

Linux supplies the boot and memory-management code, processes, drivers, context switching and real-time priority queues. A small kernel change in `tools/prepare_linux.py` connects a reserved native function to the real run queue in `__enqueue_rt_entity`. Linux's explicit head-placement cases retain their existing path. Zephyr supplies the bodies of the doubly linked list operations. The Linux and Zephyr node layouts are checked for this 64-bit binding. The Linux caller holds the queue lock.

For each build, `src/composer.py` reads the Zephyr source, parses the supported pointer loads and stores, and constructs each candidate and the requested policy with the published UCHC record encoder. It serializes and reopens the native graphs using the pinned UCNS implementation. It simulates the recovered instructions against the requested queue behavior, selects the unique qualifying function, emits target assembly and invokes GNU as. The two backends were written for this experiment. The guest actually assembles the successor inside its own runtime.

The final link puts the emitted code in a 128-byte function slot located using the kernel's symbol and load maps. It reuses the rest of the already-compiled Linux core. On x86-64 it also rebuilds the bzImage's gzip member and boot checksum. The ARM64 target uses a Linux Image. The initial assembly is host-native for x86 and cross-assembled for ARM. Neither guest receives a prebuilt successor. The two successor files in the original replay bundle were extracted from the guests' writable disks after they completed the test.

## Rebuild and boot from this checkout

On native x86-64 or ARM64 Debian 13, install the packages listed in the
[workflow](../../../.github/workflows/uchc-kernel-reboot.yml) and run from this directory:

```sh
bash tools/qualify.sh
```

The command rebuilds the Linux core from the hash-verified source archive,
packs a guest filesystem using the native Debian Python and assembler, boots
it, and runs the mislabeled-kernel and donor controls. It writes boot inputs
under `images/` and both serial traces and the guest-produced kernel under
`results/`. The CI matrix publishes those files for each machine. Each fresh
build checks its own running bytes, boot IDs and observed process orders.
The original capture used the CPython distribution recorded in SOURCES.md.

## Replay the original boots

For the original replay bundle (SHA-256 `3e31cea437ed86f3a830f3280146dbc14be3399d46c8c7538ebfd4bda2559f9a`), extract the ZIP and run the following from its `uchc-kernel` directory on Linux with Python 3.12 or later, QEMU system emulation for x86 and ARM, and standard QEMU firmware installed. The observed runs used QEMU 10.0.13 with software emulation. KVM is optional. The script uses a fresh temporary file as the guest disk and disables guest networking.

```sh
python3 replay.py both --output replay-results
python3 replay.py both --control --output replay-results
```

For a nonstandard QEMU installation, set `QEMU_DATA_DIR` to its data directory and `QEMU_BIOS` to its x86 SeaBIOS image. The ARM machine is QEMU virt with a Cortex-A57 CPU and GICv2. The x86 machine is QEMU pc. Each guest receives 768 MiB RAM.

## Reassemble the policy against the original images

From the extracted original replay bundle, the following commands on x86-64 Linux call native or cross-target GNU binutils. They clear the scheduler slot, assemble it from source and UCHC records, reconstruct each image, and check every byte against the recorded boot image. Each output path must be new.

```sh
python3 tools/reassemble.py x86_64 oldest x86-first
python3 tools/reassemble.py x86_64 newest x86-next
python3 tools/reassemble.py aarch64 oldest arm-first --as aarch64-linux-gnu-as
python3 tools/reassemble.py aarch64 newest arm-next --as aarch64-linux-gnu-as
python3 tools/donor_control.py
```

For a fresh Linux core build, extract the upstream tarball identified in SOURCES.md and run the following on a Linux kernel build host with GNU tools and an aarch64-linux-gnu cross-compiler. The saved configs are under `evidence/`. Linux build numbers and build metadata can change a full rebuild's hash. Exact initial and guest-generated binaries and their SHA-256 values accompany the traces.

```sh
python3 tools/prepare_linux.py linux-6.12.12
bash tools/build-linux.sh x86_64 linux-6.12.12 build-x86
bash tools/build-linux.sh arm64 linux-6.12.12 build-arm
python3 tools/first_image.py x86_64 build-x86 as new-x86 images/x86_64.cpio.gz
python3 tools/first_image.py aarch64 build-arm aarch64-linux-gnu-as new-arm images/aarch64.cpio.gz
```

The system-emulation traces, seed configurations, per-target verification summaries, deliberately failed label controls and original Linux scheduling source are in `evidence/`. `tools/initramfs.py` builds the guest runtime from CPython, its system libraries, GNU as and the UCHC/UCNS source. See SOURCES.md for inputs. The guest filesystem includes the actual harness code used in the recorded runs.

**hmmm** — This demonstrates one operational kernel composition on two declared machine profiles. Booting unknown boards, discovering drivers and compiler bindings automatically, rebuilding all of Linux in the guest, and integration with the production A0 inference engine remain open.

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

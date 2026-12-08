#!/bin/bash
set -eu
arch=$1
src=$(realpath "$2")
out=$(realpath -m "$3")
jobs=${4:-4}
mkdir -p "$out"
args=(-C "$src" "O=$out" "ARCH=$arch")
if [ "$arch" = arm64 ]; then args+=(CROSS_COMPILE=aarch64-linux-gnu-); fi
make "${args[@]}" allnoconfig
cfg=("$src/scripts/config" --file "$out/.config")
for opt in 64BIT KEXEC_FILE RELOCATABLE EXPERT PRINTK PRINTK_TIME TTY MULTIUSER POSIX_TIMERS HIGH_RES_TIMERS FUTEX EPOLL SHMEM TMPFS BLK_DEV_INITRD RD_GZIP BINFMT_ELF BINFMT_SCRIPT COREDUMP BLOCK BLK_DEV DEVTMPFS DEVTMPFS_MOUNT PROC_FS SYSFS SYSCTL TTY SERIAL_EARLYCON VIRTIO_MENU VIRTIO VIRTIO_BLK UNIX98_PTYS FILE_LOCKING FPU KALLSYMS RANDOMIZE_KSTACK_OFFSET_DEFAULT_ON; do "${cfg[@]}" -e "$opt"; done
if [ "$arch" = x86_64 ]; then
 for opt in HYPERVISOR_GUEST PVH PCI PCI_DIRECT PCI_MMCONFIG ACPI VIRTIO_PCI SERIAL_8250 SERIAL_8250_CONSOLE ISA_DMA_API X86_LOCAL_APIC UNWINDER_FRAME_POINTER; do "${cfg[@]}" -e "$opt"; done
 "${cfg[@]}" -d UNWINDER_ORC -d X86_KERNEL_IBT
else
 for opt in ARCH_VIRT ARM_AMBA SERIAL_AMBA_PL011 SERIAL_AMBA_PL011_CONSOLE IRQCHIP ARM_GIC ARM_ARCH_TIMER VIRTIO_MMIO; do "${cfg[@]}" -e "$opt"; done
fi
"${cfg[@]}" -e CC_OPTIMIZE_FOR_SIZE -d RANDOMIZE_BASE -d RT_GROUP_SCHED -d DEBUG_INFO -d DEBUG_KERNEL -d LTO -d WERROR --set-str LOCALVERSION '-uchc' -d LOCALVERSION_AUTO
make "${args[@]}" olddefconfig
target=bzImage
if [ "$arch" = arm64 ]; then target=Image; fi
make "${args[@]}" "KGZIP=$(realpath "$(dirname "$0")/kernel-gzip")" -j"$jobs" "$target"

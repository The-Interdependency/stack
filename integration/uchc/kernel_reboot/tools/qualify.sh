#!/bin/bash
# Build on native Debian 13. All boot and disk writes take place in QEMU.
set -euo pipefail
kit=$(cd "$(dirname "$0")/.." && pwd)
cd "$kit"
arch=$(uname -m)
case "$arch" in
  x86_64) linux_arch=x86_64 ;;
  aarch64) linux_arch=arm64 ;;
  *) echo "Unsupported machine: $arch" >&2; exit 2 ;;
esac
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p images
archive="$work/linux-6.12.12.tar.xz"
curl --fail --location --retry 3 --output "$archive" https://cdn.kernel.org/pub/linux/kernel/v6.x/linux-6.12.12.tar.xz
echo "e98942d17ef7063b3f2d6d7692bf24899e2e021cf832d19b55308ec8e8e08eff  $archive" | sha256sum --check
tar -xf "$archive" -C "$work"
python3 tools/prepare_linux.py "$work/linux-6.12.12"
bash tools/build-linux.sh "$linux_arch" "$work/linux-6.12.12" "$work/build" "$(nproc)"
python3 tools/initramfs.py "$arch" /usr / "images/$arch.cpio.gz"
python3 tools/first_image.py "$arch" "$work/build" as "images/$arch" "images/$arch.cpio.gz"
python3 replay.py "$arch" --output results
python3 replay.py "$arch" --control --output results
python3 tools/donor_control.py --arch "$arch"
python3 -m unittest discover -s tools -p 'test_*.py'
python3 tools/qualify_cold.py "$arch" --images images --output results/cold

# Build inputs

| Input | Version and source |
|---|---|
| Linux core and real-time scheduler | [Linux 6.12.12 source archive](https://cdn.kernel.org/pub/linux/kernel/v6.x/linux-6.12.12.tar.xz), archive SHA-256 `e98942d17ef7063b3f2d6d7692bf24899e2e021cf832d19b55308ec8e8e08eff`. The original rt.c and the script that applies the change accompany the binaries. |
| Zephyr list operations | [dlist.h at Zephyr 4.1.0](https://github.com/zephyrproject-rtos/zephyr/blob/7823374e872145b5bd018bfe447839eb36042611/include/zephyr/sys/dlist.h), SHA-256 `046ee271dd8559cb277a7af7d74dedbf587f0eee73cf9aa9b025595b31905ef3`. The complete input header is in parts/. |
| UCHC | [The-Interdependency/uchc](https://github.com/The-Interdependency/uchc/tree/01ca7d87cfcb4443d60261f28a46cc863aeaf910), 0.2.0a13 release source. The exact record and halving modules used are in build_deps/. |
| UCNS | [The-Interdependency/ucns](https://github.com/The-Interdependency/ucns/tree/1edfa593ae9d8c9ad394b5462638bcc717f99fbd), four native modules validated by the UCHC implementation at runtime. |
| Guest Python | [python-build-standalone release 20251014](https://github.com/astral-sh/python-build-standalone/releases/tag/20251014), CPython 3.13.9, GNU/Linux install_only_stripped archives for x86_64 and aarch64. |
| Build and guest assembler | Debian 13, GCC 14.2.0, binutils 2.44. Native and cross-assembler binaries came from Debian packages. Guest C runtime and assembler dependencies are the target GNU/Linux system libraries. |
| VM execution | Debian QEMU 10.0.13 with TCG, a pc/SeaBIOS machine for x86-64 and a virt machine for ARM64. |

License and attribution records for the source and runtime dependencies are supplied in `parts/`, `build_deps/` and `notices/`.

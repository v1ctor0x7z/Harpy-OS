# HARPY Native Kernel — initial toolchain decision

**Target:** amd64  
**Build environment:** Debian 13 Trixie  
**Status:** primary compiler/linker versions selected for the engineering baseline; immutable container and full dependency lock remain Phase 3 gates.

## Compiler and linker selection

| Component | Selected baseline | Role |
|---|---|---|
| C compiler | Debian `gcc-14` 14.2.0-19 | primary kernel compiler |
| C++ compiler | Debian `g++-14` 14.2.0-19 | host tools where required |
| Assembler/linker | Debian `binutils` 2.44-3 | primary GNU assembler/linker |
| Alternative compiler | Debian `clang-19` 1:19.1.7-3+b1 | optional comparison build; not primary |
| Build host | Debian 13 Trixie amd64 | initial target |
| Cross compilation | out of scope | amd64 first |

Debian Trixie package references:
- https://packages.debian.org/trixie/amd64/gcc-14
- https://packages.debian.org/trixie/amd64/binutils
- https://packages.debian.org/trixie/amd64/clang-19
- https://www.debian.org/releases/trixie/release-notes.en.pdf

## Required engineering build dependencies

At minimum: gcc-14, g++-14, binutils, make, bc, bison, flex, libelf-dev, libssl-dev, dwarves/pahole, perl, python3, rsync, cpio, xz-utils, zstd, kmod, fakeroot, and dpkg-dev.

Before the first build, the pipeline must additionally pin:
- Debian snapshot timestamp and repository Release/InRelease metadata;
- container image digest (not a floating tag alone);
- exact versions of every installed build dependency;
- `dpkg-query -W` output;
- `gcc --version`, `ld --version`, `make --version`, and `pahole --version`;
- architecture, environment variables, locale, timezone, and build flags.

This is a selected baseline toolchain, not yet a fully reproducible container lock. The missing immutable environment details are explicit Phase 3 work, not silently assumed.

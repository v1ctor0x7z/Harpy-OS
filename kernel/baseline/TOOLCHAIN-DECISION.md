# HARPY Native Kernel — initial toolchain decision

**Target:** amd64  
**Build environment family:** Debian 13 Trixie  
**Status:** toolchain family selected; exact container digest and complete package lock remain a build-pipeline gate.

## Compiler selection

| Component | Selected baseline | Evidence / status |
|---|---|---|
| C compiler | Debian `gcc-14` 14.2.0-19 | Trixie package metadata |
| C++ compiler (host tools where required) | Debian `g++-14` 14.2.0-19 | same GCC source/package series |
| Alternative compiler for later comparison | Debian LLVM/Clang 19 | Debian 13 release notes list LLVM/Clang 19 as the default toolchain |
| Assembler/linker | Debian Trixie `binutils` | package must be version-locked in the container snapshot before build |
| Build host | Debian 13 Trixie amd64 | selected |
| Cross compilation | out of scope for first baseline | amd64 first |

References:
- https://packages.debian.org/trixie/gcc-14
- https://www.debian.org/releases/trixie/release-notes.en.pdf

## Build prerequisites to lock before compilation

The build image must install and record exact versions of at least: gcc-14, g++-14, binutils, make, bc, bison, flex, libelf-dev, libssl-dev, dwarves/pahole, perl, python3, rsync, cpio, xz-utils, zstd, kmod, and fakeroot/dpkg-dev for Debian packaging.

The build pipeline must capture:
- Debian snapshot timestamp and repository Release/InRelease metadata;
- container image digest (not a floating tag alone);
- `dpkg-query -W` output for all build dependencies;
- `gcc --version`, `ld --version`, `make --version`, and `pahole --version`;
- architecture, environment variables, locale, timezone, and build flags.

Do not call this toolchain fully reproducible until the image digest, repository snapshot, and exact package versions are pinned. The initial selection is a compatibility baseline, not yet a complete immutable toolchain lock.

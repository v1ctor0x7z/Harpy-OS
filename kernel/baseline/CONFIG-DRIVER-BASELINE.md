# HARPY Native Kernel — configuration and driver baseline

**Architecture:** amd64  
**Userspace:** Debian 13 Trixie  
**Source:** authenticated Linux 6.18.69  
**Purpose:** define the exact comparison method and initial compatibility inventory; this document does not claim drivers have been tested.

## Debian reference configuration

Use the configuration shipped inside the exact Debian signed kernel package, not a generic online `.config` and not the fragments under Debian's source tree as if they were the final merged configuration.

Package:
- `linux-image-6.12.122+deb13-amd64`
- Version: `6.12.122-1`
- Architecture: amd64

Debian documents that each official kernel image package includes the complete `.config` used for that image in `/boot/config-*`. Obtain the package through APT so the Debian archive metadata/signature chain is checked, extract it with `dpkg-deb -x`, and retain the exact package version and SHA-256 beside the extracted config.

Example:

```sh
apt-get download linux-image-6.12.122+deb13-amd64
dpkg-deb -x linux-image-6.12.122+deb13-amd64_6.12.122-1_amd64.deb debian-kernel-root
find debian-kernel-root/boot -maxdepth 1 -type f -name 'config-*' -print
```

Reference: https://sources.debian.org/src/linux/6.12.94-1~bpo12%2B1/debian/README.Debian/

## HARPY config derivation

1. Verify and unpack the locked Linux 6.18.69 source archive.
2. Copy the exact Debian package's `/boot/config-*` to a retained `debian-amd64.config` reference.
3. Copy it to the native source tree as `.config`.
4. Run `make olddefconfig` using the selected Debian Trixie toolchain to resolve symbols added, removed, or changed by upstream 6.18.69.
5. Save the resulting `harpy-native-amd64.config` with source commit, package provenance, toolchain versions, and build environment metadata.
6. Run `scripts/harpy-kernel-config-diff.sh debian-amd64.config harpy-native-amd64.config`.
7. Review every changed security, storage, filesystem, network, graphics, input, virtualization, power-management, and debug symbol. No config difference is automatically accepted as hardening.

The actual config files and reviewed diff are generated in Phase 3 when the source tree and exact Debian package are staged together. They are not fabricated or checked in from an unrelated host.

## Initial driver and subsystem compatibility inventory

| Area | Required coverage to evaluate | Evidence required before acceptance |
|---|---|---|
| Boot / virtual hardware | UEFI x86_64, ACPI, virtio | VM boot logs and device enumeration |
| Storage | NVMe, AHCI/SATA, virtio-blk, USB mass storage | root-device discovery, read/write, initramfs test |
| Filesystems | ext4, Btrfs, XFS, vfat/EFI | mount, fsck/recovery, initramfs availability |
| Networking | virtio-net plus common Intel/Realtek wired families | link, DHCP, IPv4/IPv6, suspend/resume |
| USB / input | xHCI, HID, USB keyboard/mouse | boot input and hotplug |
| Graphics | virtio-gpu for VM; Intel/AMD/NVIDIA paths by actual hardware | display manager, modesetting, suspend/resume |
| Wireless / Bluetooth | chipset-specific drivers and firmware | scan/connect, rfkill, reconnect |
| Audio | HDA, USB audio, common SoC/codec paths | playback/capture and device switching |
| Virtualization | KVM, virtio, vhost where applicable | guest launch and host modules |
| Power / thermal | ACPI, CPU frequency, thermal zones | idle/load, suspend/resume, thermal trip handling |

This is a test inventory, not a promise that every listed chipset is supported. A concrete hardware support matrix requires target device IDs and firmware inventory. Debian remains the fallback throughout the native-kernel validation cycle.

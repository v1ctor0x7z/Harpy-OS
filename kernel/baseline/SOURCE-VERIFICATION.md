# HARPY Native Kernel — source verification record

**Candidate:** Linux 6.18.69  
**Evaluation date:** 2026-12-19  
**Status:** identified, not yet cryptographically verified or frozen

## Source identity

| Field | Candidate value | Verification state |
|---|---|---|
| Upstream line | Linux stable 6.18.y | observed |
| Release | v6.18.69 | observed on kernel.org |
| Stable branch commit | `359caa91964a05083003897172d71d822cf93e98` | observed as release commit in stable-tree mirror |
| Source archive | https://cdn.kernel.org/pub/linux/kernel/v6.x/linux-6.18.69.tar.xz | published |
| Detached signature | https://cdn.kernel.org/pub/linux/kernel/v6.x/linux-6.18.69.tar.sign | published |
| SHA-256 | not recorded | pending |
| OpenPGP signature verification | not executed by this repository workflow | pending |
| Signer fingerprint and trust validation | not recorded | pending |
| Toolchain lock | not selected | pending |
| Kernel config and patch queue | not created | pending |

## Debian compatibility reference

- Distribution: Debian 13 Trixie.
- Architecture: amd64.
- Meta-package: `linux-image-amd64 6.12.122-1`.
- Resolved kernel package: `linux-image-6.12.122+deb13-amd64`.
- Preserve this Debian line as fallback; do not replace or remove it.

Reference: https://packages.debian.org/trixie/amd64/linux-image-amd64

## Required source verification procedure

Run this only in a clean, disposable source-verification environment with the official kernel.org release-signing keys obtained and validated according to kernel.org guidance:

1. Download the archive, detached signature, and official checksum publication over HTTPS.
2. Verify the checksum publication's signature and compare the archive SHA-256 with its listed digest.
3. Decompress the archive to a tar stream and verify the detached release signature against that stream, as documented at https://www.kernel.org/signature.html.
4. Record the complete signer fingerprint, key provenance, verification output, archive SHA-256, download URLs, and verification date.
5. Compare the extracted source tree identity with the stable release commit/tag. Do not substitute an unverified mirror or a branch tip that has advanced.
6. Store the evidence as build provenance; never place private keys in the repository.

Illustrative signature check after obtaining and validating the appropriate public key:

```sh
xz -cd linux-6.18.69.tar.xz | gpg --verify linux-6.18.69.tar.sign -
```

A successful signature check must be accompanied by independent signer-key validation. A “Good signature” from an untrusted or unverified key is not sufficient.

## Compatibility and freeze gates

- [ ] Source SHA-256 recorded and independently checked.
- [ ] Detached OpenPGP signature valid.
- [ ] Signer fingerprint and trust path reviewed.
- [ ] Release tag/commit/source-tree relationship confirmed.
- [ ] Debian Trixie build toolchain selected and pinned.
- [ ] Debian 6.12.122 config and package provenance captured.
- [ ] 6.18.69 config comparison reviewed by symbol and subsystem.
- [ ] Required amd64 storage/network/graphics/firmware drivers mapped.
- [ ] Distinct HARPY package/ABI naming reviewed.
- [ ] CVE and upstream stable-backport process defined.
- [ ] Reproducible build and VM boot/recovery evidence produced.

**No release build, installation, boot-default change, ISO integration, or production source lock is authorized by this record.**

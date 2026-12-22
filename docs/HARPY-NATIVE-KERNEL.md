# HARPY Native Kernel — Trust, Signing and PQC Architecture

**Status:** architecture decision and validation plan; no Native Kernel fork or custom kernel package is implemented.
**Release baseline:** Debian 13 Trixie amd64 kernel and signed boot chain.
**Experimental kernel candidate:** upstream Linux stable 7.3.y (initial source pin candidate: v7.3.10), subject to source-signature verification and reproducible build qualification.
**PQC target in kernel:** ML-DSA module signatures (FIPS 204), using upstream Linux support.
**Out of scope:** custom cryptographic primitives, replacing UEFI Secure Boot with an unsupported algorithm, or claiming that the kernel itself is encrypted with PQC.

## 1. Security decision

HARPY must maintain two separate kernel tracks:

1. **Release / recovery track:** continue using the Debian-signed kernel and Debian's supported Secure Boot components while the HARPY image, installer, storage recovery and boot chain are being validated.
2. **Experimental Native Kernel track:** build a separately versioned, reproducible upstream-stable kernel package with a narrowly scoped HARPY configuration. Enable ML-DSA module-signature verification only after the source baseline is confirmed to contain the upstream implementation and the complete signing/loading test suite passes.

The experimental kernel must never replace the known-good release/recovery kernel merely because it compiles. The boot menu must retain a tested fallback kernel until the new kernel has passed VM and physical-hardware validation.

**Key distinction:** a post-quantum signature on a kernel module protects that module's authenticity and integrity when the kernel verifies it. It does not retroactively make the firmware, EFI executable, shim, GRUB, kernel image, initramfs, root filesystem, or bootloader trust anchors post-quantum.

## 2. Verified starting point in the repository

The current HARPY source configuration shows:

- `config/package-lists/harpy-core.list.chroot` installs Debian's `linux-image-amd64`, `live-boot`, and `live-config`.
- `config/package-lists/harpy-installer.list.chroot` includes `grub-efi-amd64-signed`, `shim-signed`, and the GRUB EFI/BIOS installation tools.
- `scripts/configure-live-build.sh` requests `grub-efi` and `grub-pc`, and sets `--uefi-secure-boot enable`.
- Calamares' `grubcfg.conf` enables GRUB cryptodisk for the optional LUKS installation path.

These are configuration inputs, not proof of a working Secure Boot chain. The repository has not yet completed a full ISO build, a UEFI boot with Secure Boot actually enabled, an installation/reboot cycle, or a module-signature enforcement test.

As of 2026-12-22, Debian Trixie continues to publish its 6.12 LTS kernel line; the package index reports `linux-image-amd64` 6.12.122-1. This remains the release baseline until a separate Native Kernel candidate is qualified.

## 3. Upstream ML-DSA support and the correct scope

Linux upstream merged ML-DSA verification and the supporting X.509/PKCS#7 paths in February 2026. The merge includes the module-signing enablement work and states that the kernel build requires OpenSSL 3.5 at minimum for ML-DSA signing support. The upstream Linux v7.3 source tree exposes ML-DSA-44, ML-DSA-65 and ML-DSA-87 module-signing key choices in `certs/Kconfig`.

This gives HARPY an upstream-maintained implementation to evaluate; it is not a reason to copy or reimplement the algorithm.

### Supported first kernel integration

- Use **FIPS 204 ML-DSA** for kernel module signatures where the selected upstream kernel supports it.
- Keep the private module-signing key outside the installed OS and outside Git.
- Compile the corresponding public certificate into the kernel's trusted keyring or use a separately qualified trusted-key enrollment path.
- Enable signature enforcement so unsigned modules and modules signed by unknown keys cannot be loaded.
- Test the actual signed module load path, not merely whether OpenSSL can generate a signature.

### Not part of the first kernel implementation

- **ML-KEM** is not a module-signature algorithm and does not encrypt the kernel image. It is for establishing shared secrets in protocols.
- **SLH-DSA** is not assumed to be supported by the upstream kernel module-signing path. Evaluate it only if upstream support and certificate handling are available and independently tested.
- Do not patch the Linux kernel with a new home-grown PQC implementation.
- Do not advertise the whole boot chain as PQC-protected when only module signatures use ML-DSA.

The strongest FIPS 204 module-signing parameter set, ML-DSA-87, should be included in the experimental benchmark matrix alongside ML-DSA-65. Do not select a default until signature size, signing time, verification time, build compatibility and module-load impact have been measured on supported hardware. ML-DSA-87 is a stronger parameter set, but larger signatures and higher resource costs must be accounted for.

## 4. Kernel configuration target

The initial candidate configuration should be derived from upstream v7.3 Kconfig and the exact selected stable tag, then recorded as a HARPY defconfig fragment. Do not copy symbol names from an unrelated kernel release.

Required policy goals:

| Goal | Configuration / mechanism | Acceptance rule |
|---|---|---|
| Module verification | `CONFIG_MODULE_SIG=y` | Kernel has module signature verification enabled. |
| Reject unsigned/unknown modules | `CONFIG_MODULE_SIG_FORCE=y` | Unsigned, tampered and untrusted test modules fail to load. |
| Sign built modules | `CONFIG_MODULE_SIG_ALL=y` | All packaged in-tree modules are signed as part of the controlled build. |
| ML-DSA key type | `CONFIG_MODULE_SIG_KEY_TYPE_MLDSA_65` and/or `CONFIG_MODULE_SIG_KEY_TYPE_MLDSA_87` | The exact selected upstream kernel exposes the option and builds successfully. |
| Trusted public certificate | `CONFIG_MODULE_SIG_KEY` / kernel trusted keyring | Only the public verification key is present in the kernel image. |
| Additional trusted certificates | `CONFIG_SYSTEM_TRUSTED_KEYS` where appropriate | Any extra trust anchor has documented ownership, scope and revocation plan. |

The default build-generated key is suitable only for local testing. Release builds must use an explicitly controlled key-generation and signing procedure. For ML-DSA, validate the OpenSSL version, the exact ML-DSA parameter set, and the kernel's `scripts/sign-file` support before attempting package integration.

The upstream documentation describes module-signing verification, X.509 certificates, the `scripts/sign-file` workflow and the fact that signed modules must not be stripped or modified after signing. HARPY's packaging pipeline must therefore finish stripping and any binary transformations before signing, then verify the final installed module bytes.

## 5. Signing key roles and separation

Never reuse one private key for all trust functions. HARPY's key inventory should distinguish:

| Key role | Purpose | Storage / trust boundary |
|---|---|---|
| UEFI / EFI image signing key | Authorizes EFI boot components on supported platforms | Controlled signing boundary; never embedded in the installed OS. |
| Kernel module signing key | Signs ML-DSA kernel modules | Offline or hardware-backed signing environment; public certificate trusted by the kernel. |
| Release artifact signing key | Authenticates release manifests and build provenance | Separate release-signing boundary, with public key distributed for verification. |
| ML-KEM identity / encapsulation keys | Establish shared secrets for specific protocols | Protocol-specific lifecycle; never reused as a signing key. |
| Recovery / revocation authorities | Rotate or revoke compromised trust anchors | Offline recovery procedures with multi-person review where feasible. |

No private production key may be placed in Git, the ISO, the kernel image, ordinary CI secrets, build logs, crash dumps or telemetry. CI may generate disposable test-only keys and known-answer test seeds. Those fixtures must never be reused for release signing.

Define key generation, custody, authorization, backup, recovery, rotation, revocation and retirement before making module-signature enforcement mandatory in a distributed release. Losing the signing key must not force users to disable Secure Boot or reinstall the OS to recover.

## 6. Secure Boot: classical chain today, PQC migration later

The current Debian-compatible UEFI path is classical cryptographic Secure Boot:

1. UEFI firmware checks the EFI image against the platform's Secure Boot trust databases.
2. The Microsoft-signed `shim-signed` binary provides the first-stage bridge.
3. shim verifies Debian's signed GRUB.
4. GRUB verifies the signed Debian kernel.
5. The kernel's own module-signature policy governs later module loads.

The exact chain must be confirmed on the target machine with firmware Secure Boot enabled, not inferred from package presence. The current Debian packages are a compatibility baseline, not a HARPY-owned PQC root of trust.

PQC Secure Boot requires firmware-level changes: algorithm support, certificate and signature representations, multiple signatures during migration, trust-database capacity and a supported signing infrastructure. Microsoft's current UEFI guidance calls out UEFI 2.12 and multi-signature/platform capabilities, and describes PQC Secure Boot as a staged platform transition rather than a universally available default. Therefore:

- Do not assume that the user's firmware accepts ML-DSA EFI signatures.
- Do not remove the existing Microsoft/Debian-compatible trust chain.
- Do not ship unsigned custom EFI binaries as a shortcut.
- Keep the conventional Secure Boot path until firmware, shim and bootloader support have been confirmed on each target platform.
- Treat an ML-DSA-signed module as a PQC-protected kernel component, not as PQC Secure Boot for the whole machine.

A future dual-signature transition may be evaluated only when the firmware and bootloader support the applicable PQC signature and certificate formats. A userspace manifest verifier or a post-boot check is useful for audit and integrity reporting, but it is not a replacement for a pre-boot trust-chain verifier.

## 7. Native Kernel source and version strategy

Initial experimental source candidate: upstream stable **Linux v7.3.10** (not the v7.4 mainline/pre-release series). Verify the official release signature and archive checksum at fetch time, record the source commit and build environment, and pin the exact revision in the build manifest.

Do not start with a large HARPY kernel fork. Start with an upstream stable kernel plus a small, reviewed HARPY config/package layer. Keep local patches to a minimum and upstream them where appropriate. The Debian 6.12 release kernel remains available as the rollback path.

The first experiment should answer these questions before any release integration:

1. Does the exact source tag include the required ML-DSA key-generation, X.509, PKCS#7 verification and module-signing code?
2. Does the exact Debian Trixie OpenSSL package expose the required parameter set and generate a compatible key/certificate?
3. Can the kernel build produce a deterministic, reproducible set of packages with the expected config?
4. Does the kernel reject unsigned, tampered, wrong-key and wrong-parameter-set modules?
5. Does the same kernel boot through the Debian-compatible Secure Boot chain on a disposable UEFI VM?
6. Can the installed system recover through the retained Debian kernel if the experimental kernel or a module fails?

## 8. Validation gates

### Gate K0 — source and build provenance
- Verify the upstream stable tag signature and source archive checksum.
- Record source commit, config fragment, compiler, binutils, OpenSSL and package versions.
- Generate a build manifest and SBOM.
- Rebuild from a clean workspace and compare package metadata and artifacts as far as reproducibility permits.

### Gate K1 — ML-DSA module signature operation
- Build a minimal test module.
- Sign it with ML-DSA-65 and ML-DSA-87 using the selected kernel's `scripts/sign-file`.
- Confirm signature metadata and successful loading with the matching trusted public key.
- Confirm rejection of an unsigned module, a modified module, an unknown signer and a malformed signature.
- Confirm that no post-signing strip, compression or binary rewrite changes the signed payload.
- Measure signing time, verification time, signature size and memory overhead.

### Gate K2 — enforcement and key lifecycle
- Test `CONFIG_MODULE_SIG_FORCE=y` on a disposable VM.
- Test key rotation and the transition from an old to a new public key.
- Test revocation of a compromised/retired signer.
- Confirm that package updates and any permitted out-of-tree modules are signed before they are installable.
- Confirm that private signing keys are never copied into the target image.

### Gate K3 — boot and recovery
- Boot the normal Debian-signed kernel with UEFI Secure Boot enabled.
- Boot the experimental kernel through the documented trusted path.
- Confirm kernel lockdown state and module rejection behavior.
- Test root encryption unlock and initramfs recovery separately from module signing.
- Boot the retained Debian fallback kernel after intentionally making the experimental entry unbootable in a disposable VM.
- Repeat on physical hardware before declaring platform support.

### Gate K4 — release review
- Independent review of config, key custody and trust transitions.
- Security review of any HARPY patch against upstream.
- Signed release manifest, source provenance and SBOM.
- Documented recovery path and rollback instructions.
- No release integration while any of the required gates is failing or untested.

## 9. Implementation phases

1. **NK-0 — inventory:** record current Debian boot packages, GRUB configuration, kernel package version, UEFI variables, Secure Boot state and machine compatibility.
2. **NK-1 — source pin:** obtain and authenticate the chosen upstream stable source; store source provenance and build environment.
3. **NK-2 — baseline build:** build an unmodified upstream kernel package, boot it in a VM, and preserve the Debian kernel as fallback.
4. **NK-3 — ML-DSA module signing:** enable the supported upstream ML-DSA module-signing path; test ML-DSA-65 and ML-DSA-87.
5. **NK-4 — trusted update pipeline:** package signed modules, kernel artifacts and manifests; add key rotation/revocation and reproducible build gates.
6. **NK-5 — firmware PQC readiness:** evaluate real UEFI firmware support and compatible signed EFI components; no PQC Secure Boot claim before hardware/firmware interoperability is demonstrated.
7. **NK-6 — release qualification:** VM matrix, physical device testing, independent review and rollback drill.

## 10. Current status

- Debian kernel baseline and signed boot package configuration: present in source manifests.
- Full UEFI Secure Boot boot/install validation: pending.
- Native Kernel source fork/package: not implemented.
- Upstream ML-DSA-capable experimental version selected for release use: not approved; v7.3.10 is only the first experiment candidate.
- HARPY ML-DSA module-signing configuration: not implemented.
- Signing key custody and rotation system: not implemented.
- Kernel module load/rejection tests: not implemented.
- PQC UEFI Secure Boot: not enabled and not claimed.
- Release kernel remains Debian until all relevant gates pass.

## 11. References

- Linux upstream merge adding ML-DSA X.509/PKCS#7 and module-signing support: https://kernel.googlesource.com/pub/scm/linux/kernel/git/stable/linux-stable.git/+/b63c90720348578631cda74285958c3ad3169ce9
- Linux v7.3 module-signing Kconfig with ML-DSA-44/65/87 choices: https://github.com/torvalds/linux/blob/v7.3/certs/Kconfig
- Linux kernel module-signing documentation: https://docs.kernel.org/admin-guide/module-signing.html
- Debian Trixie `shim-signed` package description: https://packages.debian.org/trixie/shim-signed
- Debian Secure Boot overview: https://wiki.debian.org/SecureBoot
- Microsoft UEFI PQC Secure Boot preparation requirements: https://learn.microsoft.com/en-us/windows-hardware/manufacture/desktop/pqc-uefi-secure-boot-requirements-windows-devices

This architecture must be re-reviewed against the exact upstream kernel tag, Debian package revisions, OpenSSL provider APIs, NIST errata and firmware behavior at each implementation milestone.

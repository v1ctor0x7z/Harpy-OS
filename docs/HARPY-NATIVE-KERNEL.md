# HARPY NATIVE KERNEL — Engineering and PQC Security Specification

**Classification:** critical platform security foundation  
**Status:** authenticated Linux 6.18.69 engineering baseline; full experimental build and QEMU run 51336019670 passed with forced classical module signatures, loading a signed test module and rejecting its unsigned copy. That run's artifact upload warned about case-insensitive module-path collisions; the branch now packages the tree in a checksummed tar.zst and re-tests the downloaded artifact in QEMU, pending CI. No production kernel, PQC module signing, or PQC boot chain is validated  
**Initial target:** amd64 / Debian Trixie userspace  
**Kernel direction:** maintained upstream Linux LTS base, HARPY configuration and minimal patch series

## 1. Mission

Build a kernel platform that HARPY can maintain, harden, test, sign, and evolve independently while preserving a dependable Debian-compatible path. Post-quantum cryptography (PQC) is a mandatory architectural requirement for the software supply chain and future trust chain.

“Own kernel” does not mean writing a complete kernel from zero as the first step. The responsible first native line is an independently versioned HARPY kernel derived from an upstream Linux LTS release, with a controlled patch queue, reproducible build inputs, documented configuration, security backports, and a separate package identity. This gives HARPY kernel ownership without discarding decades of drivers, filesystems, architecture support, and security review.

A from-scratch microkernel or alternative kernel architecture can be a separate research prototype. It must not be represented as a usable operating-system kernel until it has a complete driver, memory, process, IPC, filesystem, network, security, and recovery story.

## 2. Hybrid architecture: two kernel tracks

| Track | Role | Boot policy | Root filesystem |
|---|---|---|---|
| HARPY Debian Kernel | compatibility, stable baseline, rescue | default until native track passes gates | shared Debian/HARPY userspace |
| HARPY Native Kernel | HARPY-maintained LTS derivative | selectable test entry; never silently replaces fallback | same userspace, with explicit ABI/driver compatibility checks |

“Hybrid” means two selectable kernel builds and a shared userspace contract. It does not mean loading or fusing Debian and HARPY kernels into one running kernel.

### Native source strategy

1. Start from an upstream LTS release and record the exact tag, commit, source archive digest, toolchain, config, and patch series.
2. Keep patches small and reviewable; prefer upstreaming rather than maintaining long-lived private divergence.
3. Maintain a CVE/backport ledger and a defined update cadence.
4. Build Debian-compatible signed packages with distinct package names and ABI identifiers. Never overwrite the Debian kernel packages.
5. Keep the previous known-good kernel and a recovery boot entry after every update.
6. Add architectures only after amd64 build, VM, hardware, and security gates pass.

As of the Phase 2 baseline decision, HARPY has frozen upstream Linux 6.18.69 at stable commit `359caa91964a05083003897172d71d822cf93e98` as its authenticated engineering source. Its detached signature and SHA-256 were verified in GitHub Actions. Debian Trixie 6.12.122 remains the fallback. This is a build baseline, not a production adoption decision; config migration, driver coverage, immutable toolchain image, and runtime tests remain mandatory. See [the baseline record](../kernel/baseline/BASELINE-DECISION.md).

## 3. PQC threat model and algorithm placement

PQC is not a single “encrypt the kernel” switch. Confidentiality, authenticity, integrity, measurement, and runtime protection are distinct controls.

| Component / goal | Candidate | Correct use | Important limitation |
|---|---|---|---|
| Kernel package and release manifest authenticity | ML-DSA-65, FIPS 204 | sign package metadata, manifests, and release artifacts where verifiers support the encoding | every verifier and trust-anchor update path must support it |
| Independent signature family | SLH-DSA, FIPS 205 | selected high-assurance manifests / recovery trust roots after interoperability testing | larger signatures and different performance/operational profile |
| Kernel module authenticity | ML-DSA where the exact kernel implementation supports it | kernel module signing and enforced signature verification | support in current upstream documentation does not prove support in Debian's selected kernel build |
| Remote key establishment / recovery envelope | ML-KEM-768, FIPS 203 | establish shared secret material for a standard KDF + AEAD wrapping workflow | KEM is not a signature and not a bulk encryption cipher |
| Bulk disk encryption | existing reviewed LUKS2/dm-crypt symmetric design | encrypt block data at rest | do not label a LUKS volume “PQC” merely because the OS has ML-KEM |
| Boot-chain authenticity | dual-signature migration design | classical Secure Boot plus PQC manifest verification when each stage can enforce it | firmware, shim, GRUB and early boot verifier support is not assumed |
| Measured boot | TPM 2.0 measurements + strong hash policy | record measured components and support attestation | TPM measurement is not a PQC signature verifier or a substitute for Secure Boot |
| Runtime protection | kernel lockdown, LSMs, module policy, IMA where available | reduce kernel attack surface and detect/enforce integrity policy | configuration and runtime state must be verified separately |

### 3.1 What “PQC encrypted kernel” means in this project

The kernel image is executable code and must be available in plaintext to the trusted loader/CPU when it is loaded and executed. Encrypting its bytes on disk does not authenticate it, does not protect a compromised running kernel, and does not make the boot chain quantum-resistant.

The project requirement is therefore:

- **PQC authenticity:** sign the kernel package, release manifest, initramfs metadata, and loadable modules with ML-DSA when the complete verification path supports it.
- **Hybrid boot trust:** preserve current Secure Boot compatibility while designing a dual-signature / PQC-verification migration. Never disable Secure Boot merely to claim PQC.
- **PQC key establishment:** use ML-KEM only for defined remote key-establishment or key-wrapping cases. Derive encryption keys through a standard KDF and use an authenticated-encryption scheme; never use raw KEM output as an encryption key.
- **Data-at-rest confidentiality:** retain a separately reviewed LUKS2/dm-crypt design. A future PQC recovery-key envelope can wrap a volume key, but only after initramfs, key custody, recovery, revocation, and downgrade behavior are specified and tested.
- **Runtime integrity:** use kernel lockdown, enforced module signatures, LSM policy, IMA appraisal where supported, and measured boot where hardware permits.

NIST defines ML-KEM as a key-encapsulation mechanism for establishing shared secrets, while ML-DSA and SLH-DSA are digital-signature standards. They are not interchangeable. References: FIPS 203 https://csrc.nist.gov/pubs/fips/203/final, FIPS 204 and FIPS 205 https://csrc.nist.gov/projects/post-quantum-cryptography.

### 3.2 Signature migration and boot-chain reality

The trust chain includes firmware / UEFI Secure Boot, boot manager or shim, GRUB, kernel image, initramfs, modules, and update/recovery metadata. A PQC signature on the final kernel file is ineffective if an earlier trusted stage can be replaced or if the loader cannot verify the signature.

The current Linux kernel module-signing documentation lists ML-DSA among supported public-key signature standards in the upstream facility. This is a useful implementation path for module signing, but HARPY must verify the exact selected kernel source, config, certificate parser, signing tool, package format, and enforcement behavior. It does not imply that UEFI firmware, shim, GRUB, Debian package infrastructure, or all bootloaders accept ML-DSA. See https://www.kernel.org/doc/html/latest/admin-guide/module-signing.html.

Until the entire chain is demonstrated:
- retain the supported classical Secure Boot path;
- add PQC signatures as additional authenticated metadata where they can be independently checked;
- fail closed for a policy that explicitly requires PQC verification, but preserve an operator-controlled recovery path;
- do not advertise PQC Secure Boot, PQC firmware, or a quantum-resistant boot chain.

## 4. Native kernel hardening baseline

The native configuration will be derived from the selected upstream LTS security guidance and Debian's working configuration. Candidate controls include:

- module signing enabled; signature enforcement enabled for release builds;
- kernel lockdown integrated with the actual Secure Boot policy;
- disable or restrict unsigned modules, kexec, /dev/mem, unsafe BPF, unprivileged BPF, and debug interfaces in production profiles where compatibility permits;
- stack protector, hardened usercopy, fortify, KASLR, read-only kernel memory, strict kernel RWX, and relevant architecture mitigations;
- AppArmor or another reviewed LSM stack, with ordering and policy tested;
- IMA measurement/appraisal only with a defined key enrollment and recovery model;
- audit support, namespace/capability boundaries, seccomp, and controlled perf access;
- minimal built-in drivers and a reviewed module allowlist, without breaking essential storage/network boot;
- firmware provenance and explicit policy for proprietary firmware blobs.

No setting is enabled merely because its Kconfig symbol exists. Every control must be checked against the chosen architecture, kernel version, actual .config, boot arguments, runtime sysfs/procfs state, and hardware compatibility.

## 5. Update, signing, and rollback lifecycle

1. Build in an isolated reproducible environment from pinned source, toolchain, config, and patches.
2. Generate provenance, SBOM, build logs, and artifact hashes.
3. Sign release metadata and kernel packages with keys held outside Git and outside ordinary CI secrets where possible.
4. Verify signatures before installation and verify module signatures at load time.
5. Use atomic package installation and retain the previous bootable kernel/initramfs.
6. Protect version metadata against rollback; define revocation and emergency key rotation.
7. Require operator confirmation for a bootloader default change or removal of the last known-good kernel.
8. Test failed update, power loss, missing module, invalid signature, revoked key, and recovery entry.

Key lifecycle must include generation, ownership, hardware-backed custody where feasible, backup, rotation, expiry, revocation, compromise response, recovery, and trust-anchor update. Never commit private keys, test signing keys, passwords, or recovery secrets.

## 6. Development phases and exit gates

### Phase 0 — Architecture and observability (current)
- [x] Define dual-kernel model and Debian fallback policy.
- [x] Define PQC algorithm roles and explicitly reject misleading “encrypted kernel” claims.
- [x] Add read-only kernel security doctor and fixture tests.
- [ ] Review architecture and signing design independently.

### Phase 1 — Reproducible native kernel build
- [x] Select and authenticate the upstream Linux 6.18.69 source archive and stable commit for engineering builds; retain Debian Trixie kernel as fallback.
- [x] Capture Debian Trixie kernel config as a comparison baseline and migrate it with `olddefconfig`.
- [x] Generate an auditable Debian-to-HARPY Kconfig diff.
- [x] Compile an experimental `bzImage` and matching module tree in CI; no ISO integration.
- [ ] Pin an immutable build environment, generate SBOM/provenance, and establish independent reproducible-build comparison.

### Phase 2 — Hardening and driver compatibility
- [ ] Apply reviewed hardening config and minimal patches.
- [ ] Test boot, storage, networking, graphics, audio, suspend/resume, virtualization, and firmware in disposable VMs and hardware matrix.
- [ ] Add kernel selftests, KUnit, LKDTM where appropriate, and regression tests.
- [ ] Track CVEs and upstream backports.

### Phase 3 — PQC artifact and module signatures
- [ ] Validate ML-DSA support in the exact target kernel source and certificate parser.
- [x] Experimental classical RSA module-signature enforcement: run 51336019670 observed `sig_enforce=Y`, loaded the signed probe, and rejected its unsigned copy in QEMU.
- [ ] Preserve and independently re-validate the full module tree through artifact upload/download; the earlier upload warned of case-insensitive path collisions, so the branch now uses a checksummed tar.zst artifact and the separate QEMU workflow is being updated.
- [ ] Test ML-DSA sign/verify, rejection of tampered and unsigned modules, and key rotation/revocation.
- [ ] Define PQC-signed package/release manifest format and independent verifier.
- [ ] Evaluate SLH-DSA for separate trust metadata.
- [ ] Conduct interoperability and cryptographic review.

### Phase 4 — Boot trust and recovery
- [ ] Map firmware → bootloader → kernel → initramfs → modules → root filesystem.
- [ ] Test Secure Boot with firmware enforcement actually enabled.
- [ ] Prototype dual-signature verification without weakening current Secure Boot.
- [ ] Validate TPM measured boot and attestation where supported.
- [ ] Implement rollback protection, revocation, recovery media, and key rotation.
- [ ] Do not claim PQC Secure Boot until every required verifier enforces it.

### Phase 5 — Controlled adoption
- [ ] Keep Debian kernel selectable as fallback for at least one full release cycle.
- [ ] Canary native kernel in disposable VMs and opt-in test hardware.
- [ ] Require independent security review and documented compatibility results.
- [ ] Only then consider making the native kernel default.

## 7. Read-only diagnostic prototype

`harpy-kernel-doctor` reports the running kernel release, Secure Boot variable when exposed, kernel lockdown state, module-signature enforcement, modules-disabled state, selected kernel configuration flags, and TPM device presence. It does not modify the system, load modules, inspect private key material, validate a signature, or prove PQC boot support.

A report of “enabled” is only an observation of one control. It is not a complete security certification.

## 8. Release policy

The native kernel remains experimental until all applicable gates pass. No production ISO, automatic boot-default switch, removal of Debian fallback, or security claim is authorized by this architecture work. No physical-hardware validation is claimed unless separately executed and recorded.

## References

- Linux kernel releases and LTS maintenance: https://www.kernel.org/releases.html
- Linux kernel module signing: https://www.kernel.org/doc/html/latest/admin-guide/module-signing.html
- NIST PQC standards: https://csrc.nist.gov/projects/post-quantum-cryptography
- NIST FIPS 203: https://csrc.nist.gov/pubs/fips/203/final
- HARPY PQC architecture: [HARPY-PQC.md](HARPY-PQC.md)
- HARPY PQC threat model: [HARPY-PQC-THREAT-MODEL.md](HARPY-PQC-THREAT-MODEL.md)


## 9. Baseline evaluation and configuration tooling

The comparison keeps Debian Trixie's amd64 `linux-image-amd64 6.12.122-1` as the compatibility fallback and uses authenticated upstream Linux 6.18.69 (stable commit `359caa91964a05083003897172d71d822cf93e98`) as the native engineering baseline. The archive SHA-256 and detached OpenPGP signature were verified in CI against the pinned kernel.org signer fingerprint. This is not production source approval: immutable toolchain/container, complete dependency lock, reviewed config, patch series, SBOM, and reproducibility evidence remain pending. See [the baseline decision record](../kernel/baseline/BASELINE-DECISION.md) and [source verification record](../kernel/baseline/SOURCE-VERIFICATION.md).

`scripts/harpy-kernel-config-diff.sh` compares captured Debian and HARPY Kconfig files without sourcing either file. It reports added, removed, and changed symbols. It is an inspection aid only: a configuration difference is not automatically a hardening improvement and must be reviewed against the selected architecture and runtime requirements.

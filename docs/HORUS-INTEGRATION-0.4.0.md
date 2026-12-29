# HORUS 0.4.0 — Integration intake

This document records the reviewed HORUS integration payload supplied as
`HARPY-OS-HORUS-0.4.0-integration-source.zip`.

## Candidate additions

The archive contains a source tree for the HORUS workbench, including:

- SOC case parsing, correlation, triage and playbooks;
- local knowledge and evaluation datasets;
- model adapter and health-check modules;
- a loopback-oriented local panel and static web UI;
- offline UI and workbench test fixtures;
- a matching live-build overlay under
  `config/includes.chroot/usr/lib/harpy/horus-ai/`.

The archive also contains duplicate source/overlay copies. They must remain
byte-for-byte synchronized when the executable integration is merged.

## Integration constraints

The existing HARPY CORE 1.0.0-dev implementation remains authoritative.
Do not replace existing Core files with older 0.3.0 archive copies.

Before enabling the added HORUS services in a generated image:

1. Run the HORUS Python tests and offline UI tests in the target Debian
   environment, including the browser tests when Playwright is available.
2. Verify the panel binds only to loopback and retains its request-origin,
   token, and authorization checks.
3. Confirm the installed package list includes every required runtime
   dependency, and that no model weights or credentials are bundled.
4. Compare every source module with its live-build overlay copy.
5. Build the ISO, inspect its contents, verify its checksum, and boot it in
   QEMU under UEFI. Test Secure Boot separately.
6. Keep the ISO experimental until install, first boot, networking, recovery,
   and disk-install tests have evidence.

## Validation boundary

A source archive or passing unit tests do not establish that an ISO has been
built or booted. No ISO, QEMU boot, Secure Boot, or disk-install success is
claimed by this intake record.

This file is an integration record only; it does not enable services or
replace the current HORUS runtime.

# HPM — HARPY Package Manager

**Foundation version:** 0.1.0  
**Status:** initial CLI source implemented; official repository publication and VM validation pending.

## Purpose

HPM is the HARPY OS package-management interface. It provides a consistent CLI while delegating dependency resolution, package unpacking, maintainer scripts, and the package database to Debian APT/DPKG. It does not create a second package format or dependency solver.

## Commands

| Command | Behavior |
|---|---|
| \`hpm search QUERY\` | Search configured APT indexes |
| \`hpm show PACKAGE\` | Display package metadata |
| \`hpm list\` | List installed package names and versions |
| \`hpm install PACKAGE...\` | Simulate, request typed confirmation, then install |
| \`hpm remove PACKAGE...\` | Simulate, request typed confirmation, then remove |
| \`hpm update\` | Confirm and refresh configured indexes |
| \`hpm upgrade\` | Simulate, confirm, then upgrade |
| \`hpm doctor\` | Check APT/DPKG and repository state |
| \`hpm repo status\` | Report official source/keyring presence |

Mutating commands require root. Install/remove/upgrade simulate first and require the operator to type \`HPM\`. Arguments are passed as an array without a shell; package names are validated and arbitrary APT options are not accepted.

## Repository trust model

The intended official repository uses Debian's signed repository metadata:
- Release metadata is signed by an offline-controlled repository signing key.
- Clients receive only the public archive key in a dedicated keyring package.
- The source entry uses deb822 format and a repository-specific \`Signed-By\` keyring.
- APT verifies signed metadata and package hashes before installation.
- Repository signing keys are separate from TLS certificates and HARPY PQC keys.
- Key rotation, revocation, expiration, compromise response, reproducible publication, and independent signing-key custody are release gates.

Never use \`trusted=yes\`, \`allow-insecure=yes\`, \`AllowUnauthenticated\`, or an unsigned repository. Never put a private signing key, access token, or password in Git or the client image.

## Repository endpoint is not enabled

No verified production hostname, distribution/component policy, or public archive key has been supplied. This foundation therefore does not install an active \`harpy.sources\` entry and does not invent a URL or key. \`config/hpm/harpy.sources.example\` is a placeholder only. After approval, publish a dedicated keyring package and a deb822 source entry with real values.

## Initial limitations

- HPM wraps the system APT/DPKG database; it is not yet a graphical app store.
- No custom package format, independent solver, unattended upgrades, rollback engine, or repository bootstrap is claimed.
- Repository publishing, signed keyring package, key-rotation ceremony, and end-to-end signature tests remain future work.
- HORÚS integration must use a permission broker and explicit confirmation, never unrestricted root execution.

## Tests

Run \`python3 tests/test-hpm.py\` and \`bash tests/test-harpy-core.sh\`. Unit tests mock package-manager subprocesses; they do not install packages or prove repository signatures.

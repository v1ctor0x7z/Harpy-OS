# HARPY OS Licensing Policy

**Status:** initial repository policy, subject to component-level audit  
**Effective scope:** original HARPY OS material covered by the repository-root Apache-2.0 license  
**Last reviewed:** 2026-12-28

## 1. Current repository license

The root `LICENSE` remains **Apache License 2.0**. This is the license currently declared by this repository. This policy does not silently relicense existing files or third-party packages.

Apache-2.0 permits commercial and non-commercial use, modification, and redistribution, subject to its conditions. It includes an express patent license from contributors for patent claims necessarily infringed by their contributions, and a patent-litigation termination provision.

## 2. Component licensing direction

The following is the intended direction for independently maintained, original HARPY components. A component-specific license becomes effective only after its source boundary is identified, its dependencies are audited, and the license and SPDX headers are added to that component. Until then, do not treat this table as changing the root Apache-2.0 license.

| Component | Proposed license | Intended benefit | Activation condition |
|---|---|---|---|
| HARPY CORE | Apache-2.0 | Broad reuse, including commercial integration, with patent terms | Keep root license unless CORE is split into a separately licensed subtree |
| HARPY HDE | MPL-2.0 | File-level copyleft while allowing combination with differently licensed components | Separate HDE source tree and dependency compatibility review |
| HPM | GPL-3.0-only | Keep distributed derivatives of covered code under GPL | Isolate HPM and audit linked libraries/packages |
| ANTSPY | GPL-3.0-only | Keep distributed derivatives of covered code under GPL | Isolate ANTSPY and audit dependencies |
| HORÚS AI network server | AGPL-3.0-only | Adds source-offer obligations for modified versions users interact with over a network | Isolate server code; review adapters, model runtimes, and service boundaries |
| Reusable original libraries | LGPL-3.0-only | Allow use by differently licensed applications while preserving library-level obligations | Identify libraries and verify linking/relinking requirements |
| HARPY PQC / original HRP-KEM implementation | Apache-2.0 | Encourage research and industry adoption with express patent terms | Apply only to original code whose authors can grant these rights |

## 3. Important boundaries

- A component name in the table does not itself create a separate copyright or license boundary.
- Do not add GPL, AGPL, MPL, or LGPL headers to files while they remain part of a tree governed by the root Apache-2.0 license, unless the project has deliberately established and documented a compatible dual-license arrangement.
- Debian packages, Linux kernel code, firmware, drivers, bundled tools, libraries, fonts, and other third-party materials retain their own licenses.
- A distribution image can contain packages under many licenses. The license of the HARPY project does not relicense those packages.
- Do not describe the whole distribution as GPL, AGPL, or Apache-only merely because one component uses that license.
- Preserve upstream copyright notices, license texts, attribution, and NOTICE files when redistributing third-party material.

## 4. Required process before activating a component license

1. Identify the exact directory and files owned by the HARPY project.
2. Inventory direct and transitive dependencies, generated code, copied snippets, and vendored sources.
3. Review each dependency's license and compatibility with the proposed component license.
4. Confirm that all copyright holders have authority to offer the code under that license. Obtain suitable contributor permission for future contributions.
5. Add the complete license text in the component directory, SPDX identifiers to applicable files, and a component-specific third-party notice.
6. Run license-scanning and attribution checks in CI.
7. Record the decision and rationale in this document and in the component README.

## 5. Contribution and commercial use

Apache-2.0 does not require contributors to assign copyright to the project owner. Contributions remain subject to the applicable license and repository contribution terms. If the project later wants commercial dual licensing, obtain explicit rights from every relevant copyright holder; do not assume an open-source license alone grants relicensing authority.

## 6. Disclaimer

This document records project engineering intent, not a legal opinion. Obtain qualified legal review before distributing binaries, accepting substantial outside contributions, or offering commercial licensing.

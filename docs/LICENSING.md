# HARPY OS — Licensing Policy

## 1. Project-authored material

The repository's `LICENSE` contains the Apache License 2.0 text. The project's intent is to license original HARPY OS-authored source code, documentation, and other original contributions under Apache-2.0 only to the extent that the relevant contributors or rights holders own or control the rights needed to grant that license.

The presence of a root `LICENSE` file does not change the license of third-party software or materials included, referenced, generated, or distributed alongside the project. Where a file has its own license or notice, that file-specific license controls for that material.

## 2. Third-party materials

Debian packages, upstream projects, libraries, firmware, fonts, icons, themes, artwork, datasets, model runtimes, model weights, and externally hosted services may have separate terms. They are not relicensed by the HARPY OS Apache-2.0 notice.

See [../THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md). That inventory is preliminary and does not constitute release clearance. A complete audit must use the exact source tree, package versions, model artifacts, and contents of the actual release image.

## 3. Contributions

Contributors may submit material only if they created it or have authority to submit it under the project's contribution terms. Contributions intentionally submitted for inclusion are handled under Apache-2.0 Section 5 unless the contributor clearly identifies a separate written agreement or marks the submission as not a contribution before submission.

Contributors must disclose:
- copied or adapted code and its original source;
- third-party assets, fonts, icons, documentation, datasets, and model files;
- license, attribution, NOTICE, or redistribution obligations;
- generated material whose source model/tool imposes relevant terms.

Do not submit confidential, leaked, proprietary, or unlicensed material.

## 4. Trademarks and branding

Apache-2.0 does not grant permission to use HARPY OS names, logos, mascots, or other project branding as trademarks, except for the limited descriptive uses allowed by the license. Any separate trademark policy or registration is outside the scope of this code license.

## 5. Release requirements

Before publishing an ISO, binary bundle, container, model bundle, or other combined distribution, maintainers must:
1. generate an SBOM for the exact artifact;
2. verify all direct and transitive component licenses;
3. include required license texts, copyright notices, and attribution;
4. verify firmware, font, icon, artwork, dataset, and model-weight redistribution terms;
5. document exceptions and obtain permission where needed.

No release is considered licensing-cleared solely because the repository contains an Apache-2.0 `LICENSE` file.

## 6. Scope and disclaimer

This policy describes project intent and workflow; it is not legal advice and does not replace review by qualified counsel. If ownership or license compatibility is uncertain, do not redistribute the affected material until it is resolved.

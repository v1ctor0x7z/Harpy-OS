# HARPY OS — Third-Party Notices and Inventory

**Status:** initial inventory; not a complete license audit  
**Last reviewed:** 2026-12-31 (documentation inventory only; release artifacts not audited)  
**Release clearance:** not granted by this document

This file records upstream projects and external services explicitly named in the current project documentation. It is a starting point for a source-level and release-level audit, not proof that every dependency, transitive package, asset, model, or bundled file has been identified.

## Inventory

| Component / source | Current documented role | License / terms status | Required verification |
|---|---|---|---|
| Debian GNU/Linux 13 (Trixie) and Debian package archives | Base system, kernel, services, utilities, firmware and packaged dependencies | Individual package licenses and copyright notices apply; there is no single license for the complete Debian package set | Export the exact package list for each image; collect package copyright metadata and source package references; check non-free firmware and redistribution terms |
| Calamares | Graphical installer framework | Verify the exact Debian package/source version and its upstream license and notices | Record package version, copyright file, source URL, and any patches |
| Labwc | Wayland compositor used by HDE | Verify exact version and license from upstream source/package metadata | Record package version, copyright file, source URL, and bundled assets |
| Qt 6 / Qt Quick / QML / Qt Wayland / Qt SVG | HDE desktop shell and UI runtime/build dependencies | Qt licensing can vary by module, version, and distribution (including LGPL/GPL or commercial terms); do not assume one blanket license | Enumerate every Qt module used; verify Debian package copyright metadata and applicable module terms |
| XFCE and LightDM | Temporary live/recovery desktop and display manager | Verify exact package versions and individual component licenses | Inventory packages, plugins, themes, icons, and any copied assets separately |
| Wine | Planned/documented Windows application compatibility layer | Verify exact upstream/package license and any bundled component notices | Confirm whether it is present in the current build manifests or remains planned |
| SymPy | Symbolic mathematics in HORÚS AI | Verify the exact installed/source version and its license file | Record version, source URL, and bundled dependency notices |
| Ollama | Optional local model runtime/backend named in HORÚS AI documentation | Software license and each model's weight license are separate; model terms vary | Record runtime version and each model name, source, checksum, and model-specific license before download or redistribution |
| OpenAI, Anthropic, and Google Gemini APIs | Optional cloud model services | Provider API terms, privacy terms, and model-specific terms apply; these are not covered by Apache-2.0 | Review current provider terms and data-processing settings before enabling a provider |
| HARPY original artwork, icons, fonts, wallpapers, and other media | Project branding and desktop assets | Ownership and provenance must be confirmed asset by asset | Record creator, source, creation date, license/permission, and path; do not assume all media is original |
| Other tools, libraries, firmware, datasets, Sigma/ATT&CK content, and transitive dependencies | Security Arsenal, research, build and future features | Not yet exhaustively inventoried | Generate a complete bill of materials (SBOM) for the actual release artifact and review each component |

## Release audit checklist

- [ ] Enumerate all direct packages in CORE, INSTALLER, HDE, HORÚS AI, and Security Arsenal manifests.
- [ ] Resolve and capture the full transitive package set for the exact Debian release and architecture.
- [ ] Collect Debian copyright metadata and upstream license texts for every shipped package.
- [ ] Identify firmware, fonts, icons, themes, artwork, documentation, datasets, and model weights included in the ISO.
- [ ] Verify that every asset has a documented author/source and redistribution permission.
- [ ] Record model runtime licenses separately from model-weight licenses.
- [ ] Generate an SPDX or CycloneDX SBOM for each release candidate.
- [ ] Include required license texts and notices in the ISO and source distributions.
- [ ] Check attribution, trademark, patent, source-offer, and other obligations where applicable.
- [ ] Re-run the audit whenever package manifests, model selections, assets, or release contents change.

## How to add an entry

For each third-party component, record:

1. Exact component and version (or Debian package name and version).
2. Upstream project and source URL.
3. License identifier and a copy/reference to the license text.
4. Copyright holders and required attribution/NOTICE text.
5. Whether the component is modified, bundled, dynamically linked, or merely accessed as an external service.
6. Its location in the source tree or release image.
7. Any special redistribution, trademark, patent, model-weight, firmware, or data terms.

Do not replace “verify” entries with a guessed license. When the license cannot be established, mark the component as blocked for redistribution pending review.

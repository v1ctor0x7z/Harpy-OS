# Contributing to HARPY OS

Thanks for your interest in contributing.

## Before you submit

- Work on a feature branch and open a pull request; do not push directly to `main`.
- Explain the purpose, scope, tests, and known limitations of your change.
- Keep changes focused and document new dependencies and runtime requirements.
- Do not include secrets, credentials, private telemetry, or data you are not authorized to share.
- Do not submit code, documentation, artwork, fonts, icons, datasets, firmware, or model weights unless you created them or have permission to contribute and redistribute them.

## Licensing and provenance

By intentionally submitting a contribution for inclusion, you agree that it is submitted under the Apache License 2.0 terms in the repository's `LICENSE`, as described in Section 5 of that license, unless a separate written agreement applies or you clearly designate the submission as “Not a Contribution” before submitting it.

For every third-party or adapted item, disclose in the pull request:
- original project/creator and source URL;
- exact version or revision;
- license identifier and location of the license text;
- required copyright, attribution, and NOTICE text;
- modifications made;
- confirmation that the intended use and redistribution are permitted.

Do not assume that a public GitHub repository, a permissive-looking website, or an AI-generated result is automatically free of licensing restrictions. Model runtime code and model weights may have different licenses. Fonts, icons, stock images, datasets, and firmware need their own provenance records.

Update `THIRD_PARTY_NOTICES.md` when adding, removing, or changing a shipped third-party component. If the applicable license is unknown or incompatible, stop and request maintainer review rather than guessing.

## Pull request checklist

- [ ] The change is limited to the stated scope.
- [ ] Tests or validation commands and their results are documented.
- [ ] New dependencies and exact versions are documented.
- [ ] Third-party code/assets/data/model provenance is disclosed.
- [ ] Required license and attribution notices are included.
- [ ] No secrets or unauthorized data are included.
- [ ] User-facing claims match what has actually been implemented and tested.

## Security-sensitive changes

Changes affecting boot, disk operations, encryption, package signing, privilege boundaries, network controls, telemetry, or automated response must include a threat/risk explanation, safe test plan, and explicit operator-approval behavior where applicable.

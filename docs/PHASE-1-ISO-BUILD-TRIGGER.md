# Phase 1 ISO build trigger

This marker intentionally triggers the isolated Debian Trixie ISO build workflow from the development branch. It does not grant the workflow access to host disks.

The first attempt failed because the checkout was not visible inside the build container at `/workspace`. This retry follows the workflow's explicit Docker volume mount and source preflight checks.

Trigger revision: retry after workspace-mount correction; previous source/CI pass e1e40d1eeda1e826108fdb15a663f641925275d2.

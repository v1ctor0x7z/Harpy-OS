# Phase 1 ISO build trigger

This marker intentionally triggers the isolated Debian Trixie ISO build workflow from the development branch.

The first build failed because the Docker checkout mount disappeared after package installation. A second attempt using a bind volume reproduced the same issue. The workflow now avoids shared mounts entirely: it copies the source into an isolated privileged Debian container and copies only build outputs and logs back to the runner.

Retry revision: copy-based workspace transfer; prior source/CI validation passed on e1e40d1eeda1e826108fdb15a663f641925275d2.

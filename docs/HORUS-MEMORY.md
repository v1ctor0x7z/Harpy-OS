# HORÚS AI — Four-tier local memory

This module adds a deliberately opt-in memory substrate. It does not silently
persist conversations and it never sends memory to a model provider by itself.

## Tiers

- **working** — short-lived context for an active task/session.
- **episodic** — dated events, investigations, and outcomes.
- **semantic** — reviewed facts and durable project knowledge.
- **procedural** — approved workflows, runbooks, and operating preferences.

## Privacy and safety

Memory is disabled by default. Enable it explicitly with `horus memory enable`.
Records are stored as bounded JSONL files under
`~/.local/share/harpy/horus/memory`. Every path component is opened relative
to a directory descriptor with no-follow semantics; the store retains the
validated final directory descriptor and performs all later reads, writes,
marker operations and tier cleanup relative to that inode. The final directory
must belong to the current user and remains owner-only. Data and marker files
are opened without following symlinks, checked for ownership and hard links,
and kept owner-only. Appends use an inter-process file lock so concurrent
writers cannot bypass the per-file size limit. Search has explicit query and
term bounds, skips malformed/non-object JSONL records, and does not re-resolve
the configured path after initialization.

Common credential patterns are redacted before storage. Raw content and tag
sizes are bounded before persistence. The store has no network code, does not
execute remembered content, and treats every record as data. Clearing a tier
requires explicit `--confirm` and records both the clear request and outcome
in the separate audit JSONL file.

This is a storage foundation, not automatic long-term learning. Promotion from
working/episodic into semantic/procedural memory must remain a reviewed action.

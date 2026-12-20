# HORÚS AI — Four-tier local memory

This module adds a deliberately opt-in memory substrate. It does not silently
persist conversations and it never sends memory to a model provider by itself.

## Tiers

- **working** — short-lived context for an active task/session.
- **episodic** — dated events, investigations, and outcomes.
- **semantic** — reviewed facts and durable project knowledge.
- **procedural** — approved workflows, runbooks, and operating preferences.

## Privacy and safety

Memory is disabled by default. Enable it explicitly with the memory CLI once
integrated. Records are stored as bounded JSONL files under
`~/.local/share/harpy/horus/memory`, with owner-only file permissions. Common
credential patterns are redacted before storage. The store has no network code,
does not execute remembered content, and treats every record as data.

This is a storage foundation, not automatic long-term learning. Promotion from
working/episodic into semantic/procedural memory must remain a reviewed action.

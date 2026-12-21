# HORÚS defensive input hardening

## Scope

This change set hardens three existing defensive analysis boundaries. It does not
grant agents shell, network, remediation, or system-changing authority.

## HIVE numeric validation

The HIVE protocol now rejects Python booleans where integer or numeric values are
required. In particular:

- agent priority must be an integer, not a boolean;
- message sequence must be a positive integer, not a boolean;
- worker count must be an integer in the configured range, not a boolean;
- agent timeout must be a finite integer/float in the configured range. Boolean,
  NaN, and positive/negative infinity values are rejected.

This avoids Python's `bool`-is-an-`int` behavior from silently accepting values
such as `True` as a priority, sequence, worker count, or timeout.

## Offline IOC matching bounds

The IOC matcher now:

- ignores Suricata JSON messages larger than 32 KiB before parsing;
- rejects indicator catalogs larger than the existing 10,000-indicator budget;
- validates each supplied indicator again at the matching boundary instead of
  assuming every caller passed the output of the feed loader;
- bounds and sanitizes evidence references used during hunt enrichment;
- requires a string event reference before attaching IOC evidence to a hunt.

IOC matching remains exact, offline, and read-only. A match is not proof of
maliciousness, compromise, attribution, or causality.

## Incident source-IP normalization

Incident aggregation now canonicalizes valid IPv4 and IPv6 source addresses
before grouping. Equivalent IPv6 spellings therefore correlate consistently.
Malformed addresses are represented as unknown and are never used as a shared
correlation key.

The existing requirement for overlapping evidence references remains in force
for merging findings. No incident is merged solely because two records contain
the same source IP.

## Regression coverage

New regression tests cover:

- boolean priority, message sequence, and worker count rejection;
- boolean and non-finite timeout rejection;
- oversized Suricata event JSON and oversized/malformed IOC catalogs;
- malformed evidence-reference values during IOC enrichment;
- canonical IPv6 grouping and malformed source-IP isolation.

The updated HIVE, incident, and IOC modules were synchronized into the HARPY
image source tree.

## Validation status

The tests are included in the existing `tests/test-horus.sh` suite. GitHub Actions
runs triggered by these commits have returned failure before exposing executable
job steps or downloadable logs. Therefore this change set is **implemented but
not yet CI-validated**. Do not interpret the workflow failure as either a code
failure or a passing test result. Re-run the suite when a functioning runner is
available.

## Authority boundary

All outputs remain analytical. `human_review_required` and
`execution_authorized=false` remain mandatory. No firewall, account, endpoint,
network, evidence source, or operating-system state is changed by these changes.

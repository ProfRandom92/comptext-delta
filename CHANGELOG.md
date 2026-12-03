# Changelog

## Unreleased

This is a private development log, not a tagged release or a CI attestation.

- Added `comptext-delta-compile-context` with a pinned obligation graph, bounded evidence selection and read-only demo.
- Added `comptext-delta-compare` for two pinned V2 journals: source change, prior scoped history, and later visible events are reported separately.
- The offline explorer now shows both endpoints and the ordered event list in a scoped window export. It does not certify the export or its claims.
- Added strict `--recorded-window BEFORE AFTER` to show ordered changes between two cutoffs in the same verified handoff, even when both endpoint winners match.
- Added `comptext-delta-decide`, an automation command that requires independent source verification and emits no receipt on rejection. Diagnostic receiving is unchanged.

- Established model-independent, offline V1 point replay, receipt verification, bounded parsing and read-only fixture-bound MCP.
- Added independent Node recomputation paths, a V1 Git-pinned handoff check, and local receipt inspection.
- Added V2 intervals, recorded retractions, continuity comparison and scope-aware handoff with an optional full-origin comparison; automated acceptance should require that comparison.
- Added an offline authenticated SQLite event inbox prototype, not a hosted transport.
- Documented acceptance gates, an offline trust-boundary ADR, and owner-only disclosure. See [the roadmap](docs/ROADMAP.md) and [provenance](PROVENANCE.md).

Schema versions are independent of software release versions.

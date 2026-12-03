# ADR 0001: Keep replay offline and trust independent of transport

**Status:** Accepted for the offline foundation. Hosted adapters remain separate proposals.

## Context

CompText Delta reconstructs what was known at two time coordinates and hands evidence to another process. A receipt can be internally consistent yet come from an incomplete snapshot or an untrusted sender. A transport signature, schema check, or dashboard display cannot solve all three problems.

## Decision

- Default to a model-free local core: validate the narrowly versioned source; select by explicit effective and recorded cutoffs; generate deterministic evidence and a receipt. Keep V1 point semantics and V2 interval/retraction semantics explicit and independent.
- A hash-chained receipt checks integrity against an expected head supplied independently by a trusted operator or channel. Recompute from the matching source to verify the result; a head supplied by the same untrusted artifact is not a trust anchor. This is not a sender signature or an authorization decision.
- For a scoped V2 journal, separately check subject, effective time and knowledge horizon. Diagnostic mode can process a consistent projection without proving completeness. Automation must require the full original and an independent origin hash and verify the scoped projection against it. Its receipt still describes the projection, not the full source.
- Stdio MCP exposes replay for an operator-selected fixture. The local inbox authenticates evidence references only; a publisher claim or a receipt is never executable work or permission to act. The explorer displays evidence but defers verification to the CLI.
- Preserve historical sources and record provenance instead of importing private archives or code with unclear rights.

## Alternatives considered

Trusting a hash carried with arbitrary bytes would make accidental corruption detectable but allow complete replacement. Signing receipts or hosting replay by default would introduce key management, identity and cost before local correctness is established; neither proves source completeness. Treating V2 as a silent upgrade would reinterpret historical V1 work.

## Consequences

The default path is reproducible and usable without network access, but operators must maintain trusted anchors, retain matching snapshots and make authority decisions separately. Strict scoping can require fetching the full original for verified completeness. Consider a separate transport ADR only after the [roadmap gates](../ROADMAP.md) have evidence and owner authorization.

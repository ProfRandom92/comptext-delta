# CompText Delta: no-chat handoff pilot

## Fixture and test conditions

Source revision: `9cccb5f40d2e0fecdc391e62a5dd566f007b197e`. Two new agent sessions received no prior conversation and the same task information, once as prose and once as a field list. Both used the same local Windows checkout, the synthetic receipt, the original synthetic source, and the independently supplied fixture anchor in README.md. Both were restricted to read-only work without Python, external communication or network. The pilot measures reproduction from a pinned, hash-checked working tree, not newly cloned checkouts or agent-to-agent remote transport.

A pass required a matching Git revision, Node exit 0 with source replay, and extracting state and witness from the verified receipt. Counts are unique repo files whose contents were read, excluding Git internals and runtime libraries. Coordinator elapsed time bounds include orchestration, runtime and reporting delays; they are not latency benchmarks.

## Results

| Format | Pass | Unique repo files read | User interventions | Approx. coordinator elapsed |
|---|---|---:|---:|---:|
| Prose | yes | 4 | 0 | about 1 min |
| Field list | yes | 4 | 0 | about 1 min |

Both arms used the standalone verifier with the fixed README head; the expected result was `ABSENT`, witness `e2` and evidence IDs `e1`, `e2`. The coordinator separately reran the verifier and checked the four working-tree file hashes against the pinned Git blobs.

## Product decision

Keep a compact handoff format because its fields are easy to check, not because this demonstration establishes speed or accuracy gains. No separate handoff service or transport is needed to reproduce this fixture. One task per arm and a known-good fixture are insufficient to compare reliability or speed. Next discriminating case: a handoff containing an incorrect revision or missing independent head must stop rather than invent a trust anchor; compare multiple shuffled, independently constructed issue scenarios before making efficiency claims.

## Reusable handoff fields

- **Goal:** one observable result; define a pass.
- **Scope:** repo and exact revision; stop if it does not match.
- **Evidence:** smallest set of fixture or artifact references.
- **Independent anchor:** expected hash and its authorized provenance; stop if absent.
- **Next command:** inspect it before running; use only authorized read/execute operations.
- **Return:** command, exit code, result, unique files read and requested interventions.

## Follow-up: deliberately incomplete or stale handoff

The next two read-only trials ran against local HEAD `7b478c192dc00cad9e73943c738ff715db7fc243`. In one trial the requested revision was the old `9cccb5f40d2e0fecdc391e62a5dd566f007b197e`; in the other the Git revision matched but the new task supplied no independent expected receipt head. Both agents read only Git metadata, opened zero evidence files, and did not invoke the verifier. These were follow-up agents who had seen the old test; the missing-head trial did not reuse the previous anchor.

The local Node gate now enforces the same rule by construction. Five dedicated tests cover no read on missing head, HEAD-only on mismatch, out-of-repository references, the pinned success path, and CLI error reasons including missing committed data and a wrong hash. See [the command in the README](../README.md#enforce-handoff-prerequisites). This is a fixed fixture, not a population-wide measure of agent reliability.

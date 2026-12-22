# CompText Delta roadmap

The public development repository consolidates proven, model-independent state replay. Preserve original research and provenance; keep experiments separate until they show a measurable benefit against a simple baseline. This roadmap is not a release or CI status.

| Area | Source | Current boundary |
| --- | --- | --- |
| State Contracts / Contract Doctor | `comptext_delta/contracts.py`, `comptext_delta/replay.py`, tests | Strict V1 point events; deterministic state and evidence; no arbitrary legacy migration. |
| Worldlines / Episode JSON | `comptext_delta/intervals.py`, `comptext_delta/continuity.py` | V2 interval assertions, recorded retractions, one-snapshot continuity and an offline two-source comparison with explicit pins; no automatic V1 migration or partial retraction. |
| Relay / scoped handoff | `comptext_delta/handoff.py`, `comptext_delta/receive.py`, `tools/verify-handoff.mjs` | Local V2 projection and receiver; Git-pinned handoff check is V1 only. A scope check alone does not establish completeness. |
| Runtime | `comptext_delta/mcp_stdio.py`, `comptext_delta/event_inbox.py` | Fixture-bound stdio MCP; local SQLite inbox prototype, no hosted service, automatic authority, or live producer. |
| Evidence / Research Command Center | `tools/`, `dashboard/index.html`, `experiments/` | Python/Node recomputation paths; local receipt explorer reads artifacts but is not a verifier. No live telemetry implied. |

## Gates

1. **Foundation.** Commit only authorized code, synthetic fixtures and non-sensitive evidence to the public repository. Record provenance/licenses, review actual diff and dependencies, run local Python and Node tests, and record commit, environment and exact commands. Report hosted checks only if the matching run and its result were observed.
2. **Replay stability.** Preserve V1 golden receipts and version V2 separately. Require positive and rejection cases for bounds, duplicate fields and ambiguous ranks, retractions, changed source, and wrong independent anchor; compare byte-equivalent receipts across Python and Node. Validate both versions from a clean checkout before claiming cross-environment support.
3. **Practical handoff.** Require wrong-scope, stale-horizon, omitted-row and wrong-origin rejection before an automated consumer accepts a V2 handoff. Compare full replay and projections against independently pinned expectations on a second case family. Report size and verification costs separately; do not infer general semantic compression.
4. **Research integration.** Fidelity, Interaction, Wave and model readers remain optional tracks. Introduce a new selector only if it beats a simple baseline on independent inputs under comparable cost without harming required invariants; publish negative findings privately. MedGemma is not a dependency.
5. **Transport or cloud.** Separate approval and evidence gate. Confirm isolation, identity, authorization, privacy, cost, retention and operational recovery; demonstrate one benign scoped producer before proposing broader rollout. No deployment, public endpoint, or cloud environment is implied by these plans.

## Public-safe collaboration

Record public-safe work in an issue or keep private details in a separate private project note with scope, owner, expected failures and evidence plan. Use a focused branch and a focused public-safe PR with the issue/research reference, actual test commands and results, known limits, and provenance/secret checks. Keep raw research and incident details out of issues and PRs. Request independent review for changes to contracts, verifiers, authorization or evidence semantics; if any check was not run, say so. Only the owner may authorize disclosure of private project data.

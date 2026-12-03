# Foundation acceptance record

## Verified locally on ProfRandom

Pinned clean Git checkout: `9005abd8d366149cf0727f907b6efef42f9e313f`.
Python 3.12.10 and Node 24.16.0. The clean checkout ran the unified command:
**44 Python tests, 19 Node tests** (cross-runtime pinned V1/V2 vectors),
plus two successful and three fail-closed synthetic handoff scenarios.
Repository scan: 73 tracked blobs, no findings under the implemented rules.
The scanner is heuristic, ignores untracked data and does not attest history.

Built `comptext_delta-0.1.0-py3-none-any.whl` offline; observed wheel SHA-256
`a2b004ce8f762e11acacb671df2d9e7324963f12685fd9f29f2fe62b97f6bf4b` for this run, not a byte-reproducible-build claim.
Installed into a fresh venv from outside the checkout, no index or runtime
dependencies. Installed producer and strict receiver verified the full
museum origin and returned witness `standard-hours`. The initial Windows
`ensurepip` bootstrap failed after source tests and build; using host pip
with `--python` targeting a pip-less venv was tested successfully.

A fresh no-chat agent started from AGENTS.md, ran the documented E2E and
identified a missing direct link to build/clean-checkout instructions. The
agent observed a concurrent checkout move; treat that first run as an
onboarding check, not a pinned-checkout verification. The local clone
provided the exact-revision proof. See the [scoped handoff pilot](scoped-agent-handoff-pilot.md)
for independent recipient evidence and the [follow-up issue](https://github.com/ProfRandom92/comptext-delta/issues/3).

## Hosted blockers (not run)

Repo is private, Actions enabled and no hosted runs were recorded at preflight.
Billing usage returned HTTP 404 with insufficient account-scope access;
included quota and an effective no-overage guard were not verified.
No hosted runner dispatched and no CI run ID claimed. No budget or visibility
changed. Workflow reviewed as manual-only with a default-off cost-attestation
input; this input is not the billing gate. See the
[hosted CI issue](https://github.com/ProfRandom92/comptext-delta/issues/2).

Native Windows execution and a fresh Dot agent run were observed. On the local
Codex CLI, cloud task listing returned zero tasks; that does not enumerate
configured environments. No new native Work task or repo-linked Codex Cloud
run was proven. [Setup handoff](codex-cloud-smoke.md). Existing timed continuation
and local stdio MCP are distinct; no external event subscription or plugin launch.

## Parallel product work

The independent P2 design is recorded as a next-step hypothesis:
five synthetic scopes, 13 repeated row occurrences vs 6 unique rows if a
recipient is authorized for the union. Compare serialized bytes, verify exact
replay/receipt scope, require zero cross-recipient disclosure, and include a
no-overlap fallback to separate packets. No production transport was added.
[Work package](https://github.com/ProfRandom92/comptext-delta/issues/4).

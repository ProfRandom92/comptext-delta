# CompText Δ

![CompText Delta and COMPY Infinity: a violet dragon and cyan phoenix surround a gold-centered infinity loop, with Compy beneath the Delta mark.](branding/banners/readme-hero.jpg)

**COMPTEXT Δ — The Infinite Context**

**COMPY ∞ — Guardian of Knowledge**

**Reconstruct what was true, what was known at the time, and which records support the answer.** CompText Δ is a model-independent, offline toolkit for bitemporal replay and verifiable handoffs.

[Quickstart](#quickstart) · [Interfaces](#interfaces) · [Trust model](#trust-model) · [Validation](#validation) · [Visual guide](docs/visuals.md) · [Roadmap](docs/ROADMAP.md)

> **Public development repository.** Run locally with synthetic examples. Public source visibility is not an open-source license, a packaged release, a registered plugin, a hosted deployment, or a hosted CI result.

## Why Δ?

A normal snapshot can tell you the latest status. It cannot necessarily tell you what a teammate knew **before** a correction was recorded. Δ keeps those questions separate:

- **Effective time:** When did a fact apply?
- **Recorded cutoff:** What information was available when we made the decision?
- **Witness:** Which assertion supports the returned state? What evidence or recorded retraction explains the result?

Replay one subject at two cutoffs to explain a change, export only the evidence needed for a handoff, or verify a received projection against the original source. None of these tasks requires a model, API key, or network connection.

![Bitemporal replay of the synthetic museum fixture: cutoff 2 PRESENT, cutoff 4 ABSENT, cutoff 7 PRESENT after retraction.](docs/assets/bitemporal-replay.svg)

*Illustration of the series and window queries; the complete runnable commands and independent pins follow. See the [accessible visual guide](docs/visuals.md).*

## Quickstart

**Python 3.10+**, no runtime dependencies. From the repository root in PowerShell, create a synthetic museum handoff in a new scratch directory:

~~~powershell
$work = Join-Path ([System.IO.Path]::GetTempPath()) ("comptext-delta-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $work -ErrorAction Stop | Out-Null
$packet = Join-Path $work 'museum.packet.json'
$source = 'examples/museum.json'
$anchor = 'c01202d6f74c3a50771f3fec1815a39f8bf799fc40aa08ef4df14b64e89556ca'

$raw = python -B -m comptext_delta.handoff $source --subject museum:meteorite --effective 13 --through 7
if ($LASTEXITCODE -ne 0) { throw 'Handoff generation failed' }
New-Item -ItemType File -Path $packet -Value $raw -ErrorAction Stop | Out-Null
~~~

Run the strict receiver directly from the checkout. The installed equivalent is **`comptext-delta-decide`**; use either with the same arguments.

~~~powershell
$decide = @('-B', '-c', 'from comptext_delta.receive import decision_main; raise SystemExit(decision_main())')
$scope = @($packet, '--subject', 'museum:meteorite', '--effective', '13', '--origin-source', $source, '--origin-head', $anchor)

python @decide @scope --recorded 7
python @decide @scope --recorded-series 4 7
~~~

The example keeps *effective day 13* fixed. The museum's gallery-service assertion was known at cutoff 4; its later retraction changes which assertion wins by cutoff 7.

| Recorded cutoff | Verified state | Witness | Explanation |
| ---: | --- | --- | --- |
| 4 | `ABSENT` | `gallery-service` | The service closure is known, but its cancellation is not. |
| 7 | `PRESENT` | `standard-hours` | `cancel-service` retracts `gallery-service`; the earlier assertion applies again. |

Each success includes `origin_verified: true` and a receipt identifying the scoped projection. `--recorded` emits one JSON result; `--recorded-series` accepts up to 64 cutoffs and emits one verified result per line (NDJSON), in request order. The series buffers at most 8 MiB. If any cutoff, the origin, or the output limit fails validation, the series emits no receipts. Add `--show-status` for a separate diagnostic line on stderr.

### See what happened between two matching states

~~~powershell
python @decide @scope --recorded-window 2 7
~~~

Both cutoffs resolve to `PRESENT` with witness `standard-hours`. The window still reports
the day-4 `gallery-service` assertion and its day-7 retraction, in that order. The
window is open at the start and closed at the end: `(before, after]`. It covers one
subject and effective date within one verified source snapshot, not updates to
a different snapshot. Both cutoffs must fit the packet horizon. Projection
heads are not full-source heads. To save and inspect this window:

~~~powershell
$window = Join-Path $work 'museum.window.json'
$report = python @decide @scope --recorded-window 2 7
if ($LASTEXITCODE -ne 0) { throw 'Window verification failed' }
New-Item -ItemType File -Path $window -Value $report -ErrorAction Stop | Out-Null
~~~

Open [dashboard/index.html](dashboard/index.html) locally and select the new JSON
file. The explorer shows both cutoffs, the event order, and any retraction target.
It checks the import shape, not the claimed origin or hashes. The view displays
at most the first 100 events; the exported JSON is unchanged.

You can also open [the included V2 receipt](examples/intervals.receipt.json) or a
single-cutoff receiver export. Multi-line series (NDJSON) are not supported.

## Compile a task-specific context brief

`python -B scripts/demo_context.py` runs an offline museum guide from a
[source](examples/context-museum-source.json) and a separately pinned
[obligation contract](examples/context-museum-contract.json). Opening
instructions require a step-free route, which in turn requires an offline map.
Delta emits only the applicable notes and their assertion IDs. At knowledge day 5
the lift is under review: the compiler emits blockers but no operational text.
By day 7 the blocking assertion has been retracted and the brief is ready again.

The installed command is `comptext-delta-compile-context`.
See [inputs, safeguards and comparison](docs/context-compiler.md).
This is an offline context compiler, not an executor or an access-policy engine.

![Fail-closed compiler: day 5 blocks route with no note text, day 7 restores three required notes.](docs/assets/fail-closed-compiler.svg)

*The diagram summarizes the checked museum example; blocker metadata is still emitted.*

## Interfaces

| Interface | Use it for | Boundary |
| --- | --- | --- |
| `comptext-delta` / `comptext-delta-intervals` | Reconstruct point events (V1) or intervals and retractions (V2); verify receipts. | V1 and V2 stay explicit and separate. |
| `comptext-delta-handoff` | Export V2 assertions and retractions for one subject, effective time, and maximum recorded cutoff. | A projection is not a complete journal or a proof of completeness. |
| `comptext-delta-decide` / `comptext-delta-receive` | Require source verification for automation, or inspect a clearly unverified packet in diagnostic mode. | Diagnostic replay is not decision evidence. `receive --require-origin` stays available. |
| `comptext-delta-continuity` | Compare state, witness, evidence, and retractions at two recorded cutoffs. | Both answers are recomputed from one source snapshot. It compares observations, not causation. |
| `comptext-delta-mcp` | Let a local client query a fixture or a strictly verified, operator-pinned handoff. | Read-only stdio; no listener, hosted plugin, or registration. |
| [Offline receipt explorer](dashboard/index.html) | Inspect states, witnesses, evidence, retractions, and Flight Recorder stages. | Displays artifacts, not live telemetry. The explorer does not perform source verification. |
| [Standalone Node verifiers](tools/) | Recompute receipts from the original source in a second runtime. | Supply an independent expected receipt head; no npm packages required. |

### Local MCP: pin once, inspect repeatedly

Using the scratch packet, source, and independent digest from the quickstart, configure a local stdio client to launch:

~~~powershell
python -B -m comptext_delta.mcp_stdio --scoped-packet $packet --origin-source $source --origin-head $anchor --subject museum:meteorite --effective 13 --through 7
~~~

The server verifies the configured packet against the full source before initialization. It exposes only `verified_handoff` with arguments such as `{"recorded":7}`. Callers cannot choose file paths, hashes, subjects, or effective dates. A cutoff beyond the operator's bound returns an error without a receipt. Start a new process to use a new snapshot.

![Operator-pinned local MCP: startup verification, rejection of caller scope overrides, and verified scoped response.](docs/assets/operator-pinned-mcp.svg)

*Illustrative response fields, not literal MCP wire output. Integrity verification does not grant authorization.*

Legacy fixture interfaces are independent: `--fixture examples/synthetic.json` offers `replay` (V1); `--event-version v2 --fixture examples/intervals.json` offers `replay_intervals` (V2). Each takes `subject`, `effective`, and `recorded`, with the fixture still chosen by the local operator.

### Replay and check from source

~~~sh
python -B -m comptext_delta replay examples/synthetic.json --subject x --effective 5 --recorded 9
python -B -m comptext_delta.intervals replay examples/intervals.json --subject x --effective 5 --recorded 9
python -B -m comptext_delta.continuity examples/intervals.json --subject x --effective 5 --before 8 --after 9
~~~

V1 uses the latest eligible point by `(effective, recorded)`. V2 uses half-open validity intervals `[start, end)`, then selects the latest eligible unretracted assertion by `(start, recorded)`. A recorded retraction affects a whole earlier assertion without deleting it. An explicit `WITHDRAWN` assertion is a state, not the same operation as a retraction. Both contracts reject ambiguous ranks and duplicate fields instead of guessing. For the input shapes and concrete cases, see the [V1 fixture](examples/synthetic.json), [V2 fixture](examples/intervals.json) and [implementation](comptext_delta/).

Use `--receipt OUTPUT` to save a new receipt without overwriting an existing file (requires a filesystem with hard links). To verify using Python, use the matching V1 or V2 command's `verify` subcommand with the receipt path, `--input ORIGINAL`, and `--head TRUSTED_RECEIPT_SHA`.

Cross-runtime verification from the repository root:

~~~sh
node tools/verify-receipt.mjs examples/synthetic.receipt.json examples/synthetic.json --head 567972544dd78fe9bfabe403dbc18955da0f394a7417a004086033edc74a8ce6
node tools/verify-intervals.mjs examples/intervals.receipt.json examples/intervals.json --head 9c41a8bb8f58b7f5fd5d04a013b28cd4ce53a7ca8375bb779da6c1df6a49f20a
~~~

![Cross-runtime receipt verification: Python and standalone Node.js check the same trusted V2 fixture head.](docs/assets/cross-runtime-parity.svg)

*Illustration of the pinned synthetic V2 receipt; not a new performance benchmark.*

For a Git-pinned **V1** handoff, use `node tools/verify-handoff.mjs --revision PINNED_GIT_SHA --head TRUSTED_RECEIPT_SHA --receipt examples/synthetic.receipt.json --source examples/synthetic.json`. It checks the exact local revision and reads evidence from its committed blobs, not mutable working-tree paths. It does not check remote freshness.

### Compare two independently pinned source snapshots

Use the full V2 source files, not handoff packets or receipts. Supply each
canonical source SHA-256 from a separate trusted reference. These are hashes
of the validated event rows sorted by ID and encoded by Delta's canonical JSON,
not raw file hashes and not receipt heads. The two references may match if only
the knowledge cutoff advances.

With the museum variables from the quickstart, try a cutoff-only change:

~~~powershell
python -B -m comptext_delta.snapshots $source $source --old-sha256 $anchor --new-sha256 $anchor --subject museum:meteorite --effective 13 --before 2 --after 7
~~~

The installed equivalent is `comptext-delta-compare`. For two versions, pass the
old and new paths and their respective trusted hashes. This example reports:

| Field | What it means | Museum example |
| --- | --- | --- |
| `sources_changed` | Canonical full journals differ, ignoring formatting and row order. | `false` |
| `prior_history` | Added, removed or modified applicable IDs at the **old** knowledge cutoff. | All three lists empty. |
| `window_events` | Applicable events from the **new** journal, after the old cutoff through the new one. | `gallery-service`, then `cancel-service`. |
| `before` / `after` | Winning state and witness, old then new, at a fixed effective date. | Both `PRESENT`, witness `standard-hours`. |

![Snapshot comparison: identical source pins and endpoint states, no prior-history changes, two events in the window.](docs/assets/snapshot-compare.svg)

*The example compares cutoffs within the same canonical source; the event window exposes a round-trip.*

Invalid pins, malformed sources or reversed cutoffs produce exit code 2 with no
JSON. This checks equality against supplied references, not source identity,
authorship, permission, or whether the records reflect reality. A prior-history
change is not an accusation of tampering. The comparison schema is CLI-only;
the dashboard imports the separate single-source window export above.

## Trust model

**A matching hash is not an identity, signature, or authorization.** A packet can be internally valid yet omit a relevant assertion or retraction. Strict receiving requires an authorized full source and its canonical digest, obtained independently of the packet. It recomputes the expected projection and refuses a mismatch. Do not copy a digest from an untrusted artifact and treat it as trusted.

The origin digest and receipt head are different anchors. A scoped receipt describes the **derived projection**, not the full source. Keep the matching source snapshot for historical replay; later changes can invalidate the anchor for a different snapshot. The dashboard labels source verification imported from an export as **reported**, not independently verified. Artifact identifiers can be sensitive even without free-text notes.

## Validation

| Evidence | What it covers |
| --- | --- |
| [Independent inventory oracle](docs/v2-independent-oracle.md) | Explicit states, witnesses, and retraction boundaries in a separately specified V2 fixture. |
| [Continuity / handoff benchmark](docs/continuity-handoff-benchmark.md) | Serialized size and question coverage; unanswered questions stay distinct from incorrect answers. |
| [Independent recipient pilot](docs/scoped-agent-handoff-pilot.md) | Verifiable, merely reconstructed, and too-stale handoffs; matching bytes are not proof of a trusted origin. |
| [Strict CLI series vs local MCP](docs/verification-runtime-benchmark.md) | Three-way, process-inclusive timing and verified receipt parity. |
| [Engineering foundation](docs/foundation-verification.md) | Pinned local checkout, offline wheel install, strict installed end-to-end test, and explicit hosted blockers. |

~~~sh
python -B scripts/validate.py all
python -B scripts/repo_guard.py
~~~

**Which interface should I use?** For cutoffs known up front, use CLI series;
for interactive local clients, use MCP. In a synthetic twelve-cutoff test,
both took roughly half a second on the tested host. The earlier speedup
was against launching a fresh CLI process for every cutoff.

The unified suite uses Python and Node. For an offline wheel, an install outside the source tree, or local CI policy, follow [DEVELOPING.md](DEVELOPING.md). The repo guard is heuristic, not evidence that the whole history is secret-free. Hosted CI must not be dispatched without confirmed included quota and an effective no-overage guard.

## Project guide

- **Build and contribute:** [Developer setup](DEVELOPING.md) · [Agent contract](AGENTS.md) · [Changelog](CHANGELOG.md)
- **Understand the implementation:** [Project state](PROJECT.md) · [Architecture decision](docs/adr/0001-offline-trusted-boundaries.md) · [Roadmap](docs/ROADMAP.md)
- **Work with evidence:** [Verify a receipt](skills/verify-delta-receipt/SKILL.md) · [Resume a verified work item](skills/resume-delta-work/SKILL.md) · [Offline Event Inbox](docs/event-inbox.md)
- **Infrastructure status:** [Native capability evidence](docs/native-capabilities.md) · [Codex Cloud smoke-test handoff](docs/codex-cloud-smoke.md)
- **Handle data and assets:** [Security](SECURITY.md) · [Provenance](PROVENANCE.md) · [Brand guidelines](BRAND_GUIDELINES.md) · [Logos and mascot](BRAND_GUIDELINES.md#assets) · [Agent branding skill](skills/comptext-branding/SKILL.md)

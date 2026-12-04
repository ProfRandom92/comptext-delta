# Project state

Anchor: verified CompText Research checkpoint 024, SHA-256 5b238f6bf3f85e886924bc73bc17faa70e5ea90108ef6535600f5fae2422f59c. Research workspace is separate and not committed.

## Decisions and integration
- Make the trustworthy, model-free path the default: State Contracts for input; Worldlines/Episode JSON semantics for exact point replay; scoped evidence selection; a linked Flight Recorder and human-readable receipt explorer.
- Contract Doctor is a stricter interoperability and malformed-input test suite, not a migration promise for arbitrary legacy compilers. Verify supports a trusted head and optional source replay.
- Fidelity Lab and Interaction Lab stay research tracks with independent experimental fixtures. Do not prescribe semantic ranking until evidence supports it. Relay can later provide a transport/API; transport must not set the trust anchor implicitly.
- MedGemma archive remains a negative/limited reader result. No runtime/model dependencies in the product. Continuity Differential is a separate candidate for verified state differences, not bundled without a use case.

## Acceptance and roadmap
1. Local CLI replay/verify with documented deterministic result; boundaries, malformed input, tampering, privacy, and 3,136 SQLite comparisons. No writes on validation failure.
2. Next: genuinely separate codecs/adapters under private source review; a corpus of malformed but competing dialects; explicit interval/retraction contract and decision on conflict reporting. Never silently reinterpret v1.
3. Next: a stdio MCP read-only adapter for a user-selected fixture, and cross-language canonical test vectors. No network service by default.
4. Future: searchable replay dashboard and independent benchmark with unknown timestamps and cross-case links. Research/engineering work should run separately unless experiments genuinely depend on the core.

## Status
Compy integrates; independent audit checked prior evidence/license and validation designed the acceptance vectors. Dashboard implementation is local/offline. Codex Cloud environment not established by this inception repo; do not start an unverified paid or external instance.

## Native capability expansion

- Scope: local read-only, fixture-bound MCP replay; offline reference-only Event Inbox; two source workflow skills. See [capability evidence](docs/native-capabilities.md).
- Verified paths: exact CLI/MCP result match, strict input failures, atomic fan-out, persisted subscriptions and a concurrent retry run. Tests are synthetic, local and dependency-free.
- Open: named Codex Cloud environment and clean cloud smoke test, real client registration and interoperability, external MCP Events standard transport. No unrelated original research artifacts were migrated.
- Next: a non-CPython canonical receipt verifier over checked-in vectors, then an independent handoff from a clean checkout. For an event pilot, choose only one producer after authenticated transport and source re-verification are available.

## Delta receipt portability

The standalone Node verifier now recomputes state, evidence selection, and the complete v1 trace from the original source. Python and Node produced 77 byte-identical receipts in the checked synthetic family on ProfRandom (Node 24.16.0 and Python 3.12.10). The fixed receipt and head exercise the Node path without Python. Tampering, changed source, untrusted head, duplicate JSON members, invalid input and noncanonical receipt bytes are rejected. This does not establish portability to other platforms or signed provenance. Next: independently repeat a clean-checkout handoff and compare time, files read, and interventions against a free-form handoff.

## No-chat handoff

The [handoff pilot](docs/handoff-pilot.md) reproduced the pinned synthetic receipt in two fresh agent sessions with no manual intervention. It does not show a measurable format advantage. Keep the compact checklist; next try intentionally incomplete or stale handoffs with an explicit stop condition, before automating transport.

## V2 replay and provenance boundary

Separate Python interface with half-open intervals and append-only retractions.
Five new tests include 1,568 SQLite cross-check queries (result, witness, live
evidence and retraction pairs), CLI replay/verification and a byte-exact legacy
v1 fixture. No claims about real-world accuracy or performance. The Node verifier,
MCP adapter and dashboard are not v2 yet. Next use an independently designed
event family and pinned cross-runtime v2 vectors before promoting v2 interfaces.

## Independent V2 fixture

The [independent inventory oracle](docs/v2-independent-oracle.md) matched all
14 pre-specified complete answers. No V2 production logic changed. Next pin
cross-runtime v2 receipt vectors; existing Node/MCP/dashboard remain V1.

## V2 cross-runtime parity

Node now reimplements the V2 replay and uses the existing bounded JSON parser
and canonical encoding helpers. The 14 independently specified inventory cases
match Python byte for byte; the frozen receipt hash vector file SHA-256 is
`28e04e8bef930e9788eb1d8e0df024806e1dedf87af1a0020ffbfa5b13232302` (LF file bytes).
The demo is verifiable without Python using the independent expected fixture
head in README. No interface switched implicitly. Next: opt-in V2 in a narrow
read-only surface, keep V1 defaults and test mixed-version rejection.

## Opt-in V2 stdio

Local MCP enables V2 only through an operator flag. The V2 tool yields
byte-identical frozen receipts and rejects mismatched fixtures prior to
handshake. No network or registration changes. Next consider V2 evidence
inspection in the local dashboard without replacing its working V1 view.

## Offline V2 evidence view

The existing local receipt explorer now renders both schemas, with labeled
time cutoffs and separate V2 retraction pairs. Five Node DOM-harness tests use
the actual synthetic receipts and check the invalid/race paths. No browser
or live deployment was used. The pinned Git handoff verifier still uses V1.

## Continuity diff (V2)

One offline input snapshot, fixed subject/effective time, and two knowledge
cutoffs. Independently designed checks show why a state-only diff misses
evidence changes and why comparing surviving evidence IDs alone misses an
assertion that was entered and retracted between snapshots. The positive demo
matches the existing pinned V2 receipt head; the negative path rejects
reversed windows without opening the input. No new service, no UI/API changes.
Next: a practical independently designed handoff study with stale, missing
or conflicting evidence, measuring how much context the diff actually saves.

## Scoped V2 transfer baseline

A real local CLI now emits query-scoped journals, following the benchmark
counterexample to diff-only handoff. Scoped packets preserve all six answer
fields on six synthetic pairs; the diff intentionally stays a concise
change report. Neither format replaces the trusted full snapshot. Next:
test another independently designed domain and reject attempts to reuse
scoped packets outside their stated scope before wider integration.

## Scoped V2 receiver

Local receiver now enforces subject, effective time and maximum recorded cutoff.
An independent museum family yielded five expected full/scoped answers, including
retraction fallback and an adjacent validity boundary. A deliberately omitted
row was internally consistent and therefore only verifiable using the original
source and independent head; it was rejected in that mode.
Pinned museum expected-result fixture SHA-256 (LF bytes):
`6de850c40ea735d0bda096e25ad03d93b266173d80e7f35ef69bf6801e8b4101`.

Next: exercise producer→receiver as a staged agent handoff in at least two
trusted-source cases and two intentionally incomplete cases; record where
verification is possible, and abstain rather than using unverified evidence as
authority. Do not auto-publish or make the dashboard a decision authority.

## Scoped producer-to-consumer pilot

Two fresh recipient sessions confirmed two verified, one unverified and one
stale/blocked synthetic handoff. Receipt equality is not origin equality.
Use strict `--require-origin` for decision automation; leave diagnostic mode
explicitly unverified. Next: test a multi-subject handoff where scoped packets
overlap and compare a deduplicated batch with single-packet results before
considering any transport integration.

## P0 foundation

[Foundation evidence](docs/foundation-verification.md) records the verified
clean checkout, offline wheel install and strict installed end-to-end demo,
and why hosted CI remains pending. Pick up approved work from the
[roadmap](docs/ROADMAP.md) and [private issues](https://github.com/ProfRandom92/comptext-delta/issues).
The [scoped handoff pilot](docs/scoped-agent-handoff-pilot.md) remains the
starting point for the independent batching experiment, not a transport rollout.

## Receiver verification status

The optional --show-status reports projection_only, origin_verified, or
rejected on stderr without changing stdout or exit status. An unverified
projection is not a completeness or authorization claim. For source
verification, use --require-origin, the full source and its independently
obtained hash. The offline dashboard can open receipts and receiver exports.
An imported verification claim is labeled as reported, not independently
verified by the dashboard. Rejected files clear the previous result.

## Two-source comparison
CTD-SNAP-001 and CTD-SNAP-002 motivated a local CLI with two independently
supplied full-source digests. Source-hash changes, changes in previously visible
scope, and events visible after the old cutoff are separate facts. The contract
does not imply identity, authorization, semantic equivalence, or completeness
outside the declared source files. The seven trail vectors cover the second
synthetic domain; the installed example uses two museum snapshots and checks
old and new state witnesses. See the [usage example](README.md#compare-two-independently-pinned-source-snapshots).

## Contract-compiled context

First vertical slice beyond replay: a fixed task contract defines mandatory
information and transitive prerequisites. The V2 kernel identifies eligible
witnesses; the compiler assembles a small ordered brief with no action executor.
The dependency chain and blocked/recovered states are tested through the actual
CLI and the installed command. The museum fixture is synthetic; no model or
general retrieval superiority is claimed.

See [the restore checklist transfer test](docs/context-restore-benchmark.md) for
CTD-CTX-002: eight frozen synthetic cases, BM25 and a maintained keyed baseline.

[CTD-CTX-003](docs/shared-rule-experiment.md): central direct policy tied the
graph on 16/16 decisions and on the number of policy edits. No new runtime.

[CTD-CTX-004](docs/evidence-coherence-experiment.md): required presence is not
copy coherence. A strict composite-key comparison matched 10/10 lab cases.

[CTD-CTX-005](docs/artifact-byte-experiment.md): 9/9 outcomes with pinned
fixture bytes; matching labels alone falsely accept seven negative cases.

[CTD-CTX-006](docs/wheel-byte-repro-experiment.md): two pinned local Wheel
builds matched exactly; a changed build timestamp preserved members, not bytes.

[CTD-DOG-001](docs/resume-dogfood-results.md): three local task packages
and nine isolated planning responses, compared against document and manual
handoffs. The compiled packet is a checkable sidecar, not native memory.

[CTD-DOG-002](docs/resume-execution-results.md): all three context arms
completed the same real read-only check once the tool-return budget was
adequate. No relative performance advantage demonstrated.

[CTD-DOG-003](docs/resume-verifier-results.md): all three context arms
selected the scoped MCP verifier and passed the same local tests. No relative
selection advantage; retain the compiled packet as an optional proof sidecar.
Next: compare a status-only local interface to a simple pinned manifest.

[CTD-DOG-004](docs/minimum-status-results.md): direct pinned manifest and
compiler projection tied 12/12 on immutable status queries; the direct
version had materially lower measured in-process cost. No new MCP surface.
Next: test a multi-revision workflow against an equally maintained manifest.

[CTD-DOG-005](docs/multirevision-status-results.md): direct bitemporal manifest
and replay projection tied 54/54 and five logical edits on synthetic corrections
and retractions. No status-only API promotion. Next compare version-coherent
evidence under equal, independently verifiable source information.

[CTD-DOG-006](docs/review-continuity-results.md): scoped review binding and
structural explanations validated against direct checks. No new core API.

[CTD-CTX-007/008](docs/context-payload-results.md): payloads beat full
notes in a frozen fixture, but matched a keyed baseline byte-for-byte
under the same row schema. Alternative evidence routes matched direct
SQLite in 11 cases; keep composition outside the core.

## Local resume archive provenance

The opt-in resume output wraps the same brief with the historical source
baseline it describes and locally observed Git HEAD. The curated JSON
files were introduced later (`c255a4d`); the baseline is not their Git
revision. The brief identifies their contents by separate pins. It is not a live project-state
query and carries no action authority. The ordinary output remains
unchanged. See [the resume skill](skills/resume-delta-work/SKILL.md).

## Context transfer gate

[Transfer decision and counterevidence](docs/context-transfer-gates.md):
fixed Resume has no route choices, and an unchanged archive can coexist with
changes in the current Git workflow. Keep the route optimizer and shared
dictionary out of production until an independently authored workload
demonstrates a benefit against the maintained keyed baseline.

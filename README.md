# CompText Δ

![CompText Delta and COMPY Infinity: a violet dragon and cyan phoenix surround a gold-centered infinity loop, with Compy beneath the Delta mark.](branding/banners/readme-hero.jpg)

**COMPTEXT Δ — The Infinite Context**

**COMPY ∞ — Guardian of Knowledge**

[Brand guidelines](BRAND_GUIDELINES.md) · [Logos and mascot](BRAND_GUIDELINES.md#assets) · [Agent branding skill](skills/comptext-branding/SKILL.md)

Model-independent, offline temporal replay with deterministic evidence selection. First use case: answer “what did we know about this item as of two cutoffs?” and hand a verifiable receipt to another agent.

Requires Python 3.10+ and an ordinary local filesystem supporting hard links for receipt writing. No Python dependencies, model, credentials or network. From checkout:

```powershell
python -B -m comptext_delta replay examples/synthetic.json --subject x --effective 5 --recorded 9 --receipt demo.receipt.json
python -B -m comptext_delta verify demo.receipt.json --head 567972544dd78fe9bfabe403dbc18955da0f394a7417a004086033edc74a8ce6 --input examples/synthetic.json
python -B -m unittest discover -s tests -v
```

Expected example: ABSENT, witness e2, evidence e1 then e2. Omitting --receipt prints the same JSON without writing. Existing receipts are never overwritten. With a trusted head but without --input, verify checks receipt consistency only; with --input it independently recomputes the receipt using the original input and compares. A hash chain is not a signature, does not identify a sender, and requires a separately trusted head; do not treat a head read from the same untrusted file as a trust anchor. Receipts contain subject and event identifiers, not note text; identifiers can still be sensitive. The local offline dashboard opens receipt JSON only; the CLI remains the integrity verifier.

## Contract v1

The input has exactly schema (comptext.delta.events.v1) and events (array). Each event has exactly id, subject, effective, recorded, state. Times are integer ordinals in signed range −2147483647 to +2147483647; caller owns the time unit. State is PRESENT, ABSENT, or WITHDRAWN. UNKNOWN means no matching event and is never an input state. Event IDs are unique. Each subject must have a unique (effective, recorded) rank. Identifiers are at most 64 ASCII characters; input is UTF-8 bounded to 2 MB, 5,000 events. Duplicate fields are rejected, not silently normalized.

Replay selects same subject and effective ≤ cutoff and recorded ≤ cutoff, then orders by effective and recorded. Last eligible event is the witness. WITHDRAWN is an explicit new state, not deletion or retraction of historical records. Canonicalization belongs to this constrained schema only, not a general standard. Receipt stages: validated, selected, resolved. Input-order invariance refers to semantically identical validated event sets.

No private historical data, licensed source copies, model weights, secrets, or published releases. See PROJECT.md and PROVENANCE.md.

## Agent workflows

- Local read-only MCP replay: `python -B -m comptext_delta.mcp_stdio --fixture examples/synthetic.json`. The process operator chooses the fixture; callers supply only the subject and two time cutoffs. This is a local stdio server, not a hosted plugin.
- [Verify a receipt](skills/verify-delta-receipt/SKILL.md) and [resume a verified work item](skills/resume-delta-work/SKILL.md).
- [Offline Event Inbox](docs/event-inbox.md), [native capability evidence](docs/native-capabilities.md), [Codex Cloud smoke-test handoff](docs/codex-cloud-smoke.md).

## Verify independently with Node

From the repository root, no Python or npm packages required:

```sh
node tools/verify-receipt.mjs examples/synthetic.receipt.json examples/synthetic.json --head 567972544dd78fe9bfabe403dbc18955da0f394a7417a004086033edc74a8ce6
```

The example is synthetic; it reconstructs `ABSENT` with witness `e2`. For real receipts obtain the expected head via a trusted independent source. This verifier always needs the original source and accepts canonical v1 receipt bytes with an optional LF, not arbitrary JSON rewrites. A matching head does not establish authorship.
Run `node --test tests/receipt-parity.test.mjs` to compare independently recomputed receipts with Python; that test suite requires both runtimes.

## Enforce handoff prerequisites

Run from a trusted checkout, using the full revision and independent expected head
supplied for that specific handoff (do not substitute the current HEAD or a value from the receipt):

```sh
node tools/verify-handoff.mjs --revision PINNED_GIT_SHA --head TRUSTED_RECEIPT_SHA --receipt examples/synthetic.receipt.json --source examples/synthetic.json
```

The check uses Git and Node only. A missing head stops before Git or artifact
access; a revision mismatch stops before reading blobs or invoking the verifier.
It reads the evidence bytes from the pinned local commit, not mutable paths in
the working tree. Failure exits 2, emits a short reason on stderr and produces
no success output. The operator must independently establish the authority of
the supplied head; correct length or a matching hash does not establish who
approved it. Does not check remote freshness or authorize actions.

`node --test tests/handoff-gate.test.mjs tests/receipt-parity.test.mjs`
runs the boundary and parity tests. The parity suite requires Python.

## V2: intervals and recorded retractions (Python)

```sh
python -B -m comptext_delta.intervals replay examples/intervals.json --subject x --effective 5 --recorded 8
python -B -m comptext_delta.intervals replay examples/intervals.json --subject x --effective 5 --recorded 9
```

The same effective time produces `ABSENT` / `corrected` before the retraction
was recorded, and `PRESENT` / `original` once the retraction is known. A
plain `WITHDRAWN` assertion is instead a state with its own validity interval.
A true retraction never deletes the target event; the v2 receipt reports
the effective target/retractor pairs separately from surviving evidence.

A v2 assertion has one half-open validity interval `[start, end)` (`null`
for no end) and one recorded time. Among applicable live assertions the greatest
`(start, recorded)` wins. A retraction targets one strictly earlier assertion,
applies to its whole interval as of the retraction's recorded time, and cannot
be retracted itself. Ambiguous ranks/targets are rejected. There is no implicit
v1 migration, partial retraction, or authorization implied by a receipt.

Use `--receipt OUTPUT` to save a new receipt and
`python -B -m comptext_delta.intervals verify OUTPUT --input ORIGINAL --head TRUSTED`
to replay it. Verification uses the exact normalized set of source events, so an
appended event requires a new receipt; retain the old source snapshot for old
receipts. The V1 CLI remains independent; see the V2 interfaces below.

## Verify a V2 receipt with Node

```sh
node tools/verify-intervals.mjs examples/intervals.receipt.json examples/intervals.json --head 9c41a8bb8f58b7f5fd5d04a013b28cd4ce53a7ca8375bb779da6c1df6a49f20a
```

This standalone command needs neither Python nor npm packages. It rebuilds the
entire receipt from the original source, including the ordered retraction
trail. The example head is fixed separately here; supply an independently
trusted head for any other artifact. V1 and V2 verifiers remain separate. The
pinned Git handoff helper remains V1. Local MCP and the receipt explorer also support V2.

## Local MCP V2 (explicit opt-in)

```sh
python -B -m comptext_delta.mcp_stdio --event-version v2 --fixture examples/intervals.json
```

This local stdio process offers only `replay_intervals`, with the same three
query arguments as V1 (subject, effective, recorded). It accepts no request
paths or write operations. Without the version flag V1 and tool `replay`
remain unchanged. A fixture/version mismatch is rejected before handshake.
This is a local integration, not a hosted plugin. The pinned Git handoff helper still accepts V1 receipts only.

## Offline receipt explorer

Open `dashboard/index.html` locally and choose
`examples/intervals.receipt.json` or `examples/synthetic.receipt.json`.
Both schemas display the two time cutoffs, witness, evidence and Flight
Recorder stages. V2 additionally shows each excluded assertion and its
retraction event; V1 stays unchanged as a contract. The page has no network
access, does not follow files automatically, and labels integrity as
**unverified**. Use the independent CLI verification above for integrity checks
against an expected head; a receipt alone does not establish authority.

## Compare two V2 knowledge cutoffs

```sh
python -B -m comptext_delta.continuity examples/intervals.json --subject x --effective 5 --before 8 --after 9
```

This offline command holds the original source snapshot, subject and effective
time fixed and changes only the knowledge cutoff. It returns both replay
heads, change class (`state`, `witness`, `evidence` or `none`), net additions
and removals of evidence, newly effective retractions and the relevant
recorded events in `(before, after]`. The example resolves `ABSENT` to
`PRESENT` when `withdraw-correction` removes `corrected`.

Equal cutoffs are allowed; reversed cutoffs are rejected. This is not a
comparison of two source versions: both endpoints are recomputed from one
source, and the reported events are the applicable window, not a
counterfactual claim that each event changed the final state. Reported heads
are replay outputs, not independent signatures or approvals. For a trusted
check verify each endpoint separately against its independently known head.

## Export a scoped V2 journal for handoff

```sh
python -B -m comptext_delta.handoff examples/intervals.json --subject x --effective 5 --through 9
```

The packet contains the applicable assertions and their retractions through
the requested knowledge horizon. Its `data` can be replayed as a V2 source
for the declared subject and effective time at knowledge cutoffs at or below
that horizon, not for other queries. The origin hash is a pointer to the full
source, not evidence that the sender omitted nothing relevant. Preserve the
full source separately if independently verifying original receipt heads.
See [the handoff benchmark](docs/continuity-handoff-benchmark.md).

## Receive a scoped V2 handoff

From a shell that preserves native stdout bytes:

```sh
python -B -m comptext_delta.handoff examples/museum.json --subject museum:meteorite --effective 13 --through 7 > museum.packet.json
python -B -m comptext_delta.receive museum.packet.json --subject museum:meteorite --effective 13 --recorded 7
```

The receiver rejects the wrong subject, wrong effective time and a knowledge
cutoff beyond the packet before replay. A locally consistent packet returns
`origin_verified:false` when the original has not been checked. To check for
omitted or modified rows, provide both `--origin-source` and an independently
trusted `--origin-head`; the receiver hashes the full source and regenerates
the expected scoped subset. For the shipped museum fixture, use
`c01202d6f74c3a50771f3fec1815a39f8bf799fc40aa08ef4df14b64e89556ca` with `examples/museum.json`.
The resulting receipt still identifies the **projection**, not the full source.
This is source comparison, not authorship or authority verification.

For automation, use the installed `comptext-delta-decide` command with the
same packet, query, `--origin-source` and `--origin-head` arguments shown above.
It always requires origin verification and returns no receipt on failure;
no opt-in flag is needed. The caller must obtain the origin hash independently
of the handoff and use only a source it is permitted to read. A verified
projection does not authenticate the sender or authorize any action.
`comptext-delta-receive --require-origin` still works as before; diagnostic
mode remains available for explicitly unverified inspection.
See [the scoped agent handoff pilot](docs/scoped-agent-handoff-pilot.md).

## Local MCP: verified handoff

The operator selects a V2 handoff packet, an authorized full source, its
independently obtained **canonical origin digest**, and exactly one subject,
effective date and maximum recorded cutoff. No hash is taken from the packet
as a trust anchor. The process refuses to initialize unless the whole scoped
packet matches the projection from that source. Files are loaded once at startup;
restart to use a new snapshot.

Reproduce with the synthetic museum fixture from the repository root:

~~~powershell
$packet = python -B -m comptext_delta.handoff examples/museum.json --subject museum:meteorite --effective 13 --through 7
if ($LASTEXITCODE -ne 0) { throw 'Handoff generation failed' }
New-Item -ItemType File -Path museum.packet.json -Value $packet -ErrorAction Stop | Out-Null
python -B -m comptext_delta.mcp_stdio --scoped-packet museum.packet.json --origin-source examples/museum.json --origin-head c01202d6f74c3a50771f3fec1815a39f8bf799fc40aa08ef4df14b64e89556ca --subject museum:meteorite --effective 13 --through 7
~~~

Use a scratch working directory or choose a new output path before running the
packet creation command; do not overwrite existing exports. The server exposes
only **verified_handoff**. Its call arguments are **recorded** (for example 7),
not filenames, source digests, subjects or effective dates. The result is the
same scoped-result JSON as from **comptext-delta-decide** and can be saved as JSON
and opened in the offline dashboard. The museum fixture returns **standard-hours**
at recorded cutoff 7. A cutoff beyond the operator's bound returns a tool error
with no receipt.

The existing V1/V2 fixture modes and their tool names are unchanged. This is a
read-only local stdio process, with no listener, no deployment, no registration,
and no claim of changing runtime or organizational authorization. Do not mount
real private sources for clients that are not entitled to see the projections.
The offline dashboard continues to label the imported verification as reported,
not independently verified there.

## Development

See [local setup and CI policy](DEVELOPING.md), [agent workflow](AGENTS.md),
and [roadmap](docs/ROADMAP.md). Build/install and validation commands are
local by default. Hosted CI must not be dispatched before confirming quota
and a no-overage guard.

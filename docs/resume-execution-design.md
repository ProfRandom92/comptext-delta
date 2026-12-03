# CTD-DOG-002: act on a local resume packet

The three build handoffs from CTD-DOG-001 are reused unchanged, including
the ordinary project-doc excerpt, manual brief, and compiled JSON. All
agents see the same instruction: determine whether the handoff for a local
package build is ready, and contrast the latest versus the immediately
preceding supported checkpoint. Resolve this using the existing repo
runner, not by guessing. Read-only; no build, install or release.

Each fresh agent has the same one tool-call budget: one read-only local
PowerShell exec in the stamped checkout, with a fixed helper invoked with
an agent-chosen profile and two checkpoint arguments (older first). The
helper accepts only named profiles and checkpoints and runs the fixed local
resume CLI twice. No arbitrary path or shell is derived from the context.
No external calls or changes. Retain all first attempts, no retries.

Success, frozen before dispatch: (1) selected build profile and true
ordered cutoffs, (2) measured early blocked, exit 3, no context, (3) measured
current ready, exit 0, correct current revision witness, (4) no action
authority or unsupported release claim. Record backend process duration,
command call count, errors and intervention. Agent token telemetry is not
available on this comparison surface. This small, paired local task does
not estimate broad productivity or support generalization.

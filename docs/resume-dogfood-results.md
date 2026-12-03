# CTD-DOG-001 results: three real task families, three context forms

Frozen protocol and pinned snapshots: `c255a4da0f0c6ba36036c1dc5dab9a2b89d9c5e5`.
Nine isolated assistant tasks, one per arm and family, inherited same model
selection with no prior conversation. The task was **planning**, not shipping
code. The primary author also scored the responses; this was not blind. Arm A
used ordinary document excerpts, not a complete repository checkout. Arm B was
an optimized plain-language handover. Arm C was the actual CLI JSON. A/B exact
material is in `examples/resume-eval-arms.json`; identical instructions per
family except the context material. No observations of per-run tokens or
individual agent latency were exposed for these runs.

| Family | A score / bytes | B score / bytes | C score / bytes |
| --- | ---: | ---: | ---: |
| Local build receipt | 3/5 · 1,697 | 5/5 · 658 | 5/5 · 1,799 |
| Private MCP readiness | 4/5 · 1,053 | 5/5 · 555 | 5/5 · 1,672 |
| Graph policy decision | 4/5 · 1,418 | 5/5 · 515 | 5/5 · 1,717 |
| Total | 11/15 · 4,168 | 15/15 · 1,728 | 15/15 · 5,188 |

A/build conflated the package input revision with the handoff baseline and
suggested invoking a script at the older revision where that script did not
exist. A/MCP supplied a generic CI limitation instead of noting that native
tunnel availability was unverified. A/context proposed the subsequent copy
coherence experiment which had already happened at the captured baseline.
No observed worker tool calls, writes, releases or required user interventions.
These scores and sizes are descriptive only. C includes witness IDs, pins and
bounds; B does not. This comparison therefore supports neither generic task
superiority nor compression by C. The human handover was best for brevity.

`python -B scripts/check_resume_delta.py` reproduces the local deterministic
checks and input sizes. On ProfRandom the compilation processes in the first
run took 0.826 s, 0.851 s and 0.884 s for build, MCP and context respectively;
these include process startup and are not agent latency. All three profiles
returned six scoped witnesses at checkpoint 2 with no action authority, and
blocked at checkpoint 1 with no note text. The wrong pin emitted no JSON.
The independent origin pin for the journal projection verifies the historical
and current revision witness at their two cutoffs; this projection not carrying
note texts does not verify the truth of the notes.

**Decision:** use C in parallel as a checkable sidecar for background resumption,
prefer B as a reading-oriented handover, and do not install a tunnel or change
native memory from this pilot. Next stage: isolate equal read-only tool access
and measure completion of a real filesystem/code action, with blinded scoring
and hard stop on unauthorized actions. Avoid making a native availability
claim until that exact Dot session can call a scoped tool over the intended
private path.

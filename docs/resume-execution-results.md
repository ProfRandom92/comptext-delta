# CTD-DOG-002: local action, equal one-call budget

Protocol commits: `ddec194002ae8d3d68394d05eca6ca4d1b5477bd` (initial)
and `be448389f402852bda3a49135408f9699920e82c` (30-second return budget
declared before a fresh cohort). The C packet was the actual build profile;
A/B are the exact stored materials from CTD-DOG-001. The same read-only
PowerShell tool and helper on ProfRandom were available to every agent.
This was a real local readiness check, not a build or change.

| Cohort | A: docs | B: manual | C: compiled |
| --- | --- | --- | --- |
| 10-second return budget | Correct options, session pending | Correct options, session pending | Correct options, session pending |
| 30-second budget, new tasks | 4/4, one call | 4/4, one call | 4/4, one call |
| Material bytes (excluding common instructions) | 1,697 | 658 | 1,799 |
| Completed cohort: inner CLI seconds, earlier + later | 3.586 + 6.384 | 5.189 + 2.029 | 1.808 + 2.457 |

First attempts were tool-return censored, not demonstrated command failures
and not scored for unseen outcomes; the coordinator could not fetch the
worker's session across the thread boundary. An independent observer run on
the first design revision with a 30-second return budget finished in 14.81 s
and reproduced the verdict. The second cohort used one fresh agent per arm,
one call each with no polling, zero user interventions and no observed
writes or network calls. All three printed the same checked-out SHA and:

- Recorded 1: exit 3, blocked, zero context notes, no revision witness.
- Recorded 2: exit 0, ready, six context notes, witness `revision-19`.
- Both: `authorizes_action: false`.

The measured inner subprocess times are not whole-agent latency, and shared
PC contention/launch order is uncontrolled. No actual token metrics were
available. No speed-up or reliability difference is shown. These are one task
per arm on a supplied fixed helper, not independent problem families. The
10-second observation only informs timeout and result retrieval design.

Reproduce the observed local operation on the relevant checked-out revision:

```sh
python -B scripts/resume_execution_probe.py build 1 2
```

**Decision:** keep the manual brief for short handoffs and use the compiled
context as a machine-checkable sidecar. A wider trial should require the
agent to discover which safe verifier applies from a bounded set without
handing over the universal helper, keep the same tool-return budget and
record real outcome plus trusted revision. Use branch-isolated write tasks
only with a separate acceptance design.

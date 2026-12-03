# CTD-DOG-005: revised status with equal information

Question: does replay change the correctness result when statuses are no
longer immutable? Compare the actual context compiler with a maintained,
normalized direct status manifest. Do not compare against an intentionally
denormalized direct manifest. This is a new synthetic model of deployment
readiness, not real approval or a performance/maintenance survey.

Three task profiles A/B/C all depend on the same readiness gate. C alone
also depends on a local approval. All start ready at knowledge cutoff 1.
Correction at 3 suspends the shared gate effective [20,30); retraction at 5
restores it. A new suspension at 7 affects [30,infinity). At 9 a C-only
correction suspends its own approval in [0,20). At 11 the shared suspension
is retracted; the C correction remains. Effective time and knowledge time
remain independent. Each arm gets the same complete updates and must keep
historical verdicts queryable. The direct author stores shared rows and one
C-only row centrally, never duplicates statuses by profile as a necessity.

## Frozen oracle

Each cell is readiness at effective 10 / 20 / 30 (R ready, B blocked).

| Recorded | A | B | C |
|---:|---|---|---|
| 1 | RRR | RRR | RRR |
| 3 | RBR | RBR | RBR |
| 5 | RRR | RRR | RRR |
| 7 | RRB | RRB | RRB |
| 9 | RRB | RRB | BRB |
| 11 | RRR | RRR | BRR |

Require 54/54 in each arm, canonical identical status bytes per query, five
blocked-history and dependency spot checks (see runner), no compiled notes
or authority in the returned status. Measure authoring update records, not
estimated labor. Count shared and local updates, excluding initial setup.
The compiler's fixture-local digests pin test inputs within the run but are
not independent operational anchors. No performance, security, release or
real deployment claims. If both pass and both encode each update once,
prefer the simple manifest for status-only and keep replay for witness
recovery/contract composition. No new runtime or external endpoint.

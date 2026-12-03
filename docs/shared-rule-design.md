# CTD-CTX-003: common rule versus common checklist (frozen design)

Use the synthetic Copper source from CTD-CTX-002, canonical SHA-256
`112621852518b26c793f05d9a4f12edf5cf9d1f6296d6e654fb9239d4e84a0ec`.
The effective date is 4. At recorded cutoff 6 the second-reader evidence is not
yet known; at cutoff 7 it is known. The original copy, digest and task notes
are available at both cutoffs. The test does not execute restores.

Each cell is the hand-specified requirement of a second reader for a task;
a required but unavailable second reader must block without note text.

| Policy snapshot | Verify | Export |
| --- | --- | --- |
| v1 (initial) | no | no |
| v2 (new shared rule) | yes | yes |
| v3 (verify gets an exception) | no | yes |
| v4 (roll back shared rule and remove obsolete exception) | no | no |

For each snapshot, run both tasks at both cutoffs: **16 decisions**, including
three expected blockers. Ready witness order: m17, [witness if required],
d17, v17, [x17 for export]. Blocker is UNKNOWN on second-reader, no witness.
A policy mismatch must stop rather than accept a ready brief. Policy revision
selection is explicit; this does not test automatic activation by date.

Compare a graph that reuses the digest dependency against a maintained direct
checklist that reuses a centrally defined common prefix and supports the same
task-specific exception without duplicated lists. Count edits to atomic policy
settings, not lines or generated contracts. Record the actual changes and
decision agreement; do not infer human-time or byte savings. Both approaches
must receive the same version and need no per-profile re-entry of a shared rule.
Do not promote a new rule engine if the simpler approach ties. No claim about
deeper graphs, multiple simultaneous exceptions or independent replication.

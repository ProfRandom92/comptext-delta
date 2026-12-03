# Continuity handoff: size versus answer coverage

Executed locally from the synthetic inventory oracle. Six pinned pairs of
knowledge cutoffs, six answer fields per pair. Repeat the same cases with 0,
32, or 512 unrelated rows to measure scope pressure, not three independent
datasets. Count canonical JSON UTF-8 bytes at the transfer boundary, excluding
transport overhead. Score exact answers; abstention is not an incorrect answer.
No model inference, token counts, elapsed-time claims or external data.

| Format | Correct / 36 | Unanswered | Median bytes at 0 / 32 / 512 extra rows |
|---|---:|---:|---:|
| Whole journal | 36 | 0 | 904.5 / 4308.5 / 56492.5 |
| Simple scoped journal | 36 | 0 | 476.5 / 476.5 / 476.5 |
| Shipped scoped handoff with origin reference | 36 | 0 | 605.5 / 605.5 / 605.5 |
| Two endpoint summaries | 24 | 12 | 390.5 / 390.5 / 390.5 |
| Continuity Diff | 30 | 6 | 660.5 / 660.5 / 660.5 |

Answers were both states/witnesses, added and removed evidence, new retractions,
ordered window IDs and the winning assertion interval. All variants had zero
incorrect answers; two summaries abstained on interval and window, the diff
on interval. The scoped recipient used a separate deterministic resolver;
the diff was scored from its actual output. The 27-cutoff regression compares
full vs projected replay results separately.

The diff does not beat the simple scoped journal on this family. Use the
scoped journal for transfer and the diff for precomputed change inspection.
The scoped handoff indicates its original snapshot digest but cannot prove
omitted rows were irrelevant without the original. Different source scopes have
different receipt heads. The safe query scope is the declared subject and
effective time, with knowledge cutoffs through the declared horizon. Do not
reuse it for other queries or transfer private data without authorization.

Reproduce: `python -B -m experiments.continuity_handoff`.

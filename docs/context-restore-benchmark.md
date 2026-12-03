# Restore checklist: transfer test CTD-CTX-002

Run from the repository root:

```sh
python -B scripts/demo_restore_context.py
```

This offline tabletop drill emits a read-only checklist or a blocker. It does
not restore files, run a model, access a backup or authorize anything. The
compiler itself is unchanged from main
`1a56c1be20d88020439cea3bd8125e72b69c6a90`. The synthetic fixtures, queries,
budgets and hand-written gold decisions were committed before the first
run in `e2fe16c145ad815dace8f0b74507a68cb16ebdc6`. This is a second domain
after the museum, authored within the project, not an external holdout.

## What was measured

Both verification and export need a copy manifest and a digest.
Revision 2 also needs a second reader's attestation. One correction is
recorded before it applies on the effective timeline, then retracted.
The new attestation is recorded later and expires at an exclusive end.
An unrelated tenant's note has a similar name. The benchmark gives all
methods the same authorized project scope and time cutoffs; the flat and
BM25 harness explicitly scope to Copper, while the supplied contracts bind
the exact Copper subject IDs. This is not a test of tenant authorization.

- **Compiler:** actual pinned CLI, independent executable reader check,
  exact ordered witness IDs and exact blocker identity/state/witness. A
  wrong source pin must emit no brief.
- **BM25:** standard lexical term-frequency/length score with fixed
  `k1=1.2`, `b=0.75`, ordinary task text, stable ID ties, and the same
  limits of five notes and 400 UTF-8 note-text bytes. Its independently
  resolved input includes current negative notes. It is a retrieval
  baseline, not a blocker oracle.
- **Flat checklist:** direct keyed selection against the same independently
  resolved event input. The maintained version receives the same mandatory
  subjects as the compiler; the stale version deliberately keeps revision
  1. Treat the latter as a maintenance-failure control, not a competitor
  with equal policy knowledge.
- **Full text:** all current winning notes in scope, no selection budget;
  no claim about how a reader would do with the full input.

## Observed results

| Scenario | Compiler | Maintained flat | Stale flat | BM25 required evidence |
| --- | --- | --- | --- | --- |
| Ordinary verification | ready | ready | ready | 1/3 |
| Ordinary export | ready | ready | ready | 1/4 |
| Correction known and effective | blocked | blocked | blocked | n/a |
| Correction known but not effective | ready | ready | ready | 1/3 |
| Retraction known | ready | ready | ready | 1/3 |
| Second reader not yet known | blocked | blocked | falsely ready | n/a |
| Second reader available | ready | ready | incomplete | 1/5 |
| Attestation expires at the boundary | blocked | blocked | falsely ready | n/a |

Compiler and maintained flat agree on all eight cases. BM25 finds 5 of
18 required witness occurrences across the five ready cases and has no
complete set; this tiny suite is not a general retrieval comparison. The
compiler's five ready notesets total **1,439 text bytes** against **3,769**
in the full in-scope text. The actual five JSON briefs use **4,040 bytes**,
including witnesses, hashes and framing. That number is not comparable to
a structured full-source payload; it is enough to rule out claiming
unqualified payload savings versus plain full text. No timing, model,
token or policy-maintenance savings were measured.

## Decision

Keep direct lookup with a maintained list as the default for fixed tasks.
For reusable policies the next decision is whether compiling several task
profiles from one versioned dependency definition reduces missed updates
against an equally maintained keyed baseline. This test passes separately
pinned contracts per task; it does not implement such a shared definition
or establish that a graph lowers maintenance cost.

# CTD-CTX-003: one shared policy, two representations

See [the frozen design](shared-rule-design.md), committed before running the
spike at `12a32990ff985154acd1aa23858bb39c33df10fc`. This trial reuses the
synthetic Copper input from CTD-CTX-002; it is not an independent dataset.

```sh
python -B scripts/demo_shared_rule.py
```

On ProfRandom, the existing Delta compiler and the independently resolved,
centrally maintained direct checklist each agreed with the 16 frozen
expected decisions, including three blocks. A wrong compiler contract pin
was rejected (product control, not a feature comparison). Both needed one
atomic setting change to introduce the shared requirement, one for the
exception, and two for rollback plus exception cleanup. These are counts
under this representation, not human time or a universal maintenance metric.
No production behavior or contracts changed.

**Decision:** do not implement a graph-policy authoring layer on this evidence.
For this kind of shared rule, the centrally maintained direct checklist does
as well. The next distinct validity question is whether individually valid
evidence can refer to different versions of the same copy. Compare a typed
shared identifier or join against a direct key equality check before adding
new compiler semantics; preserve the distinction between presence and truth.

# CTD-CTX-004: individually present evidence can disagree

Reproduce on the same synthetic source family with
`python -B scripts/demo_evidence_coherence.py`. Ten case definitions and
expected outcomes were frozen in `2b3fe6a279233f2836430c1b520bd7fc2cab474d`,
after an initial mixed-copy characterization in a separate run.

The real compiler selects the manifest and digest through its current pinned
V1 context contract over V2 temporal replay. The lab stores a synthetic typed
key in each selected note. Both comparators share strict key validation and
receive the same selected keys; data-class equality is compared to exact
`(scope, copy, revision)` equality. This is not an independent parser test.
There is no heuristic extraction from prose.

| Check | Result |
| --- | --- |
| Presence-only compiler | 10/10 ready **as specified**; 7/10 would be unsafe to interpret as coherence |
| Comparators after validation | 10/10 each: 3 coherent, 4 mismatches, 3 invalid |
| Source-pin fixed before and after the correction | `1ae0db2f5ca5f057503f642137c12d9a580cb7d27c38dfacba0c9812fe5198fb` |
| Correction | C18 mismatch at recorded 3, C17 match at recorded 5; same effective date and source pin |

The compiler does not authorize actions or promise that its opaque notes
agree; the presence results are not a core regression. Key equality also
does not authenticate writers, verify a checksum against backup bytes or
prove that correctly labeled notes are true.

**Decision:** keep exact validated composite-key equality in an explicit
consumer until a second problem domain needs the same rule. Do not introduce
a relation language or automatic selection of older evidence merely to
manufacture a match. Next: test whether a legitimate reader can use one
operator-approved schema for typed provenance and classify missing or
untrusted bindings without treating a matching label as verified provenance.

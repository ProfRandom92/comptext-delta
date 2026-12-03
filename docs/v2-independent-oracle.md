# V2 independent oracle: inventory state

An independent agent designed eight synthetic events and manually fixed 14 expected
results from the V2 rules, without reading or running the product. The frozen
fixture, including explicit control expectations, was hashed before the first
run: SHA-256 `af7d9f1748fe62ab444d99b854ee1ef29dfdf907e8d5f5754b27b42e72441aa7` (LF file bytes).
The V2 implementation was unchanged from `3a0ed8db3e84c1993c9ee7aa69e510718334f0be`.

All 14 full-result expectations matched: state, witness, surviving evidence and
ordered retractions. Three deterministic row shuffles reproduced each complete
receipt. Removing rows recorded after the query horizon preserved the result
in all 42 comparisons, not the snapshot commitment. Swapping the two
retractions' recorded order preserved target-rank order in three affected cases.

| Control (same inputs except stated rule removed) | State and witness jointly correct |
|---|---:|
| Full rules | 14/14 |
| Treat interval ends as open | 11/14 |
| Ignore retractions | 12/14 |
| Ignore both ends and retractions | 10/14 |

This is a hand-crafted conformance family, not accuracy on real inventory
data. Cases were chosen to exercise the semantics under test; the controls
are deterministic ablations, not competitive predictors. A particularly
useful case retracts an older, nonwinning assertion: state/witness stay
unchanged while live evidence and the withdrawal trail change. A score
that checks only the final state misses that distinction.

Reproduce with:
`python -B -m unittest discover -s tests -p test_v2_oracle.py -v`.
Next: an independently implemented cross-runtime v2 verifier with immutable
receipt vectors, before switching other interfaces.

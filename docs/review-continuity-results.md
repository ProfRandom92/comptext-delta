# CTD-DOG-006: Which prior review still applies?

Synthetic experiments on the Delta base 6ed980908e24764ee0fe2304e1a44b52216e5506. These probes are not release authorizations, production claims, or independently replicated measurements. The implementation and evidence rule are separate: Delta selects the active obligations; the caller checks what a prior review actually covered.

| Probe | Comparison | Result |
|---|---|---|
| 006a | Separate required obligations vs. a flattened evidence stream | Exploratory local check: 10 hand-designed cases, 95 input-order checks. An independent missing audit blocked; a flat same-rank conflict rejected both input orders. |
| 006b | Delta witness selection plus revision rule vs. direct SQLite | 15/15 each. A weaker byte-digest-only rule falsely reused a review twice when identical bytes moved to a new revision. |
| 006c | Revision + whole, whole-content, and scoped-content bindings | 0 false reuses in the 15-case main fixture; 5/4/0 unnecessary reviews. Omitting a known required routing field caused one false reuse. |
| 006d | Scoped digest vs. direct structured equality with the same compiled witnesses | 13/13 each. The direct diff also localized all five re-review causes. |

## Operator pattern

Set review scope before comparing evidence. An exact-revision review cannot silently become a content review. Request re-review when required evidence or the relevant policy changes, when scope is unknown, or when evidence was withdrawn. For sufficiently specified scoped reviews, do not invalidate purely unrelated edits. Use structured diffs to explain changes and pinned hashes to verify the evidence bytes. Matching hashes do not establish that the scope was sufficient or that a decision was authorized.

## Reproduce

From the repository root with its package importable (for example PowerShell: set the process PYTHONPATH to the current directory), run the three dependency-free probes:

    python -B scripts/demo_review_version_join.py
    python -B scripts/demo_review_scoped_content.py
    python -B scripts/demo_review_restore_diff.py

006a is a separately recorded exploratory check, not rerun by these scripts. Each saved probe validates its expected labels before emitting an aggregate. Test fixtures cover explicit policies only; there are no model calls, live reviews, cost estimates or performance claims.

Decision: keep review applicability out of the core API for now. Prefer a structural explanation locally and use digests for evidence integrity. Do not add more variants of this same fixture series without a distinct question.

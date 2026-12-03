# CTD-DOG-005: revised status with equal information

[Frozen design and oracle](multirevision-status-design.md), commit
`07a6eb67ec975d9a954c71516d7796db1fe50e77`. ProfRandom, Python 3.12.10.
Run `python -B scripts/demo_multirevision_status.py` from the repository.

| Arm | Exact verdicts | Authoring updates after initial state |
| --- | ---: | ---: |
| Normalized direct manifest | 54/54 | 5 |
| Actual Delta replay-backed compiler | 54/54 | 5 |

All 54 status envelopes were byte-identical across arms. The compiler also
matched the five specified witness/blocker spot checks and emitted no context
notes on blocked outcomes. The status projections exposed neither notes nor
action authority. One correction applied to all three profiles, another only
to C; two retractions preserved the separately queryable historical
decisions. Both implementations represent shared facts once. The direct
manifest closes two recorded intervals; replay appends two retraction events.
This comparison counts logical authoring edits and does not measure effort,
latency, storage, security or revision-management overhead.

Fixture digest:
`bd5b2e17f154689c1e36a6abb69e644a2c50577b8a75654cef9088f410cf7fe8`.
Ordered status packet array digest:
`7455410f8aaadf8ecc0f26ebdf9de524e99babdde624759ab30b3b763374702d`.
These are semantic experiment checks, not externally trusted operational anchors.

**Decision:** time-aware status alone does not justify a replay-only endpoint
here. Leave status-only plugin work unpromoted; keep the compiler for actual
dependency composition and witness recovery. Next discriminating comparison:
two independently versioned obligations that each look correct but describe
different revisions. Compare a normalized composite-key join and a replay
witness projection against the same source and gold; measure interventions
rather than inventing further status-only variants. No runtime or MCP change.

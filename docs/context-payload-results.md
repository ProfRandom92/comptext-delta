# Context payloads and alternative evidence routes

These dependency-free synthetic tests use the unchanged context compiler on
Delta main de69b4620b5b16517532db6211294c7f118b9a83. They do not execute actions,
authenticate operators, contact providers or infer model token counts.

## CTD-CTX-007: framed context rather than note bytes

The frozen restore case supplies five ready scenarios, each padded with
0, 1, 4, 16 or 64 unrelated notes in two alphabets. In all 50 grid entries,
the expected witnesses and note text were preserved. With no added notes,
the five compiler packets total 4,040 complete JSON bytes versus 8,507 for
all visible in-scope notes with equivalent envelope metadata (2,477 versus
3,901 after gzip per packet). At 64 multilingual additions the totals
were 4,040 versus 74,747 (2,471 versus 7,493 compressed).
This is a fixed synthetic grid, not 50 independent tasks.

The maintained keyed baseline was slightly bigger only when its rows used
different fields. The separate post-hoc check, included in the script,
builds the same row shape from flat selection and equal metadata:
all 50 packets are then byte-identical. The savings against full context
are real for this fixture, but do not distinguish Delta from direct keyed
selection. Do not equate transport bytes with model tokens.

## CTD-CTX-008: alternate evidence paths

In a distinct garden fixture, require a schedule and either a local sensor
or an external sample plus identity record. Evaluate time boundaries,
withdrawal, and a UTF-8 note-text budget. Existing AND compilation per
branch matched the independently resolved SQLite rows and 11 hand-written
exact decisions, for 110 checked input orders. The fixed local-only
control falsely blocked twice; requiring all fields falsely blocked five
times and returned redundant evidence once. Both controls intentionally
encode weaker policy. The equally informed SQLite baseline tied Delta;
both share the final deterministic cheapest-route selector.

Keep bounded composition outside the kernel. A next test must measure
entire serialized candidate payloads with overlapping prerequisites
under an independent policy. Do not widen the public contract from this
result alone.

## Reproduce from the root (no installs or network)

    python -E -S -B scripts/demo_context_wire_size.py
    python -E -S -B scripts/demo_alternative_evidence.py

# CTD-DOG-004: minimum status projection

[Frozen design](minimum-status-design.md) at
`1f93ff80a189a5408e4b86697c7941bb20fbf14a`, based on verified main
`d51e28faa0970fac265115e69b77ce25a09a411f`. The twelve listed cases and
expected outcomes were unchanged. The design's 7/3 wording is a counting
error: the listed rejection cases are six request and four input/pin checks.

Run `python -B scripts/demo_minimum_status.py` from the repository. This
is a local in-process comparison using the approved, independently pinned
PR #19 MCP context source and contract. No writes or transport in the demo.

| Comparator | Exact gold matches | Rejected without payload | Median cutoff-2 call |
| --- | ---: | ---: | ---: |
| Direct two-entry manifest plus digest checks | 12/12 | 10/10 | 68.6 µs |
| Current compiler plus status-only projection | 12/12 | 10/10 | 771.8 µs |

ProfRandom, Python 3.12.10, 101 successive calls per comparator after
checking its cases, no process launch, network, request decoding or MCP
latency included. The two successful responses were byte-identical across
methods (132 and 130 bytes), with no note text or evidence details. Timings
are illustrative on this input, not a systematic runtime comparison.

**Decision:** for two fixed, approved cutoffs the direct pinned manifest is
sufficient and cheaper in this measurement. Do not ship a new status tool
or expose it through a tunnel from this run. The two methods verify data
integrity against the same operator anchors, not a live Git checkout,
freshness, recipient identity, test truth, or authority. The compiler does
derive status from requirements while the manifest stores it; this trial
does not measure update maintenance. Next test an independently authored
multi-revision update contract with equal information and an equally
maintained manifest, or prefer the direct format if a partner only needs
immutable statuses. No native-memory, plugin, or endpoint changes.

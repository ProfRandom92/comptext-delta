# Strict runtime comparison · CTD-PR-002

The previous local pilot compared a **new CLI process for each cutoff** with
a single operator-bound MCP process. That comparison measured startup
amortization as well as transport; it did not prove MCP itself was faster.
This follow-up adds the strict CLI series as the one-process baseline.

Synthetic release-handoff fixture on ProfRandom, Python 3.12.10. Both source
sizes used the same six release rows plus zero or 512 unrelated rows. These
are two sizes, not two independent workload families. For each row below:
three repeats, rotating the three arm orders; elapsed wall time includes
startup and process exit. The MCP client prewrites the request frames to
stdin; no server or client registration, network, concurrency, manual timing
or API cost was measured.

| Unrelated rows | Cutoffs | Strict CLI, separate processes (ms) | Strict CLI, one series (ms) | Local MCP, one session (ms) |
|---:|---:|---:|---:|---:|
| 0 | 1 | 398.4 | 444.4 | 427.5 |
| 0 | 4 | 1587.2 | 400.1 | 524.8 |
| 0 | 12 | 4648.7 | 445.8 | 410.5 |
| 512 | 1 | 456.0 | 414.3 | 385.4 |
| 512 | 4 | 1555.6 | 409.8 | 412.7 |
| 512 | 12 | 4926.7 | 431.5 | 461.0 |

All 102 timed cutoffs matched byte for byte across all three arms and met
their hand-written golden state and witness. Four additional hosted-status
cutoffs matched across the CLI and MCP reference paths; all eight reference
path rejection checks passed. Separate CLI regression tests cover mixed
valid/invalid series, missing trusted origin, length and output limits, and
stable ordering. No hosted CI ran.

**Decision:** Choose the CLI series for a set of cutoffs known in advance.
Use MCP when a local client chooses later cutoffs interactively. On this host
they were comparable for twelve requests (0.41–0.46 s); there is no robust
speed advantage for either one-process interface. Do not equate protocol
choice with the gain over repeated process launches.

Benchmark base revision: f044bab3e26da729851ce80d7aab9c412788aa33; candidate receiver module SHA-256
(LF bytes): acaca0fa69bc13ea77a86f4328809568d6ded8428f4933672715f865f01a973f.
The reproducible script, raw samples and preregistration are retained in
the local research workspace, pilot **release-handoff-pilot-002**.

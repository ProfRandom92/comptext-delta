# Visual guide

Five offline, zero-JavaScript SVG illustrations accompany the README. They summarize
synthetic examples, not literal CLI or MCP transcripts, production telemetry,
new benchmarks or release attestations. No animation confers trust or authority.
Each SVG includes reduced-motion CSS. For a local preview, open
[preview-gallery.html](assets/preview-gallery.html) from a checkout.

| Illustration | Text equivalent | Reproduce |
| --- | --- | --- |
| [Bitemporal replay](assets/bitemporal-replay.svg) | At effective day 13, cutoffs 2, 4 and 7 resolve to PRESENT, ABSENT and PRESENT; the day-7 retraction explains the two-event window. | [Quickstart](../README.md#quickstart) |
| [Fail-closed compiler](assets/fail-closed-compiler.svg) | At day 5 the route obligation has witness lift-inspection; context is empty, with blocker metadata retained. At day 7 inspection-cleared retracts it; witnesses local-map, route-lift and opening-note are emitted. | [Compiler demo](context-compiler.md) |
| [Operator-pinned MCP](assets/operator-pinned-mcp.svg) | Operator pins origin, subject, effective date and horizon. Callers cannot override them; recorded 7 returns a verified scoped receipt, not authorization. | [Local MCP](../README.md#local-mcp-pin-once-inspect-repeatedly) |
| [Cross-runtime parity](assets/cross-runtime-parity.svg) | Python and Node verify the existing synthetic V2 fixture against the same independent receipt head. | [Replay and check](../README.md#replay-and-check-from-source) |
| [Snapshot comparison](assets/snapshot-compare.svg) | Same source pins, PRESENT endpoints, no prior-history changes, and two window events. | [Snapshot comparison](../README.md#compare-two-independently-pinned-source-snapshots) |

## Verification scope

Base revision: e5eaa35a3b81e12786197c2eacbb454efd71f515. On the base revision, local validation
reported 58 passing Python tests, 24 passing Node tests and a passing museum
handoff E2E; repository guard scanned 136 Git blobs with zero findings.
The illustrations were checked against the existing documentation, synthetic
fixtures and test-covered interfaces. XML parsing, local-reference checks and
active-script checks passed for all five adapted SVGs. A separate end-to-end
run of the visual integration script and live browser rendering could not be
completed; the figures are explanatory, not additional test evidence.

## Origin

Gemini-generated originals supplied by the owner; public documentation integration
authorized 2026-12-22. Original Drive objects remain unchanged. The following
are hashes of the original downloaded file bytes, not of the adapted files:

| Original | SHA-256 |
| --- | --- |
| bitemporal-replay.svg | f3a3b9d6b9a88990b87225ced4a42c4a3a064e83435acb3c5e0b3ce72dd9a8bc |
| cross-runtime-parity.svg | e62ca34cef0d0b93207dac56a81135a50fa801616861f0da36afc4914996bd34 |
| fail-closed-compiler.svg | dd0c8671ae3246297cce5b8f9c1514becfb8181a62f2bfbfc5dacae12e2cdfce |
| operator-pinned-mcp.svg | a7df0d7440982a9d9e530d12afad8c157d5a21cfc5bf7f127f67b95e58adc463 |
| snapshot-compare.svg | 0bf6cb35708e38d7f42a4a21bae4235ff7fdac1f3f0675f94c16e1b48391ef57 |
| preview-gallery.html | cbc2ca1629f108018011358bd410fcf2eaa6d16a7fa5e85645c96881a7bc2c40 |

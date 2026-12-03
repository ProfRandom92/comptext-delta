# Scoped V2 handoff: producer and independent recipients

Executed locally using the pre-change product revision
`a3e74cf94bc66370040cf523297c5381314e015e`. The producer emitted four real
synthetic JSON packets using the handoff CLI. Two fresh, read-only recipients
got only their assigned paths, query and, where authorized, independent origin
hash and source. No prior conversation, no user intervention, no network,
and no external action. A coordinator rerun matched all four case outcomes.

| Case | Query | Receipt outcome | Origin | Packet bytes |
|---|---|---|---|---:|
| A | Museum, effective 13, recorded 7, with source | PRESENT / standard-hours, cancel-service retracts gallery-service | Verified | 563 |
| B | Inventory, effective 10, recorded 8, with source | WITHDRAWN / hold-2, void-count retracts count-1 | Verified | 630 |
| C | Byte-identical to A, no original/independent hash supplied | Same state, witness, retraction and receipt head | Unverified | 563 |
| D | Museum, requested recorded 7, packet only through 3 | Refused before replay: requested knowledge newer than packet horizon | No receipt | 362 |

The raw Python process exits 0 for A/B/C and 2 for D. One recipient's wrapper
reported 1 for D; both observed the same failure and no receipt. The main
evidence boundary is A vs C: identical receipt head and exit 0 do not establish
origin verification. This is a fixed synthetic pilot, not a population-wide
agent score or a live transport benchmark.

## Reproduce the setup

Use the museum fixture and the inventory oracle's events as two V2 sources
(`schema: comptext.delta.events.v2`). Generate A/C at museum subject
`museum:meteorite`, effective 13 through 7; B at `stock:bin-a`, effective 10
through 8; D at museum effective 13 through 3. Use the README receiver CLI.
Supply independent full-source canonical digest only for A/B/D; use no
origin arguments for C. Known fixture origin digests:
museum `c01202d6f74c3a50771f3fec1815a39f8bf799fc40aa08ef4df14b64e89556ca`,
inventory `15f26e214d7d27b757116141029ca51da70b48124d554795fae3d6ba47625ecc`.

## Product adaptation

For consumers that require origin verification, pass `--require-origin`.
Missing origin evidence then exits 2 with no result, rather than producing a
diagnostic receipt with an unverified flag. This mode does not authorize actions
or verify the sender's identity. Default diagnostic behavior stays compatible.

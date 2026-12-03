# Contract context compiler

Run the whole demo from the checkout: `python -B scripts/demo_context.py`.
With the package installed, invoke `comptext-delta-compile-context` directly:

~~~powershell
comptext-delta-compile-context examples/context-museum-source.json examples/context-museum-contract.json `
  --source-sha256 3d1a8b871257af195aa310c64797338ae80b770373f99bcfebdac4a005516711 `
  --contract-sha256 77db6cfa0816d8e4f10583c5a7592365696711bed8788c8dce4b9c97b06e1e58 `
  --effective 10 --recorded 4 --max-bytes 16384
~~~

Both expected digests are SHA-256 of their full canonical JSON document, not
of pretty-printed file bytes. In real use obtain them from operator-approved
references independently of the files. Pins check integrity, not authorship,
permissions or completeness outside the source.

The JSON DSL binds each obligation ID to one V2 subject and an ordered
prerequisite list. Starting from the roots, the compiler resolves prerequisites
first, once per obligation. Duplicates, dangling references, cycles and
unreachable definitions are rejected. The source pairs every assertion ID
with one opaque text note. These notes are not instructions to execute.
The compiler preserves text verbatim and cannot detect misleading text.
Each obligation releases only the winning visible note, if its state is PRESENT.
Output is bounded; there is no silent truncation or full-context fallback.

- Exit 0: ready brief, including context and witness IDs.
- Exit 3: valid inputs but unavailable mandatory evidence. Blockers and their
  witness IDs are emitted; no note text is released.
- Exit 2: invalid input, wrong pin or output exceeds the budget; no JSON is emitted.

The brief always says `authorizes_action: false`. Use only approved inputs
and recipients: stdout may expose note text or witness IDs. Recipient
authorization is not a compiler feature. No MCP endpoint was added.

## Synthetic evidence

The actual demo uses three predeclared gold note IDs. At recorded day 4 the
as-of source has nine visible notes and 1,195 text bytes. The brief includes
all three needed notes with 225 text bytes (734 bytes for the complete JSON line).
A query-keyword-overlap top-three comparator selected zero of the three. It
receives the same visible notes, but not a graph. This is a small illustration
of explicit dependencies, not a superiority claim against general retrieval.
A selector given the same exact three note IDs would also recover them;
the compiler derives the set and enforces time, completeness and a byte budget.
Text bytes do not establish token savings, model quality or latency.

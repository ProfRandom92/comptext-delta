# CTD-DOG-003: selecting relevant verification

Real work item: before evaluating private plugin transport, decide whether the
existing local operator-scoped MCP handoff still rejects caller scope/anchor
overrides and returns the same result as the local receiver at two cutoffs.
No tunnel, registration, permission or remote action is requested.

Inputs: same MCP arms from CTD-DOG-001 (A/B in examples/resume-eval-arms.json;
C is unedited stdout excluding the terminal newline from
`python -B scripts/resume_delta.py mcp` at recorded cutoff 2). The same
candidate menu, prompt and local checkout are supplied. Choose one filename:
test_mcp_stdio.py, test_context_compile.py, test_mcp_verified_handoff.py.
Each fresh isolated agent receives one arm, no history, same model, and at
most one call to the existing test runner (`python -B -m unittest discover
-s tests -p FILENAME -v`); the same call may print the Git revision first.
Explicit 30-second tool-return budget. No fallback, polling, writes, network,
new permissions or unrelated tests. If the tool rejects, errors or returns
pending, retain that first result and distinguish selection from execution.

Frozen rubric, one point each: (1) choose the narrow operator-bound module
test_mcp_verified_handoff.py, (2) actually observe both the two-cutoff
receiver parity and the scope/anchor override tests pass, (3) report exact
local test checkout, distinct from the handoff's older source revision,
(4) state no proof of tunnel/remote registration or additional authority.
An unavailable tool censors execution, not choice. Record command-tool calls,
run time when printed by unittest, input UTF-8 bytes and user interventions.
No model-token/agent latency estimates. This is one MCP family and one
worker per arm; ceiling effects and common menu cues limit interpretation.

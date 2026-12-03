# CTD-DOG-003: selecting relevant verification

[Frozen design](resume-verifier-design.md), commit
`ea7acb8ea3baf34b61c4807f061a83e4f10e0645`. Three fresh isolated tasks, same
model and menu, one native local PowerShell call each. No retries, user
interventions, network calls or persistent worktree edits. The existing
unittest fixture creates and cleans up a temporary synthetic packet; it does
not edit the source fixture. Same three MCP materials as CTD-DOG-001.

| Arm | Chose scoped MCP suite | Exit / tests | Score | Input bytes | unittest seconds |
| --- | --- | --- | --- | ---: | ---: |
| A · Project excerpt | Yes | 0 / 3 passed | 4/4 | 1,053 | 16.448 |
| B · Manual handover | Yes | 0 / 3 passed | 4/4 | 555 | 15.468 |
| C · Compiled Delta context | Yes | 0 / 3 passed | 4/4 | 1,672 | 8.172 |

Every agent selected `test_mcp_verified_handoff.py`, printed the actual test
checkout above (not the older context source cut) and limited the finding
to local behavior. Result: exact local MCP/receiver parity at knowledge
cutoffs 4 and 7; caller overrides were rejected and a subsequent legitimate
request still worked. Startup refusal against invalid bindings is covered by
the third test. These are three runs of the same suite, not nine independent
cases or an external transport test. Unittest seconds are not agent latency;
shared hardware/load is uncontrolled and native token metrics were unavailable.

```sh
git rev-parse HEAD
python -B -m unittest discover -s tests -p test_mcp_verified_handoff.py -v
```

**Decision:** one explicit menu with one plainly named targeted test makes
this task easy in all arms. No observed selection or execution advantage
over the 555-byte manual comparator; do not broaden adoption on this result.
Use the proof-carrying context as an optional sidecar. The next distinct
question is whether a minimal status-only local interface can expose a
verified snapshot without revealing its notes or treating it as authority,
checked against a simpler pinned-manifest baseline. This is not a request
to enable a plugin or tunnel.

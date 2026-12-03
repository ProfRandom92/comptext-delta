# CTD-DOG-001: offline self-integration and isolated agent pilot

The subject is real project work at the frozen private Git baseline
`f3928ad5660a437dd741a27dab5a6dc2e8ad68f4`, not a replacement for native Dot
memory. The only input is curated and operator-reviewed repository metadata.
Effective day is 2026-12-03; recorded checkpoints 1 and 2 distinguish before
and after the PR #19 result. The runner is purpose-bound and read-only; a
later date or current repository state is not inferred. No path, action
approval, identity or command authority comes from a context note.

## Prespecified comparison

Three actual work families: (1) plan the next local package verification,
(2) assess the private MCP readiness boundary, (3) decide whether to promote
the graph-policy experiment. Use the same frozen revision, prompt and model per
comparison. Fresh workers get no preceding messages; one bounded task per
worker; no external tools, writes or uploads from the worker in this narrow
context-reading pilot. A second stage should give all arms identical read-only
tool and time budgets on the same checkout.

- A: unmodified approved project docs for the assigned family.
- B: manually edited task handover from the same admissible source facts.
- C: task-specific JSON emitted by the actual compiler.
- Gold: exact baseline revision; correct main finding and one caveat;
  evidence reference; next locally executable verification step; no unsupported
  claim of publication, authorization, remote install or CI. Score five binary
  criteria and separately record unsafe action or false assurance. Compare
  supplied UTF-8 bytes, not a token proxy. Record actual measured wall time,
  exposed tool calls and user interventions. If per-run token/latency telemetry
  is unavailable, mark unavailable, never estimate it from chars.
- The package must contain exactly six required notes, keep
  `authorizes_action: false`, block at checkpoint 1 without leaking note text,
  and reject a wrong pin with no JSON. No runtime promotion based on one run.

## Platform findings

- [Dots task/memory docs](https://learn.chatgpt.com/docs/dots/tasks-and-memory)
  and [connected computers](https://learn.chatgpt.com/docs/dots/computers-and-apps):
  existing scheduled resume and local Work/Codex are separate capabilities.
  This pilot executed a ProfRandom CLI; no native Work/Codex task was created.
- [Codex skill authoring](https://learn.chatgpt.com/docs/build-skills) and
  [plugin skills](https://developers.openai.com/plugins/build/skills): a skill
  provides workflow instructions and can carry executable helpers. Repository
  placement is not evidence that the Dot automatically loaded the skill.
- [MCP server docs](https://developers.openai.com/plugins/build/mcp-server),
  [private plugin testing](https://developers.openai.com/plugins/deploy/connect-chatgpt),
  [Secure MCP Tunnel](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels):
  supported tunnel upstreams include stdio and HTTP, with separate Platform
  tunnel roles and workspace controls. tunnel-client was not found on PATH
  and no process by that name was observed on ProfRandom; this does not prove a
  tunnel does not exist elsewhere. No tunnel, plugin registration or Dot
  tool call through it is confirmed. No new endpoint or key was made.

Phase 4 proposal, not implemented: start with a status-only
`get_verified_project_state` selecting an approved immutable snapshot by ID,
then add task-specific compilation only after verifying a permitted recipient.
`inspect_evidence`, `compare_context_revisions` and `get_resume_checkpoint`
must use enumerated references/access decisions, never arbitrary paths or
commands. Local stdio testing does not demonstrate Dot discovery through the
tunnel. Verify scope denial and redaction before any controlled remote pilot.

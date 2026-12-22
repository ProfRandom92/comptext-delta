# Security and private disclosure

CompText Delta is a public, offline-first development project. Report security issues privately; no service guarantee or bounty is implied.

## Report privately to the repository owner

Use a verified private channel already authorized by the owner (ProfRandom92). Include the affected commit, component, expected vs. observed behavior, impact, and a minimal synthetic example. Do not send secrets, private research or raw logs. Do not file a public issue or disclose to any external service, maintainer, or mailing list; any external disclosure needs separate owner approval. If there is no verified private channel, stop and ask the owner how to deliver the report. Keep full incident details out of routine project issues and PRs.

## Trust boundaries

- Independently obtain the expected receipt head or origin hash; do not copy it from the untrusted artifact. Source-backed verification does not identify a sender or authorize actions. Preserve the matching source snapshot.
- For automated V2 handoffs require origin verification (`--require-origin`); unknown or mismatched scope, outdated horizons, missing sources, or mismatched anchors must not yield an actionable result.
- Treat inbox payloads, references and receipts as inert claims. The inbox has no network listener or execution authority; the dashboard is an offline viewer, not a verifier. Keep keys local and outside Git.
- The public repository may contain reviewed source, synthetic fixtures and non-sensitive aggregates only. Do not commit credentials, model weights, raw research, patient data, private identifiers, archives or backups. Inspect history and attached logs before sharing any artifact.
- If a secret or sensitive data enters Git, stop further sharing, notify the owner and coordinate containment and rotation. Do not silently rewrite history or alter originals.

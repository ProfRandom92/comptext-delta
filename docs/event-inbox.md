# CompText Δ offline event inbox

This prototype does not implement a public endpoint or the OpenAI MCP Events transport. It separates the authenticated acceptance of evidence references from any decision to act. It uses Python standard-library HMAC-SHA256 over domain-separated exact bytes and SQLite. Operator registers exact-kind subscriptions, binds sender/key pairs to locally injected secrets, and checks delivery references manually. No network, URLs, credentials on disk, process execution, or polling. Database rows are append-only for the prototype (no retention, acknowledgement or delivery worker yet).

## Verify offline

From the repository root, run the full Python suite, which includes the event inbox tests.

```sh
python -B scripts/validate.py python
```

Closed envelope: publisher/key ID, configured audience, event ID, event kind, issued/expiry seconds, opaque artifact ID, SHA-256. A verified event is a claim by that publisher, not verification of the referenced artifact. Exact repeats first pass authentication and freshness checks; changed content with the same publisher/event ID is a conflict. Subscriptions are captured transactionally at acceptance; late changes do not backfill. Known types cover experiment completion, validation failure, checkpoints, Colab/CI status, runtime availability and research findings. No integration with any live producer yet.

## Public transport gate

[OpenAI MCP Events](https://developers.openai.com/plugins/build/mcp-events) is a separate adapter: advertise events, authorize list/subscribe/unsubscribe, persist tenant/principal/filter/callback/expiry, perform the signed callback challenge, sign with Standard Webhooks, retry boundedly with stable IDs. Do not expose the prototype HMAC envelope as the standard. Re-read GitHub/benchmark/checkpoint artifacts in their owning service before any decision. First test one metadata-only event against a manually verified receiver and repeat with a replay. Do not emit gateway processing events into the same subscription. No deploy unless scope, access, cost, retention, retries, rotation and egress policy are confirmed.

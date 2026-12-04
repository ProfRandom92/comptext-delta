---
name: verify-delta-receipt
description: Verify a CompText Delta receipt against an independently trusted head and, when authorized, replay the original event fixture.
---

# Verify a Delta receipt

1. Obtain the expected SHA-256 head from a separate trusted record. Never take the expected value from the receipt being checked.
2. Run `python -B -m comptext_delta verify RECEIPT --head EXPECTED` from the checkout. Add `--input FIXTURE` only if authorized to read that fixture.
3. Record the repo revision, exit status, whether the input was supplied, and the evidence reference. Do not copy private IDs or payloads into a shared task or log.
4. Distinguish integrity against the supplied head, independent source replay, and authorship. If the head is missing, report that verification is blocked; do not generate a replacement trust anchor.
5. From the repository root, run `python -B scripts/validate.py python` for the full dependency-free Python suite.

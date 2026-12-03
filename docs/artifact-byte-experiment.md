# CTD-CTX-005: matching labels do not verify file bytes

Run `python -B scripts/demo_artifact_bytes.py` from the repository root.
The nine synthetic cases were frozen at `98f2c2a81d6ae277c62c217e42c0d1c81dde3e17`
before the first comparison. The existing pinned compiler selects the
fixture digest witness; the experiment consumer then checks an operator
binding to the subject label, source and contract pins, effective day,
recorded cutoff and expected digest of the bytes. The byte reference was fixed
independently of the observed file. Files are created in a temporary directory
by the test harness; an evidence note never supplies a filesystem path.

| Case | Expected and observed |
| --- | --- |
| Correct bytes and binding | Verified |
| Same label, different same-length bytes | Byte mismatch |
| Same label, trailing newline | Byte mismatch |
| File absent | Missing file |
| Witness absent from an otherwise approved binding | Missing binding |
| Approved binding for another source | Snapshot mismatch |
| Approved binding for another recorded cutoff | Stale binding |
| Changed bytes with recomputed hash in offered binding | Binding untrusted |
| Wrong copy label with correct bytes | Label mismatch |

**Result:** 9/9 expected outcomes, one positive and eight negative. Label
equality alone incorrectly accepts seven of the eight negative examples.
This verifies exact bytes only under a trusted reference. No writer
authentication, restoration, validation of a real backup, or action
authorization. The lab bounds each file read to 1,025 bytes for a 1,024-byte
fixture ceiling. No promotion to a Core or MCP feature from this suite alone.

Next: validate the same consumer boundary against a second independent domain
or a real non-sensitive release artifact, and test that the recipient receives
only the intended status, not file paths or note contents.

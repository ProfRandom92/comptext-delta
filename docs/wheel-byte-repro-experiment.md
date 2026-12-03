# CTD-CTX-006: repeatable bytes for a real CompText Wheel

Run `python -B scripts/demo_wheel_byte_repro.py` from a local checkout
containing Git revision `82cf00109cdeec9ed09482113fc462342011c587`. This was
the tested compiler candidate, not an uploaded release. The original
historical artifact is not present in the isolated checkout. The historical
SHA-256 was already recorded in the PR #14 report. The design and expected
comparisons were frozen in `5e7418592b724ade90963773e0dbc6b31e73695e`.

ProfRandom, Python 3.12.10, setuptools 80.9.0, wheel 0.45.1. Three independent
clean local clones of the same Git commit; offline pip builds, no package
downloads or installation. Report compares raw Wheel bytes and exact
uncompressed ZIP member bytes without extracting or executing the members.

| Build | SOURCE_DATE_EPOCH | SHA-256 |
| --- | ---: | --- |
| A | 1796313600 | `3f135819a032d947e6b9276d9c4c99e4134e393ad07f6434fa98712d25c07d06` |
| B | 1796313600 | `3f135819a032d947e6b9276d9c4c99e4134e393ad07f6434fa98712d25c07d06` |
| C | 1796313660 | `9fc88f67faeaea854247ccb0aaaa480a9c46ef3296687062f15511949d8cb236` |
| Historical reference (no bytes available here) | unknown | `ed29680a8ab4736bf3c5a9a1075f7808ac8d8392d5a1bf771c7fb949c7d87fab` |

All filenames and all 17 uncompressed members matched. A and B have exact
archive equality; C differs in archive bytes and the observed ZIP timestamps
are one minute later. None equals the recorded historical digest. Thus this
is local reproducibility under fixed build settings, not recovery of the
historical archive, signature verification, cross-platform confirmation or
proof of semantic equivalence between arbitrary wheels.

**Next release rule to validate:** Record the Git commit, tool versions,
fixed epoch and resulting archive hash when a private package is prepared.
Treat a renamed or rebuilt package as independently verified only after
comparing its actual bytes to the separately supplied reference. Explicitly
label a member-only match; it is not raw package verification.

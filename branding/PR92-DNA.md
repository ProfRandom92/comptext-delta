# PR92-DNA/1.0

![ProfRandom92 developer lockup](logos/pr92-dna.svg)

Optional developer identity for owner-authorized original projects only.
The lockup adapts the existing Delta SVG symbol and palette; the complete
original artwork stays unchanged. Existing CompText and COMPY taglines
remain authoritative.

## Source signature

Unicode: PR92::∞::Δ. Portable ASCII: PR92::INFINITY::DELTA.
Use ordinary language-appropriate comments only in new owner-authored files:
Python/shell: # PR92::INFINITY::DELTA; JS/Rust/C: // PR92::INFINITY::DELTA.
HTML: an ordinary HTML comment. JSON: separate metadata, never comments.
Preserve shebangs, encoding declarations, directives, licenses and third-party
attribution. Do not blanket-edit existing source, fixtures, golden hashes,
generated files or vendor code. No runtime imports or telemetry.

## Provenance

pr92-identity.json is a claim, not proof of authorship. The manifest binds
a finite list of exact file bytes to SHA-256. An independently trusted manifest
digest is mandatory. Run from repository root:

    python -B -m branding.pr92_dna --manifest branding/pr92-manifest.json --expected TRUSTED_SHA256

Obtain the expected digest through a separate trusted channel or reviewed
pinned Git revision. A digest copied from an untrusted bundle is not trust.
This is integrity verification, not a digital signature, license grant,
whole-repository attestation or authorization. No signing keys are created.
Use a trusted stable checkout; concurrent filesystem mutation is out of scope.
Generate a manifest via branding.pr92_dna.manifest(root, names), explicitly
listing reviewed relative paths. No automatic scanning or writes.

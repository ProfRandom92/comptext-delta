# Provenance and evidence

This inception commit newly implements the behavior, with no imported historical repo code or assets. Prior audits of 189 repositories and 974 refs are prioritization only, not proof all code was examined or adopted. Original repos and backups unchanged.

- Strict contract policies: Contract Doctor research CP013 (486 accepted tests byte-identical across its two prior implementations); not a compliance claim about this new Python core.
- Point-event resolution: Episode/Worldlines CP021 (32 hand-labeled and 3,136 generated comparisons), plus independent acceptance case design for this repo.
- Selection: Interaction Lab CP022 (16 synthetic note cases); v0 isolates structured case/date selection, not semantic recall, case linkage or clinical equivalence.
- Receipt semantics: CompText Δ/Relay and local Flight Recorder as design references. New implementation does not reuse historical source.
- Historical pinned Medgemma-CompText commit eb10a28fe9c17994616281044a011a9d735f54f3: LICENSE blob 1fd7a98665e33e3ef2820cc90a882422a2a0b402 indicates CC BY 4.0 despite differing README license text. Import prohibited pending scope clarification. Comptextv7/main LICENSE blob 261eeb9e9f8b2b4b0d119366dda99c6fd7d35c64 indicates Apache-2.0; no reuse yet, pin exact sources, inspect NOTICE and file headers before any import.
- No new distribution license is granted in this private repo. Do not infer publication permission.

## Engineering dependency boundary

The package still declares no runtime dependencies. Setuptools 80.9.0 and
wheel 0.45.1 are pinned build-only tooling. Hosted workflow actions are pinned
to commit IDs from the official actions/checkout, actions/setup-python and
actions/setup-node repositories. No action implementation or historical
research code was copied; using a workflow dependency is not relicensing.
The private core and owner-supplied branding are not licensed for distribution
by this packaging change.

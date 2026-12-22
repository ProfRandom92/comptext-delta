# Provenance and evidence

This inception commit newly implements the behavior, with no imported historical repo code or assets. Prior audits of 189 repositories and 974 refs are prioritization only, not proof all code was examined or adopted. Original repos and backups unchanged.

- Strict contract policies: Contract Doctor research CP013 (486 accepted tests byte-identical across its two prior implementations); not a compliance claim about this new Python core.
- Point-event resolution: Episode/Worldlines CP021 (32 hand-labeled and 3,136 generated comparisons), plus independent acceptance case design for this repo.
- Selection: Interaction Lab CP022 (16 synthetic note cases); v0 isolates structured case/date selection, not semantic recall, case linkage or clinical equivalence.
- Receipt semantics: CompText Δ/Relay and local Flight Recorder as design references. New implementation does not reuse historical source.
- Historical pinned Medgemma-CompText commit eb10a28fe9c17994616281044a011a9d735f54f3: LICENSE blob 1fd7a98665e33e3ef2820cc90a882422a2a0b402 indicates CC BY 4.0 despite differing README license text. Import prohibited pending scope clarification. Comptextv7/main LICENSE blob 261eeb9e9f8b2b4b0d119366dda99c6fd7d35c64 indicates Apache-2.0; no reuse yet, pin exact sources, inspect NOTICE and file headers before any import.
- Public repository visibility does not grant a new distribution license. Do not infer permission to disclose private research or relicense third-party material.

## Engineering dependency boundary

The package still declares no runtime dependencies. Setuptools 80.9.0 and
wheel 0.45.1 are pinned build-only tooling. Hosted workflow actions are pinned
to commit IDs from the official actions/checkout, actions/setup-python and
actions/setup-node repositories. No action implementation or historical
research code was copied; using a workflow dependency is not relicensing.
The core and owner-supplied branding are not relicensed
by this packaging change.

## Context compiler sources

New implementation, no copied historical code. Design references:
- [Codex typed compiler](https://github.com/ProfRandom92/comptext-codex/blob/287d5bd1ef57ed27eeaf2f03c754db5e3ed2cf50/experiments/vnext/core_compiler.py#L109-L173), blob 88750bb6a47d9fb105e7f53adc16926417be7c5c, MIT at that ref: fixed fields, catalog binding, ordered IR, no implicit executor. No catalog or dispatcher reused.
- [Agents context IR](https://github.com/ProfRandom92/agents/blob/be613e31a1cdd725d91f48435875c819a3ee660f/scripts/build-context-ir.mjs). Field coverage and dependencies inform the contract; the historical caller-provided summary is not the new trust basis. License not confirmed; no code imported.
- [Verified Experience eligibility](https://github.com/ProfRandom92/comptext-lab/blob/d9decc4b063a9356af63e9b2e995aa29ac9c9f08/experiments/verified_experience/src/verified_experience/context.py). Scope and expiry as hard eligibility, not proof of optimal retrieval. License not confirmed; no code imported.
- [Historical protected spans](https://github.com/ProfRandom92/Comptext/blob/83249fed296276f9cd3fe22dcba2e7c64b317a76/hf_space/compression.py) (Apache-2.0 at that ref): fail back when protected content cannot be kept, not semantic entailment. Our fallback withholds payload; it does not transmit the original.
- Interaction Lab local 003/004 and Wave Z.1.1 CP002 did not establish pair selection as a reliable default against full context and simple selectors. No heuristic filters mandatory notes. Historical CompText Revolution level-5 shortening is not imported: token estimates are not native counts and sampled output does not preserve JSON syntax.

## Visual suite (2026-12-22)

Owner-supplied Gemini-generated illustrations dated 2026-12-21, approved by the owner for public documentation. Adapted against existing synthetic fixtures and documented test cases; no private research inputs, Drive links or new distribution license included. The original source SHA-256 values and verification scope are recorded in [the visual guide](docs/visuals.md).

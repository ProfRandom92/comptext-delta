# Developing CompText Δ

Start with [AGENTS.md](AGENTS.md), [roadmap](docs/ROADMAP.md), [changelog](CHANGELOG.md)
and [provenance](PROVENANCE.md). Stay in the existing public development repository; keep private research outside it.

## Local quick start

Reference versions: Python 3.12.10, Node 24.16.0 and Git. The installable core
supports Python 3.10+ and has no runtime dependencies. The reference build
tools are pinned in `pyproject.toml` (setuptools 80.9.0, wheel 0.45.1). On a new
machine obtain those build tools in your isolated environment via an approved
package source; no extra packages are necessary for the running core.

```sh
python -B scripts/validate.py all
python -B scripts/repo_guard.py
python -m pip wheel --no-build-isolation --no-deps --wheel-dir dist .
```

Create a fresh venv and run its Python with
`-m pip install --no-index --no-deps dist/comptext_delta-0.1.0-py3-none-any.whl`.
The installed console names include `comptext-delta`,
`comptext-delta-intervals`, `comptext-delta-mcp`, `comptext-delta-handoff`,
`comptext-delta-receive`, `comptext-delta-continuity` and `comptext-delta-compare`.

For the canonical verification, run
`python -B scripts/clean_checkout.py FULL_COMMIT_SHA`. It clones local Git
objects into a new temporary directory, verifies the clean revision, scans
tracked blobs, runs tests, builds offline, installs into a fresh venv and runs
an installed strict sender/receiver E2E outside the source checkout. It
requires the pinned build tools already available; there is no network
installation in the validation. The Wheel build fixes `SOURCE_DATE_EPOCH` to
the checked-out commit's committer timestamp, not the wall clock or the caller's
environment. The final JSON records the revision, effective epoch, build tools,
Python version, and SHA-256 of the full Wheel before the temporary files are
removed. A SHA-256 is byte evidence, not a signature, release attestation,
or authority. Matching hashes from independent offline runs demonstrate local
reproducibility for that commit and toolchain, not cross-platform guarantees.
Archive member equality alone is not full Wheel byte equality.

## CI, review and privacy

Work on a topic branch and use a focused public-safe PR. One reviewer checks the snapshot,
scope, golden outputs and secret scan. Review can be delegated independently
for a documented local check; the repo does not claim server-enforced branch
rules. Merge only the reviewed revision. For stages, run
`python -B scripts/repo_guard.py --index` before committing. The heuristic
scanner checks known formats and tracked/staged files only, not untracked
files, external stores or secret history. Do not equate zero findings with proof
of absence. No private research or backup, raw inputs, credentials or logs.

Hosted CI is manual-only on one standard runner, with no scheduled or push/PR
trigger, cache upload or artifact retention. The workflow input is an operator
attestation, not a spending control. Do not dispatch until a no-overage guard
and sufficient included allowance are verified at the account level.
[GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions)
and [budget controls](https://docs.github.com/en/billing/how-tos/set-up-budgets).
If required PR checks cannot be enforced, continue the documented review gate
rather than changing visibility or plan to bypass safeguards.

## Native task boundary

ProfRandom is the verified local Windows execution path. A separate native
Work task, a cloud thread, and a linked Codex Cloud environment are different
capabilities. See [the prepared Codex Cloud smoke handoff](docs/codex-cloud-smoke.md).
No cloud environment or run is implied by a local validation.

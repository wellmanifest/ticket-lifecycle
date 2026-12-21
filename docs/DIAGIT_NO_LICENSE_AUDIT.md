# Diagit NO_LICENSE qualification audit

- **Repository**: `wellmanifest/ticket-lifecycle`
- **Native intake**: `PLF-31346` / GitHub issue `wellmanifest/ticket-lifecycle#24`
- **Diagnostic**: `DIAGIT-META-002` (`NO_LICENSE`, severity `SEVERITY_INFO`, fingerprint `2568e5c6773b6e1a7a27fd2baf39b22edc74d48f481f1a9a42f785203ecb045f`)
- **Frozen audit base**: `be9a554b750a2fa90796b7b44363f0285bed10ee`
- **Observed HEAD in the 2026-10-21 review window**: `59b2ef08f164c14ec68ee3e95056e20c6ed916ad`
- **Scope**: read-only qualification; no license was added or modified.

## Finding verification

The Diagit finding reports: `Repository has no root license file.`

At the frozen base:

- `git rev-parse HEAD` returned `be9a554b750a2fa90796b7b44363f0285bed10ee`.
- `git ls-tree -r --name-only HEAD` contains no `LICENSE`, `LICENCE`, `COPYING` or `NOTICE` path at the root or elsewhere in the tree.
- The same tree inspection at observed HEAD `59b2ef08f164c14ec68ee3e95056e20c6ed916ad` also found no license file.
- GitHub repository metadata for `wellmanifest/ticket-lifecycle` reports `"license": null`, `"private": false`, `"visibility": "public"`.

The finding is a **confirmed true positive**: the repository has no root or in-tree license file.

## Semantic version comparison

`VERSION` is `0.2.0-dev` at both observed HEAD `59b2ef08f164c14ec68ee3e95056e20c6ed916ad` and frozen base `be9a554b750a2fa90796b7b44363f0285bed10ee`. The project version is unchanged between the review observation and the audit base; the intervening commits changed documentation and governance adoption only. No semantic version regression or license-related version drift was found.

## Dependency and git dependency review

The repository has no `package.json`, `pyproject.toml`, `go.mod`, `Cargo.toml`, `pom.xml`, dependency lockfile or `.gitmodules` at the frozen base.

One git-sourced runtime dependency is declared in CI rather than in a package manifest: `.github/workflows/new-project-governance.yml` installs the governance runtime with `git+https://github.com/wellmanifest/new-project.git@${runtime_ref}#subdirectory=packages/wellman`, where `runtime_ref` is bound to the protected `PROTECTED_RUNTIME_SHA` variable. This repository is not a PyPI distribution target and the audit criterion permits changing git dependencies only for PyPI distribution; no dependency or manifest change was made.

## Local CI and protected OneDev status

- Local verification entry points exist: `project/governance-check.sh` and `standard/conformance.py`.
- GitHub workflows exist for lifecycle conformance, governance, branch hygiene and Planfile synchronization; `.governance/required-checks.json` declares `standards / lifecycle conformance`, `governance / remote lifecycle` and `governance / enforce`.
- `.governance/local-ci-publication.json` is absent, so the default protected local OneDev route applies without a `scope.mode: "restricted"` override.
- No repository-specific `wellmanifest/ticket-lifecycle` entry was found in the local OneDev agent profile configuration inspected read-only (`config/repositories.toml`). External protected OneDev deployment state is not stored in this repository and was not modified.
- There is no license check in the local or protected CI configuration; the NO_LICENSE diagnostic is repository metadata and does not fail a build gate.

## Owner profile reconciliation

The existing owner profile is the Wellmanifest license standard in `wellmanifest/license` (`README.md` and `matrix.json`), whose owner is Tomasz Sapletta Prototypowanie.pl, NIP 5881918662, REGON 220665410.

That profile defines exactly two automatic profiles:

1. `opensource-python` (`Apache-2.0`) for public Python packages, PyPI distributions, public SDKs and public CLI tooling (decision-tree priority 2 requires `is_public and (is_python_package or pypi_published)`).
2. `proprietary-anti-mining` for web portals, SaaS, private repositories, backend services and on-premise engines (priority 3: `is_private or is_web_project or is_saas or not is_public`).

`wellmanifest/ticket-lifecycle` is public, but it is not a Python package or PyPI distribution (no Python package manifest and no packaging target), and it is not a web, SaaS, private or on-premise engine. No explicit user/ticket license selection (priority 1) is recorded in the repository or this ticket. The existing owner profile therefore does not automatically select a license for this repository, and adding a root `LICENSE` would be an unmade owner licensing decision rather than a mechanical metadata fix.

## Native ticket linkage

No existing native ticket in `project/` records a license adoption or root LICENSE change; the only license-related native ticket is this qualification ticket `ticket-022` (`PLF-31346`). No duplicate or existing license ticket was found to link. Any future license adoption requires a separate properly scoped ticket and owner decision, not this read-only audit.

## Disposition

- **Diagnostic result**: confirmed (not a false positive) — root license file is genuinely absent.
- **Disposition**: **NO_CHANGE** under existing owner profile; no `LICENSE` file was created or modified and no source, dependency or governance file was changed.
- **Rationale**: absence of a license is consistent with an unselected owner license profile for a public non-PyPI standard repository; automatic license selection requires explicit owner decision and belongs to a separate authorized workstream ticket.
- **Follow-up**: if the owner chooses to license this repository, record the explicit profile choice and perform the change through the proper `wellmanifest/license` / integration workstream ticket.

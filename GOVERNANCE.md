# Governance & Project Policies

This document describes how **Hell'sGate** (`Madboy11/Hells-Gate`) is maintained, how decisions are made, and how releases and Community Plugin Store entries are governed.

## Roles

| Role | Responsibilities |
|---|---|
| **Project Creator (`@Madboy11`)** | Final stewardship of architecture, security policy, PyPI/Release publishing, `main` branch protection, and `LICENSE`/`NOTICE` integrity. |
| **Maintainers** | Triage issues/discussions, review PRs targeting `dev`, maintain OS parity (Linux, macOS, Windows), and curate Store submissions. |
| **Plugin Authors** | Maintain third-party extensions registered in `registry/community-plugins.json`, respond to security/compatibility reports, and preserve sandbox safety. |
| **Contributors** | Anyone contributing code, tests, docs, Command Dictionary entries, bug reports, or design/accessibility improvements. |

## Decision-Making

- **Routine fixes, docs, commands & plugins:** Lazy consensus via PR targeting `dev` with green CI (Linux, macOS, Windows × Python 3.11/3.12 + Docs) and CodeRabbit review threads resolved or explained.
- **Architecture, security, HTTP/SQLite contracts & dependencies:** Require an updated entry in [`DECISIONS.md`](DECISIONS.md) (and explicit maintainer approval) before merging.
- **Zero-dependency bar:** Adding any mandatory third-party package to `pyproject.toml` `[project].dependencies` requires exceptional justification and creator sign-off.

## Branch & Release Policy

- **`dev`** receives all active development, maintenance, Dependabot updates, and plugin work via short-lived branches (`feat/*`, `fix/*`, `chore/*`, `plugin/*`).
- **`main`** is protected and updated solely via promotion PRs from `dev` after all required CI checks pass.
- Tagged releases (`vX.Y.Z`) are published to GitHub Releases and PyPI via OIDC Trusted Publishing (`.github/workflows/publish-pypi.yml`) with matching [`CHANGELOG.md`](CHANGELOG.md) notes.

## Community Plugin Store Policy

- Submitted packs must declare minimal permissions, run cleanly in `python -I` (`PYTHONNOUSERSITE=1`) with stdlib only, pass `hellsgate plugin validate --json`, and include a clear open-source license and source repository URL.
- Maintainers may suspend or remove any Store entry that introduces malicious behavior, network exfiltration, unapproved filesystem access, credential harvesting, or persistent unaddressed breakages.

## AI-Assisted Contributions

- AI-assisted PRs are welcome when a human contributor understands, edits, and verifies the diff against real tests (`pytest`, `ruff`, `node --check`).
- Disclose significant AI assistance in the PR description. Unreviewed, low-effort, or speculative PRs may be labeled `slop` and closed with guidance on how to resubmit cleanly.

## Code of Conduct & Attribution

- All participants follow [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md).
- Hell'sGate is licensed under **Apache License 2.0** ([`LICENSE`](LICENSE)). Redistributions and derivative works must keep [`NOTICE`](NOTICE) and **MadBoy11** attribution intact.

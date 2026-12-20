<!-- Keep pull requests focused on one logical change. See CONTRIBUTING.md. -->

## What Changed

Describe the change, which module or dashboard view it affects, and why it is needed.

## Area

<!-- server | cli | study | agents | keys | vaults | commands | plugins | telemetry | ui | docs | tests | ci -->

## How It Was Tested

List the checks you ran after your final edit:

- [ ] `node --check src/hellgate/static/app.js` and `node --check src/hellgate/static/gate-boot.js`
- [ ] `python3 -m compileall -q src tests`
- [ ] `uvx ruff check src tests`
- [ ] `PYTHONPATH=src pytest -v`
- [ ] Verified live dashboard UI / terminal / CLI behavior (including responsive check if UI changed)
- [ ] Updated `CHANGELOG.md` and matching `docs/README.md` pages
- [ ] Verified no API secrets, usernames, or private paths appear in commits or screenshots
- [ ] Addressed CodeRabbit review threads (`.coderabbit.yaml`) or explained any deferred suggestions

## CodeRabbit Commands

- `@coderabbitai review` — trigger a fresh review
- `@coderabbitai summary` — regenerate PR summary
- `@coderabbitai generate unit tests` — draft missing edge-case tests
- `@coderabbitai resolve` — resolve addressed review comments

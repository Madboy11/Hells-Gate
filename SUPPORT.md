# Support Policy

Thanks for using **Hell'sGate** (`hellsgate`). Here is the fastest way to get help depending on what you need:

## Where to Ask

| Need | Best Channel |
|---|---|
| Install, OS setup, hotkeys, or troubleshooting | [`docs/installation.md`](docs/installation.md) · [`docs/FAQ.md`](docs/FAQ.md) · [`docs/troubleshooting.md`](docs/troubleshooting.md) |
| Quick questions, setups, Study Pathways, or plugin help | [Discord (`discord.gg/Rteh3WXXph`)](https://discord.gg/Rteh3WXXph) or [GitHub Discussions](https://github.com/Madboy11/Hells-Gate/discussions) |
| Reproducible bugs or crashes | [Bug Report form](.github/ISSUE_TEMPLATE/bug_report.yml) (attach `hellsgate doctor --json`) |
| Feature requests & roadmap ideas | [Feature Request form](.github/ISSUE_TEMPLATE/feature_request.yml) |
| Missing Linux / macOS / Windows commands or packages | [Command Suggestion form](.github/ISSUE_TEMPLATE/command_suggestion.yml) |
| Submitting a Community Plugin Pack | [Plugin Submission form](.github/ISSUE_TEMPLATE/plugin_submission.yml) |
| Security vulnerabilities | **Private only:** [`SECURITY.md`](SECURITY.md) / GitHub Security Advisories |
| Accessibility barriers | [`ACCESSIBILITY.md`](ACCESSIBILITY.md) (open an issue with the `accessibility` label) |

## What Never to Post Publicly

- API keys, OAuth tokens, refresh files, or `~/.local/share/hellgate` / `%LOCALAPPDATA%\HellGate` credential files.
- Personal vault notes or private workspace paths. Use `hellsgate report preview` to generate a scrubbed, zero-PII diagnostic trace.

## Supported Versions & Response Expectations

- Active support targets the latest release on `main` (and PyPI `hellgate`) across **Linux**, **macOS**, and **Windows 10/11** on **Python >= 3.11**.
- Hell'sGate is maintainer-supported on a best-effort community schedule (no commercial SLA). Issues labeled `security`, `auto-crash`, or reproducible `bug` with `hellsgate doctor --json` output are triaged first.

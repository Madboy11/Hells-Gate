# Community Growth & Discord Server Guide

How contributors, plugin authors, theme creators, and learners participate in **Hell'sGate** (`Madboy11/Hells-Gate`), plus the official Discord server ([**`https://discord.gg/Rteh3WXXph`**](https://discord.gg/Rteh3WXXph)) and its reproducible Blueprint.

For the full blueprint and copy-paste templates, see [`docs/COMMUNITY.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/COMMUNITY.md).

---

## Ways to Participate & Contribute

| Track | How to Start | Where It Lives |
|---|---|---|
| **Publish a Store Plugin** | Scaffold via `hellsgate plugin init my-pack`, test with `hellsgate plugin validate . --json`, tag repo `hellgate-plugin`, PR to `registry/community-plugins.json` | [Plugin Store & Distribution](https://github.com/Madboy11/Hells-Gate/wiki/Plugin-Store-and-Distribution) |
| **Add Missing OS Commands / Packages** | Add Linux/macOS/PowerShell/CMD commands or multi-stage playbooks inside `commands_dictionary.json` / `packages_directory.json` | [`CONTRIBUTING.md`](https://github.com/Madboy11/Hells-Gate/blob/main/CONTRIBUTING.md) |
| **Share Adaptive Themes & Rice Setups** | Showcase GTK4 / Matugen / Hyprland / macOS / Windows `ui:theme` setups powered by `desktop-accent-theme` | [Community Plugins Directory](https://github.com/Madboy11/Hells-Gate/wiki/Community-Plugins-Directory) |
| **Report Bugs (0-PII) & Ideas** | Run `hellsgate report preview --kind bug` or open GitHub Issue templates | [Issues & Bug Reports](https://github.com/Madboy11/Hells-Gate/issues/new/choose) |
| **Read / Answer FAQs** | Check common install, plugin sandbox, auto-failover, and browser webapp answers | [Project FAQ](https://github.com/Madboy11/Hells-Gate/wiki/FAQ) |

---

## Recommended Discord Server Structure (5-Minute Setup)

Once you create the Discord server on your account with **Community Mode** enabled:
- **Categories:** `THRESHOLD · START HERE` (`#welcome-and-rules`, `#announcements`, `#github-feed`, `#faq-and-quickstart`), `SUPPORT · HELP DESK` (Forums `#help-install-and-os`, `#help-agents-and-quotas`, `#help-study-and-vaults`), `FOUNDRY · PLUGINS & SHOWCASE` (`#plugin-store-showcase`, `#plugin-sdk-dev`, `#setups-and-rice`, `#command-suggestions`), `STUDY LOUNGE` (`#focus-accountability`, `#study-pathways`), `CONTRIBUTORS`, and `VOICE ROOMS`.
- **Zero-Code GitHub Integration:** Add a GitHub Webhook to `#github-feed` using Discord's native `/github` suffix (`https://discord.com/api/webhooks/<id>/<token>/github`) subscribed to Releases, PRs, Issues, and Discussions.
- **Full rules text, roles palette, and checklist:** Copy directly from [`docs/COMMUNITY.md`](https://github.com/Madboy11/Hells-Gate/blob/main/docs/COMMUNITY.md).

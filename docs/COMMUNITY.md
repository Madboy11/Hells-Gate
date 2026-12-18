# Hell'sGate Community Strategy & Discord Server Blueprint

Practical recommendations to grow the **Hell'sGate** open/source-available community around **MadBoy11** (`https://github.com/Madboy11/Hells-Gate`), paired with the official Discord server ([**Join `discord.gg/Rteh3WXXph`**](https://discord.gg/Rteh3WXXph)) and its reproducible **Discord Server Blueprint**.

---

## 1. High-Leverage Suggestions for Growing the Hell'sGate Community

1. **Host Plugin & Theme Packs via `registry/community-plugins.json`:**
   - Encourage community developers to publish pure-Python, AST-clean extensions on GitHub with the topic **`hellgate-plugin`** and submit lightweight PRs to [`registry/community-plugins.json`](../registry/community-plugins.json).
   - Seed high-demand community pack ideas in GitHub Discussions or Issues (`good first issue` / `plugin-idea`): Nix/Home Manager helpers, Podman/Kubernetes pods, tmux/Zellij session managers, KDE Plasma/Catppuccin `ui:theme` adapters, and Neovim keybind dictionaries.

2. **Make Study Pathways Shareable (`#study` Syllabi Exchange):**
   - Because Hell'sGate now boots with a clean blank Study Hub and **Drop Syllabus**, users will naturally craft high-value roadmaps (GATE, Systems Programming, Kubernetes, Cloud Certifications, Compiler Design, DSA).
   - Enable **GitHub Discussions -> Categories -> `Study Pathways`** so users can share clean outline prompts/JSON exports others can paste straight into Study Hub.

3. **Pair Hyprland/Wayland Showcase Culture with Cross-Platform Utility:**
   - Users love sharing desktop aesthetics (`desktop-accent-theme` matching Matugen/GTK4 + `hyprland-wayland-pack` + `Alt+Space` webapp toggle). Creating a dedicated **Showcase** space on GitHub Discussions and Discord brings organic word-of-mouth from Linux ricing communities (`r/unixporn`, Wayland/Hyprland groups) while `website/` demos cross-OS support on macOS and Windows.

4. **Turn Everyday Missing Commands into Micro-Contributions:**
   - Mark missing OS package playbooks or Command Dictionary entries in **#commands** as **`good first issue`**. A macOS (`brew`) or Windows (`winget`/`choco`) contributor can open a 15-line JSON PR without writing complex Python backend code.

5. **Run Weekly "Zero-friction Releases & Changelog Notes":**
   - Cut clean versioned GitHub Releases (`gh release create v0.x.y dist/*.whl dist/*.tar.gz`) with screenshots of visible changes and direct 1-command install snippets so returning users upgrade in one command.

6. **Keep Support Frictionless Across Privacy Boundaries:**
   - Point crash/bug reporters first to `hellsgate doctor --json` and **Settings -> Feedback & crash log** (zero-PII scrubbing) so maintainers get reproducible OS/version diagnostics immediately instead of multi-day back-and-forth.

---

## 2. Complete Discord Server Blueprint

> **Why not auto-created from CLI?** Creating a live Discord server requires logging into your personal Discord account, passing hCaptcha/2FA verification, and generating an invite URL interactively inside Discord. Once you click **Create a Server -> Create My Own -> For a club or community** in Discord (takes ~3–5 minutes with the structure below), paste your permanent invite URL into `README.md`, `website/index.html`, `docs/wiki/_Sidebar.md`, and `.github/ISSUE_TEMPLATE/config.yml`.

### A. Server Identity & Safety Settings
- **Server Name:** `Hell'sGate`
- **Server Icon:** Upload [`src/hellgate/static/brand/icon-512.png`](../src/hellgate/static/brand/icon-512.png) (rendered at `512×512` crisp PNG).
- **Onboarding & Safety (`Server Settings -> Safety Setup`):**
  - **Verification Level:** `Medium` (verified email + registered on Discord > 5 min).
  - **Explicit Media Filter:** Scan media from all members.
  - **AutoMod Rules:** Block known phishing/invite-spam links from non-Contributors and require `@Contributor`+ role for external ZIP/executable uploads outside GitHub links.
  - **Community Mode:** Enable **Community** in Server Settings -> unlocks **Forum Channels** (critical so support questions and plugins become searchable threads instead of disappearing in scrollback) and **Rules Screening**.

### B. Recommended Category & Channel Layout

| Category | Channel Name | Type | Access / Purpose |
|---|---|---|---|
| **THRESHOLD · START HERE** | `#welcome-and-rules` | Text (Read-only) | Apache-2.0 attribution reminder, code of conduct, quick links to Website / Wiki / FAQ |
| | `#announcements` | Announcement (Read-only) | Major releases, breaking migration notices, community challenges |
| | `#github-feed` | Text (Webhook) | Automatic GitHub Releases, merged PRs, and `CI` milestones via Discord GitHub Webhook |
| | `#faq-and-quickstart` | Text (Read-only) | Pinned 1-command installers, `hellsgate doctor`, and link to [`docs/FAQ.md`](FAQ.md) |
| **SUPPORT · HELP DESK** | `#help-install-and-os` | **Forum** | Tags: `Linux`, `macOS`, `Windows`, `Webapp`, `Solved` — enforce attaching `hellsgate doctor --json` |
| | `#help-agents-and-quotas` | **Forum** | `agy`, `OpenCode`, `Claude`, `Codex`, Auto-Failover & isolated auth troubleshooting |
| | `#help-study-and-vaults` | Text | Drop-Syllabus prompts, Obsidian `.canvas` / Markdown linking, Knowledge Graph |
| **FOUNDRY · PLUGINS & SHOWCASE** | `#plugin-store-showcase` | **Forum** | Tags: `ui:theme`, `ui:widget`, `commands:contribute` — showcase validated community packs |
| | `#plugin-sdk-dev` | Text | Help with `hellgate-plugin.json`, AST checks, `python -I` debugging, Store PR reviews |
| | `#setups-and-rice` | Text | Linux Hyprland/GTK4/Matugen accent sync screenshots, macOS & Windows workstation setups |
| | `#command-suggestions` | Text | Missing Linux/macOS/Windows tools or package playbooks to add to `#commands` |
| **STUDY LOUNGE** | `#focus-accountability` | Text | Daily study goals & 50-minute focus block check-ins |
| | `#study-pathways` | Text | Shareable Drop-Syllabus prompts and exam/skill roadmaps |
| **CONTRIBUTORS** | `#contributor-dev` | Text (`@Contributor` / Public Read) | Architecture discussions (`AGENTS.md`, `DECISIONS.md`), PR reviews, cross-OS CI matrix fixes |
| **VOICE ROOMS** | `Pomodoro Silent Cowork` | Voice | Mute-on-join focus room (`50/10` blocks) |
| | `Build & SDK Jam` | Voice | Occasional live plugin hacking or maintainer Q&A |

### C. Roles & Color Hierarchy

| Role | Color Hex | Purpose |
|---|---|---|
| `MadBoy11` | `#EA622C` | Repository & project creator (Admin) |
| `Maintainer` | `#F59E0B` | Triage issues, review Store PRs, enforce `CODE_OF_CONDUCT.md` |
| `Plugin Author` | `#38BDF8` | Creators with >= 1 accepted extension in `registry/community-plugins.json` |
| `Contributor` | `#22C55E` | Anyone with a merged PR to `Madboy11/Hells-Gate` |
| `Sponsor` | `#E879F9` | Supporters from Buy Me a Coffee |
| `Early Adopter` | `#B8AEA6` | Standard verified community members |

### D. Copy-Paste `#welcome-and-rules` Post

```markdown
Welcome to the official **Hell'sGate** community — built around MadBoy11's local-first Python command center, OS-filtered Command Dictionary, Multi-Account Agent Orchestrator, Knowledge Studio, and SHA-256 Plugin Store.

**Start Here:**
• Website & Store: https://madboy11.github.io/Hells-Gate/
• Wiki & Plugin SDK: https://github.com/Madboy11/Hells-Gate/wiki
• Project FAQs: https://github.com/Madboy11/Hells-Gate/blob/main/docs/FAQ.md
• Support MadBoy11: https://buymeacoffee.com/Madboy11

**Community Rules:**
1. Be respectful and constructive (follow CODE_OF_CONDUCT.md).
2. Never share API keys, OAuth tokens, refresh files, or `~/.local/share/hellgate` secrets in screenshots or logs. Always use Hell'sGate's scrubbed `hellsgate report preview`.
3. Never distribute unverified binaries or omit required author attribution — Apache License 2.0 (`LICENSE` + `NOTICE` crediting MadBoy11) applies to all redistributions and commercial/open derivatives.
4. Search #faq-and-quickstart and Forum threads first; include `hellsgate doctor --json` when asking install questions.
5. Tag your custom plugin posts in #plugin-store-showcase with your GitHub repository URL and permission list (`commands:contribute`, `ui:widget`, `ui:theme`).
```

### E. Connect GitHub Releases & PRs Automatically (Zero Bot Code Needed)
1. In Discord, open **`#github-feed` -> Edit Channel -> Integrations -> Webhooks -> New Webhook** -> Copy Webhook URL.
2. On GitHub, open **`https://github.com/Madboy11/Hells-Gate/settings/hooks/new`**:
   - **Payload URL:** paste your Discord Webhook URL with **`/github`** appended at the end (`https://discord.com/api/webhooks/<id>/<token>/github`).
   - **Content type:** `application/json`.
   - **Events:** select **Let me select individual events** -> check **Releases**, **Pull requests**, **Issues**, and **Discussions** (skip noisy raw pushes if desired, or keep all).
   - Click **Add webhook** — GitHub events now format automatically as native embeds in `#github-feed`.

---

## 3. Official Discord Invite Link

The permanent Hell'sGate Discord invite (**[`https://discord.gg/Rteh3WXXph`](https://discord.gg/Rteh3WXXph)**) is wired into:
1. [`README.md`](../README.md) header badge, quick-link bar & bottom community strip.
2. [`website/community/index.html`](../website/community/index.html) & global website footer (`scripts/build_website.py`).
3. [`docs/wiki/_Sidebar.md`](wiki/_Sidebar.md), [`docs/wiki/Home.md`](wiki/Home.md) & [`docs/wiki/Community-and-Discord.md`](wiki/Community-and-Discord.md).
4. [`.github/ISSUE_TEMPLATE/config.yml`](../.github/ISSUE_TEMPLATE/config.yml) as an instant `Join the Hell'sGate Discord` contact link.

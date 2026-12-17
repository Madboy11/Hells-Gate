# Community Plugins Directory

Curated starter and community extensions listed cleanly inside Hell'sGate's built-in Store registry ([`registry/community-plugins.json`](https://github.com/Madboy11/Hells-Gate/blob/main/registry/community-plugins.json)). Every plugin runs strictly inside an isolated `python -I` subprocess with explicit user SHA-256 trust pinning.

---

## Featured Store Packs (Built-In + Online Catalog)

| Plugin ID | Category | Author | Permissions | What It Adds |
|---|---|---|---|---|
| `hello-hellgate-plugin` | Starter & SDK | `MadBoy11` | `commands:contribute`, `ui:widget` | Reference SDK example: health/status widget & sample workspace status command |
| `docker-ops-pack` | Containers | `Hell'sGate Community` | `commands:contribute`, `ui:widget` | Compact `docker ps`, Compose log tailing, safe buildx/exited cleanup, and Docker disk ops card |
| `git-worktree-flow` | Git & VCS | `Hell'sGate Community` | `commands:contribute`, `ui:widget` | Parallel `git worktree` creation for concurrent AI agents, `git reflog` recovery, and `gh pr checkout` workflow |
| `hyprland-wayland-pack` | Desktop & Wayland | `Hell'sGate Community` | `commands:contribute`, `ui:widget` | `hyprctl` monitor/window dump, XDG Desktop Portal restart, PipeWire/WirePlumber audio recovery, and Hyprland reload widget |

---

## Quick Install Commands

```bash
# Install any curated Store pack cleanly via CLI (or 1 click in Settings -> Plugin store)
hellgate plugin install docker-ops-pack
hellgate plugin enable docker-ops-pack

# Or install directly from a third-party developer's GitHub repository
hellgate plugin install <github-owner>/<plugin-repo>
```

Want to list your own extension here and inside the in-app **Plugin store**? Follow [Plugin Store & Distribution](https://github.com/Madboy11/Hells-Gate/wiki/Plugin-Store-and-Distribution).

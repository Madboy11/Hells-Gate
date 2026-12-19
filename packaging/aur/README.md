# Publishing Hell'sGate to PyPI (`uv` / `pipx` / `pip`) & AUR

Hell'sGate ships zero third-party runtime dependencies, so both package channels stay lightweight and easy to maintain.

---

## 1. PyPI (`uv tool install hellgate` / `pipx install hellgate` / `pip install hellgate`)

The GitHub Actions workflow [`.github/workflows/publish-pypi.yml`](../../.github/workflows/publish-pypi.yml) uses **PyPI Trusted Publishing (OIDC)** — zero API tokens or GitHub Secrets needed.

### One-Time PyPI Setup (~2 minutes)
1. Sign in / register at <https://pypi.org/manage/account/publishing/>.
2. Under **Add a new pending publisher**, fill in:
   - **PyPI Project Name:** `hellgate` *(free on PyPI; installs both `hellsgate` and `hellgate` CLI commands)*
   - **Owner:** `Madboy11`
   - **Repository name:** `Hells-Gate`
   - **Workflow name:** `publish-pypi.yml`
   - **Environment name:** `pypi`
3. In GitHub (`Madboy11/Hells-Gate` -> **Actions -> Publish to PyPI -> Run workflow**), run once to publish `0.2.0`.
   *(Every future published GitHub Release will then auto-publish to PyPI automatically!)*

---

## 2. AUR (`yay -S hellsgate-bin` / `paru -S hellsgate-bin`)

All AUR source files live under [`packaging/aur/hellsgate-bin/`](hellsgate-bin/):
- `PKGBUILD` — installs the verified GitHub Release wheel via `python-installer`, places `hellsgate.desktop` + `icon-512.png`, and copies `LICENSE`, `NOTICE`, and `TERMS.md` into `/usr/share/licenses/hellsgate-bin/`.
- `.SRCINFO` — generated via `makepkg --printsrcinfo`.
- `hellsgate.install` — prints post-install quickstart & `TERMS.md` reminder.

### First-Time Push to AUR (~3 minutes)
1. Create an account at <https://aur.archlinux.org/> and upload your SSH public key.
2. Clone the empty AUR repo:
   ```bash
   git clone ssh://aur@aur.archlinux.org/hellsgate-bin.git
   cp packaging/aur/hellsgate-bin/{PKGBUILD,.SRCINFO,hellsgate.desktop,hellsgate.install} hellsgate-bin/
   cd hellsgate-bin && git add . && git commit -m "Initial upload: hellsgate-bin 0.2.0-1" && git push
   ```
3. On each new release, bump `pkgver`, update `sha256sums` (`makepkg -g`), regenerate `.SRCINFO` (`makepkg --printsrcinfo > .SRCINFO`), and push.

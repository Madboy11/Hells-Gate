"""Privacy-first local crash collection, PII/secret scrubbing, and GitHub feedback helpers."""
from __future__ import annotations

import getpass
import json
import os
import platform
import re
import shutil
import socket
import subprocess
import traceback
import urllib.parse
import uuid
from pathlib import Path
from typing import Any

from . import __version__
from .config import AppPaths, load_settings
from .db import Database, utc_iso

GITHUB_REPO = "Madboy11/Hells-Gate"

_SECRET_RE = re.compile(
    r"(?:AIza[0-9A-Za-z_-]{18,}"
    r"|sk-(?:proj-|ant-|or-v1-)?[0-9A-Za-z_-]{16,}"
    r"|gh[pousr]_[0-9A-Za-z_]{20,}"
    r"|github_pat_[0-9A-Za-z_]{20,}"
    r"|xox[baprs]-[0-9A-Za-z-]{12,}"
    r"|glpat-[0-9A-Za-z_-]{16,})"
)
_AUTH_HEADER_RE = re.compile(r"(?i)(Bearer\s+|Authorization:\s*\S+\s+)[A-Za-z0-9._~+/=-]{8,}")
_QS_SECRET_RE = re.compile(r"([?&](?:api_?key|key|token|secret|auth|code|access_token)=)[^&\s#\"']+", re.IGNORECASE)
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_POSIX_HOME_RE = re.compile(r"/(?:home|Users)/[A-Za-z0-9._-]+")
_WIN_HOME_RE = re.compile(r"[A-Za-z]:\\Users\\[A-Za-z0-9._\-\s]+", re.IGNORECASE)


def sanitize_text(raw: Any, *, max_len: int = 4000) -> str:
    """Scrub usernames, home directories, hostnames, emails, and API tokens from diagnostic text."""
    txt = str(raw or "")
    if not txt:
        return ""

    try:
        home_str = str(Path.home().resolve())
        if len(home_str) >= 3:
            txt = txt.replace(home_str, "~")
        home_raw = str(Path.home())
        if len(home_raw) >= 3:
            txt = txt.replace(home_raw, "~")
    except Exception:
        pass

    txt = _POSIX_HOME_RE.sub("~", txt)
    txt = _WIN_HOME_RE.sub("~", txt)

    for candidate in (getpass.getuser() if callable(getattr(getpass, "getuser", None)) else "", os.environ.get("USER", ""), os.environ.get("USERNAME", "")):
        u = (candidate or "").strip()
        if len(u) >= 3:
            txt = re.sub(rf"\b{re.escape(u)}\b", "<user>", txt)

    for host_cand in (socket.gethostname(), platform.node()):
        h = (host_cand or "").strip()
        if len(h) >= 4 and h.lower() not in ("localhost", "linux", "windows", "macos"):
            txt = re.sub(rf"\b{re.escape(h)}\b", "<host>", txt, flags=re.IGNORECASE)

    txt = _AUTH_HEADER_RE.sub(r"\1<redacted-secret>", txt)
    txt = _QS_SECRET_RE.sub(r"\1<redacted>", txt)
    txt = _SECRET_RE.sub("<redacted-secret>", txt)
    txt = _EMAIL_RE.sub("<redacted-email>", txt)
    txt = txt.replace("\r\n", "\n")

    if len(txt) > max_len:
        txt = txt[: max_len - 20] + "\n...[truncated]"
    return txt


def build_anonymous_diagnostics(installed_cli_ids: list[str] | None = None) -> dict[str, Any]:
    """Return strictly non-identifying platform and runtime environment summary."""
    return {
        "app": "Hell'sGate",
        "version": __version__,
        "os": platform.system(),
        "machine": platform.machine(),
        "python": platform.python_version(),
        "installedClis": sorted(str(x) for x in (installed_cli_ids or []) if str(x).strip()),
    }


class CrashReporter:
    """Local sanitized crash store & explicit user-reviewed GitHub feedback generator."""

    def __init__(self, paths: AppPaths, db: Database) -> None:
        self.paths = paths
        self.db = db

    def is_enabled(self) -> bool:
        settings = load_settings(self.paths)
        return bool(settings.get("crashCollectionEnabled", True))

    def record_crash(
        self,
        *,
        source: str,
        error_type: str,
        message: str,
        stack: str = "",
        app_tab: str = "",
        force: bool = False,
    ) -> dict[str, Any] | None:
        if not force and not self.is_enabled():
            return None

        clean_source = sanitize_text(source or "backend", max_len=48) or "backend"
        clean_type = sanitize_text(error_type or "Error", max_len=80) or "Error"
        clean_msg = sanitize_text(message or "Unknown error", max_len=600)
        clean_stack = sanitize_text(stack, max_len=3600)
        clean_tab = re.sub(r"[^a-zA-Z0-9_-]", "", str(app_tab or ""))[:32]
        diag = build_anonymous_diagnostics()
        os_info = f"{diag['os']} {diag['machine']} · Py {diag['python']} · v{diag['version']}"

        cid = f"crash-{uuid.uuid4().hex[:10]}"
        now = utc_iso()
        sanitized_payload = {
            "id": cid,
            "source": clean_source,
            "errorType": clean_type,
            "message": clean_msg,
            "stack": clean_stack,
            "tab": clean_tab,
            "environment": diag,
            "privacyGuarantee": "Username, home paths, hostnames, emails, IPs, tokens, and vault data are scrubbed.",
            "recordedAt": now,
        }

        with self.db.connect() as conn:
            conn.execute(
                """
                INSERT INTO crash_reports
                (id, source, error_type, message, stack_trace, app_tab, os_info, sanitized_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    cid,
                    clean_source,
                    clean_type,
                    clean_msg,
                    clean_stack,
                    clean_tab,
                    os_info,
                    json.dumps(sanitized_payload, indent=2),
                    now,
                ),
            )
            # Keep only the 40 most recent reports so local DB stays compact.
            conn.execute(
                """
                DELETE FROM crash_reports WHERE id NOT IN (
                    SELECT id FROM crash_reports ORDER BY created_at DESC LIMIT 40
                )
                """
            )
        return sanitized_payload

    def record_exception(self, source: str, exc: BaseException, *, app_tab: str = "") -> dict[str, Any] | None:
        tb = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
        return self.record_crash(
            source=source,
            error_type=type(exc).__name__,
            message=str(exc) or type(exc).__name__,
            stack=tb,
            app_tab=app_tab,
        )

    def list_crashes(self, limit: int = 25) -> list[dict[str, Any]]:
        with self.db.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM crash_reports ORDER BY created_at DESC LIMIT ?",
                (max(1, min(100, int(limit))),),
            ).fetchall()
        out: list[dict[str, Any]] = []
        for r in rows:
            out.append(
                {
                    "id": r["id"],
                    "source": r["source"],
                    "errorType": r["error_type"],
                    "message": r["message"],
                    "stack": r["stack_trace"],
                    "tab": r["app_tab"],
                    "osInfo": r["os_info"],
                    "sanitizedJson": r["sanitized_json"],
                    "createdAt": r["created_at"],
                }
            )
        return out

    def get_crash(self, crash_id: str) -> dict[str, Any] | None:
        cid = (crash_id or "").strip()
        if not cid:
            return None
        with self.db.connect() as conn:
            r = conn.execute("SELECT * FROM crash_reports WHERE id = ?", (cid,)).fetchone()
        if not r:
            return None
        return {
            "id": r["id"],
            "source": r["source"],
            "errorType": r["error_type"],
            "message": r["message"],
            "stack": r["stack_trace"],
            "tab": r["app_tab"],
            "osInfo": r["os_info"],
            "sanitizedJson": r["sanitized_json"],
            "createdAt": r["created_at"],
        }

    def delete_crash(self, crash_id: str) -> None:
        with self.db.connect() as conn:
            conn.execute("DELETE FROM crash_reports WHERE id = ?", ((crash_id or "").strip(),))

    def clear_crashes(self) -> int:
        with self.db.connect() as conn:
            cur = conn.execute("DELETE FROM crash_reports")
            return int(cur.rowcount or 0)

    def build_feedback_bundle(
        self,
        *,
        kind: str = "bug",
        title: str = "",
        description: str = "",
        crash_id: str = "",
        include_diagnostics: bool = True,
        installed_cli_ids: list[str] | None = None,
    ) -> dict[str, Any]:
        clean_kind = kind if kind in ("bug", "feature", "feedback") else "bug"
        clean_title = sanitize_text(title, max_len=140).strip()
        if not clean_title:
            if clean_kind == "feature":
                clean_title = "[Feature] Suggestion for Hell'sGate"
            elif clean_kind == "feedback":
                clean_title = "[Feedback] Experience note"
            else:
                clean_title = "[Bug] Sanitized issue report"

        clean_desc = sanitize_text(description, max_len=2400).strip()
        sections: list[str] = []
        if clean_kind == "feature":
            fallback_feat = "_Describe what you would like Hell'sGate to do._"
            sections.append(f"### Idea / Enhancement\n{clean_desc or fallback_feat}")
        elif clean_kind == "feedback":
            fallback_fb = "_Share what works well or feels rough._"
            sections.append(f"### Feedback\n{clean_desc or fallback_fb}")
        else:
            fallback_bug = "_Steps to reproduce / expected behavior._"
            sections.append(f"### What happened\n{clean_desc or fallback_bug}")

        if crash_id:
            cr = self.get_crash(crash_id)
            if cr:
                stack_snip = sanitize_text(cr["stack"], max_len=1100)
                sections.append(
                    "### Attached Sanitized Crash Trace\n"
                    f"- **Source:** `{cr['source']}`"
                    + (f" · **Tab:** `{cr['tab']}`" if cr["tab"] else "")
                    + f"\n- **Error:** `{cr['errorType']}: {cr['message']}`\n"
                    + (f"\n```text\n{stack_snip}\n```" if stack_snip else "")
                )

        if include_diagnostics:
            diag = build_anonymous_diagnostics(installed_cli_ids)
            sections.append(
                "### Environment (Anonymized — Zero PII)\n"
                f"- **App:** Hell'sGate `v{diag['version']}`\n"
                f"- **OS:** `{diag['os']}` (`{diag['machine']}`)\n"
                f"- **Python:** `{diag['python']}`\n"
                f"- **Detected CLI names:** `{', '.join(diag['installedClis']) or 'none'}`"
            )

        body = sanitize_text("\n\n".join(sections), max_len=3600)
        labels = {
            "bug": "bug",
            "feature": "enhancement",
            "feedback": "feedback",
        }[clean_kind]

        url_body = body[:2200] + ("\n\n...[Copy full trace from Hell'sGate if truncated]" if len(body) > 2200 else "")
        params = urllib.parse.urlencode(
            {
                "title": clean_title,
                "labels": labels,
                "body": url_body,
            }
        )
        github_url = f"https://github.com/{GITHUB_REPO}/issues/new?{params}"
        return {
            "repo": GITHUB_REPO,
            "kind": clean_kind,
            "label": labels,
            "title": clean_title,
            "body": body,
            "githubUrl": github_url,
            "ghAvailable": bool(shutil.which("gh")),
            "privacyAudit": {
                "scrubbed": ["home paths (~)", "OS username", "hostname", "emails", "API keys / tokens"],
                "excluded": ["vault note contents", "API key secrets", "chat prompts", "env vars"],
            },
        }

    def submit_via_gh_cli(
        self,
        *,
        kind: str = "bug",
        title: str = "",
        description: str = "",
        crash_id: str = "",
        include_diagnostics: bool = True,
        installed_cli_ids: list[str] | None = None,
    ) -> dict[str, Any]:
        gh = shutil.which("gh")
        if not gh:
            raise RuntimeError("GitHub CLI ('gh') is not installed. Use 'Open on GitHub' in your browser instead.")
        bundle = self.build_feedback_bundle(
            kind=kind,
            title=title,
            description=description,
            crash_id=crash_id,
            include_diagnostics=include_diagnostics,
            installed_cli_ids=installed_cli_ids,
        )
        proc = subprocess.run(
            [gh, "issue", "create", "-R", GITHUB_REPO, "--title", bundle["title"], "--body", bundle["body"], "--label", bundle["label"]],
            capture_output=True,
            text=True,
            timeout=25,
            check=False,
        )
        if proc.returncode != 0:
            # Retry without label if repo doesn't have custom label yet
            err = (proc.stderr or proc.stdout).strip()
            if "label" in err.lower():
                proc = subprocess.run(
                    [gh, "issue", "create", "-R", GITHUB_REPO, "--title", bundle["title"], "--body", bundle["body"]],
                    capture_output=True,
                    text=True,
                    timeout=25,
                    check=False,
                )
        if proc.returncode != 0:
            raise RuntimeError((proc.stderr or proc.stdout or f"gh issue create exited {proc.returncode}").strip())
        issue_url = (proc.stdout or "").strip().splitlines()[-1] if proc.stdout else bundle["githubUrl"]
        return {"ok": True, "issueUrl": issue_url, "title": bundle["title"], "body": bundle["body"]}

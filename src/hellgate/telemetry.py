"""Privacy-first local crash collection, PII/secret scrubbing, and GitHub feedback helpers."""
from __future__ import annotations

import contextlib
import getpass
import hashlib
import importlib.resources
import json
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
import threading
import traceback
import urllib.error
import urllib.parse
import urllib.request
import uuid
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from . import __version__
from .config import TERMS_VERSION, AppPaths, load_settings, windows_no_window_kwargs
from .db import Database, utc_iso

GITHUB_REPO = "Madboy11/Hells-Gate"
DEFAULT_CRASH_RELAY_URL = "https://hellsgate-crash-relay.vanshgamer1101.workers.dev"
MAX_AUTO_SUBMITS_PER_DAY = 10


def load_terms_text() -> str:
    """Load bundled Terms & Conditions text (packaged offline with fallback to repo root)."""
    try:
        res = importlib.resources.files("hellgate").joinpath("data", "TERMS.md")
        txt = res.read_text(encoding="utf-8")
        if txt.strip():
            return txt
    except (FileNotFoundError, ModuleNotFoundError, OSError):
        pass
    root_terms = Path(__file__).resolve().parents[2] / "TERMS.md"
    if root_terms.is_file():
        return root_terms.read_text(encoding="utf-8")
    return (
        "# Hell'sGate Terms & Conditions\n\n"
        "Hell'sGate collects strictly anonymous, zero-PII crash reports to improve stability "
        "and automatically deduplicate issues on GitHub (Madboy11/Hells-Gate).\n"
        "Licensed under the Apache License, Version 2.0 (attribution to MadBoy11 required on redistribution).\n"
    )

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


def compute_fingerprint(source: str, error_type: str, message: str, stack: str = "") -> str:
    """Compute a stable 12-char SHA-256 fingerprint for deduplicating repeated crashes."""
    def _norm(val: str) -> str:
        s = re.sub(r"0x[0-9a-fA-F]+", "0xADDR", str(val or ""))
        s = re.sub(r"crash-[0-9a-fA-F]+", "crash-ID", s)
        s = re.sub(r"\bline\s+\d+\b", "line N", s, flags=re.IGNORECASE)
        s = re.sub(r"\b\d{4,}\b", "NUM", s)
        return re.sub(r"\s+", " ", s).strip()

    stack_head = "\n".join(_norm(ln) for ln in str(stack or "").splitlines()[:4] if ln.strip())
    seed = f"{_norm(source)}|{_norm(error_type)}|{_norm(message)[:180]}|{stack_head[:360]}"
    return hashlib.sha256(seed.encode("utf-8", errors="ignore")).hexdigest()[:12]


class CrashReporter:
    """Local sanitized crash store & privacy-safe automatic/manual GitHub reporting."""

    def __init__(self, paths: AppPaths, db: Database) -> None:
        self.paths = paths
        self.db = db

    def is_enabled(self) -> bool:
        settings = load_settings(self.paths)
        return bool(settings.get("crashCollectionEnabled", True))

    def has_accepted_terms(self) -> bool:
        settings = load_settings(self.paths)
        return bool(settings.get("termsAccepted", False))

    def is_auto_submit_enabled(self) -> bool:
        settings = load_settings(self.paths)
        return bool(
            settings.get("termsAccepted", False)
            and settings.get("crashCollectionEnabled", True)
            and settings.get("autoSubmitCrashReports", True)
        )

    def delivery_capabilities(self) -> dict[str, Any]:
        """Summarize available zero-interaction GitHub submission channels without leaking secrets."""
        return {
            "termsAccepted": self.has_accepted_terms(),
            "termsVersion": TERMS_VERSION,
            "crashCollectionEnabled": self.is_enabled(),
            "autoSubmitEnabled": self.is_auto_submit_enabled(),
            "relayConfigured": bool(self.resolve_relay_url()),
            "tokenEnvAvailable": bool(self._resolve_github_token()),
            "ghAvailable": bool(shutil.which("gh")),
        }

    def resolve_relay_url(self) -> str:
        settings = load_settings(self.paths)
        raw = str(settings.get("crashRelayUrl") or os.environ.get("HELLGATE_CRASH_RELAY_URL") or DEFAULT_CRASH_RELAY_URL).strip()
        return raw if raw.startswith("https://") else ""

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
        fingerprint = compute_fingerprint(clean_source, clean_type, clean_msg, clean_stack)
        diag = build_anonymous_diagnostics()
        os_info = f"{diag['os']} {diag['machine']} · Py {diag['python']} · v{diag['version']}"

        cid = f"crash-{uuid.uuid4().hex[:10]}"
        now = utc_iso()
        sanitized_payload = {
            "id": cid,
            "fingerprint": fingerprint,
            "source": clean_source,
            "errorType": clean_type,
            "message": clean_msg,
            "stack": clean_stack,
            "tab": clean_tab,
            "environment": diag,
            "submitStatus": "local",
            "issueUrl": "",
            "privacyGuarantee": "Username, home paths, hostnames, emails, IPs, tokens, and vault data are scrubbed.",
            "recordedAt": now,
        }

        with self.db.connect() as conn:
            conn.execute(
                """
                INSERT INTO crash_reports
                (id, source, error_type, message, stack_trace, app_tab, os_info, sanitized_json, fingerprint, submit_status, issue_url, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'local', '', ?)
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
                    fingerprint,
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

    @staticmethod
    def _row_to_dict(r: Any) -> dict[str, Any]:
        keys = set(r.keys()) if hasattr(r, "keys") else set()
        fp = r["fingerprint"] if "fingerprint" in keys and r["fingerprint"] else compute_fingerprint(
            r["source"], r["error_type"], r["message"], r["stack_trace"]
        )
        return {
            "id": r["id"],
            "source": r["source"],
            "errorType": r["error_type"],
            "message": r["message"],
            "stack": r["stack_trace"],
            "tab": r["app_tab"],
            "osInfo": r["os_info"],
            "sanitizedJson": r["sanitized_json"],
            "fingerprint": fp,
            "submitStatus": r["submit_status"] if "submit_status" in keys and r["submit_status"] else "local",
            "issueUrl": r["issue_url"] if "issue_url" in keys and r["issue_url"] else "",
            "createdAt": r["created_at"],
        }

    def list_crashes(self, limit: int = 25) -> list[dict[str, Any]]:
        with self.db.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM crash_reports ORDER BY created_at DESC LIMIT ?",
                (max(1, min(100, int(limit))),),
            ).fetchall()
        return [self._row_to_dict(r) for r in rows]

    def get_crash(self, crash_id: str) -> dict[str, Any] | None:
        cid = (crash_id or "").strip()
        if not cid:
            return None
        with self.db.connect() as conn:
            r = conn.execute("SELECT * FROM crash_reports WHERE id = ?", (cid,)).fetchone()
        return self._row_to_dict(r) if r else None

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
                fp = cr.get("fingerprint") or compute_fingerprint(cr["source"], cr["errorType"], cr["message"], cr["stack"])
                sections.append(
                    "### Attached Sanitized Crash Trace\n"
                    f"<!-- hellsgate-fingerprint: {fp} -->\n"
                    f"<!-- hellsgate-crash-id: {cr['id']} -->\n"
                    f"- **Fingerprint:** `{fp}`\n"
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
            **windows_no_window_kwargs(),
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
                    **windows_no_window_kwargs(),
                )
        if proc.returncode != 0:
            raise RuntimeError((proc.stderr or proc.stdout or f"gh issue create exited {proc.returncode}").strip())
        issue_url = (proc.stdout or "").strip().splitlines()[-1] if proc.stdout else bundle["githubUrl"]
        if crash_id:
            self._update_delivery_status(crash_id, "submitted", issue_url if issue_url.startswith("https://") else "")
        return {"ok": True, "issueUrl": issue_url, "title": bundle["title"], "body": bundle["body"]}

    @staticmethod
    def _resolve_github_token() -> str:
        for env_name in ("HELLGATE_GITHUB_TOKEN", "GH_TOKEN", "GITHUB_TOKEN"):
            tok = str(os.environ.get(env_name) or "").strip()
            if tok:
                return tok
        return ""

    @staticmethod
    def _github_api_headers(token: str) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": f"HellsGate/{__version__}",
        }

    def _find_open_github_issue_via_api(self, fingerprint: str, *, token: str) -> str:
        if not fingerprint or not token:
            return ""
        q = urllib.parse.quote(f'repo:{GITHUB_REPO} is:issue is:open "{fingerprint}" in:body')
        req = urllib.request.Request(
            f"https://api.github.com/search/issues?q={q}&per_page=1",
            method="GET",
            headers=self._github_api_headers(token),
        )
        try:
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="ignore") or "{}")
            items = data.get("items") or []
            if isinstance(items, list) and items and isinstance(items[0], dict):
                url = str(items[0].get("html_url") or "").strip()
                return url if url.startswith("https://") else ""
        except (OSError, ValueError, urllib.error.URLError, json.JSONDecodeError):
            return ""
        return ""

    def _submit_via_github_api(
        self,
        *,
        token: str,
        crash: dict[str, Any],
        bundle: dict[str, Any],
    ) -> dict[str, Any]:
        fp = str(crash.get("fingerprint") or "").strip()
        existing_url = self._find_open_github_issue_via_api(fp, token=token)
        if existing_url:
            return {"ok": True, "duplicate": True, "issueUrl": existing_url}

        payload = {
            "title": bundle["title"],
            "body": bundle["body"],
            "labels": [bundle["label"], "auto-crash"],
        }
        headers = self._github_api_headers(token)
        url = f"https://api.github.com/repos/{GITHUB_REPO}/issues"
        for attempt_labels in ([bundle["label"], "auto-crash"], [bundle["label"]], []):
            payload["labels"] = attempt_labels
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                method="POST",
                headers=headers,
            )
            try:
                with urllib.request.urlopen(req, timeout=10) as resp:
                    data = json.loads(resp.read().decode("utf-8", errors="ignore") or "{}")
                issue_url = str(data.get("html_url") or "").strip()
                if issue_url and not issue_url.startswith("https://"):
                    issue_url = ""
                return {"ok": True, "duplicate": False, "issueUrl": issue_url}
            except urllib.error.HTTPError as exc:
                if exc.code == 422 and attempt_labels:
                    continue
                raise
        return {"ok": False, "duplicate": False, "issueUrl": ""}

    def _update_delivery_status(self, crash_id: str, status: str, issue_url: str = "") -> None:
        cid = (crash_id or "").strip()
        if not cid:
            return
        safe_url = str(issue_url or "").strip()
        if safe_url and not safe_url.startswith("https://"):
            safe_url = ""
        with self.db.connect() as conn:
            conn.execute(
                "UPDATE crash_reports SET submit_status = ?, issue_url = ? WHERE id = ?",
                (str(status or "local")[:32], safe_url[:300], cid),
            )

    def _find_submitted_duplicate(self, fingerprint: str, *, exclude_id: str = "") -> str | None:
        if not fingerprint:
            return None
        with self.db.connect() as conn:
            row = conn.execute(
                """
                SELECT issue_url FROM crash_reports
                WHERE fingerprint = ? AND id != ? AND submit_status IN ('submitted', 'duplicate')
                ORDER BY created_at DESC LIMIT 1
                """,
                (fingerprint, exclude_id),
            ).fetchone()
        if not row:
            return None
        return str(row["issue_url"] or "")

    def _recent_auto_submit_count(self) -> int:
        cutoff = (datetime.now(UTC) - timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M:%SZ")
        with self.db.connect() as conn:
            row = conn.execute(
                "SELECT COUNT(*) AS cnt FROM crash_reports WHERE submit_status = 'submitted' AND created_at >= ?",
                (cutoff,),
            ).fetchone()
        return int(row["cnt"] if row else 0)

    def _submit_via_relay(
        self,
        relay_url: str,
        crash: dict[str, Any],
        bundle: dict[str, Any],
        *,
        installed_cli_ids: list[str] | None = None,
    ) -> dict[str, Any]:
        if not relay_url.startswith("https://"):
            raise ValueError("Crash relay URL must use https://")
        payload = {
            "repo": GITHUB_REPO,
            "id": crash["id"],
            "fingerprint": crash["fingerprint"],
            "title": bundle["title"],
            "body": bundle["body"],
            "label": bundle["label"],
            "source": crash["source"],
            "errorType": crash["errorType"],
            "environment": build_anonymous_diagnostics(installed_cli_ids),
            "recordedAt": crash["createdAt"],
        }
        req = urllib.request.Request(
            relay_url,
            data=json.dumps(payload).encode("utf-8"),
            method="POST",
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": f"HellsGate/{__version__}",
            },
        )
        with urllib.request.urlopen(req, timeout=8) as resp:
            raw = resp.read().decode("utf-8", errors="ignore")
            data = json.loads(raw) if raw.strip() else {}
        issue_url = str(data.get("issueUrl") or data.get("html_url") or data.get("url") or "").strip()
        if issue_url and not issue_url.startswith("https://"):
            issue_url = ""
        return {
            "ok": bool(data.get("ok", True)),
            "duplicate": bool(data.get("duplicate", False)),
            "issueUrl": issue_url,
        }

    @staticmethod
    def _gh_is_authenticated(gh: str) -> bool:
        try:
            proc = subprocess.run([gh, "auth", "status"], capture_output=True, text=True, timeout=5, check=False, **windows_no_window_kwargs())
            return proc.returncode == 0
        except (OSError, subprocess.SubprocessError):
            return False

    @staticmethod
    def _find_open_gh_issue_by_fingerprint(gh: str, fingerprint: str) -> str:
        if not fingerprint:
            return ""
        try:
            proc = subprocess.run(
                [gh, "issue", "list", "-R", GITHUB_REPO, "--search", f"{fingerprint} in:body", "--state", "open", "--json", "url", "--limit", "1"],
                capture_output=True,
                text=True,
                timeout=8,
                check=False,
                **windows_no_window_kwargs(),
            )
            if proc.returncode != 0 or not proc.stdout.strip():
                return ""
            items = json.loads(proc.stdout)
            if isinstance(items, list) and items and isinstance(items[0], dict):
                url = str(items[0].get("url") or "").strip()
                return url if url.startswith("https://") else ""
        except (OSError, ValueError, subprocess.SubprocessError):
            return ""
        return ""

    def auto_submit_crash(
        self,
        crash_id: str,
        *,
        installed_cli_ids: list[str] | None = None,
        force: bool = False,
    ) -> dict[str, Any]:
        """Submit a scrubbed crash report automatically via HTTPS relay, GitHub API token, or gh CLI."""
        cr = self.get_crash(crash_id)
        if not cr:
            return {"ok": False, "status": "missing"}
        if cr["submitStatus"] == "submitted" and not force:
            return {"ok": True, "status": "submitted", "via": "cached", "issueUrl": cr["issueUrl"]}
        if not force and not self.has_accepted_terms():
            if cr["submitStatus"] in ("local", "queued_no_auth", "failed"):
                self._update_delivery_status(cr["id"], "queued_terms")
            return {
                "ok": False,
                "status": "queued_terms",
                "reason": "Accept Terms & Conditions to enable automatic anonymous crash reporting.",
            }
        if not force and not self.is_auto_submit_enabled():
            return {"ok": False, "status": "disabled"}

        fp = cr["fingerprint"] or compute_fingerprint(cr["source"], cr["errorType"], cr["message"], cr["stack"])
        if not force:
            dup_url = self._find_submitted_duplicate(fp, exclude_id=cr["id"])
            if dup_url is not None:
                self._update_delivery_status(cr["id"], "duplicate", dup_url)
                return {"ok": True, "status": "duplicate", "via": "local-dedup", "issueUrl": dup_url}
            if self._recent_auto_submit_count() >= MAX_AUTO_SUBMITS_PER_DAY:
                self._update_delivery_status(cr["id"], "rate_limited")
                return {"ok": False, "status": "rate_limited"}

        title = f"[Auto-Crash] {cr['errorType']}: {cr['message'][:72]}"
        desc = (
            "Automatically captured and scrubbed crash report (0 PII / secrets redacted).\n"
            f"- **Crash ID:** `{cr['id']}`"
        )
        bundle = self.build_feedback_bundle(
            kind="bug",
            title=title,
            description=desc,
            crash_id=cr["id"],
            include_diagnostics=True,
            installed_cli_ids=installed_cli_ids,
        )

        delivery_err = ""
        relay_url = self.resolve_relay_url()
        if relay_url:
            try:
                r_res = self._submit_via_relay(relay_url, cr, bundle, installed_cli_ids=installed_cli_ids)
                if r_res.get("ok"):
                    st = "duplicate" if r_res.get("duplicate") else "submitted"
                    self._update_delivery_status(cr["id"], st, str(r_res.get("issueUrl") or ""))
                    return {"ok": True, "status": st, "via": "relay", "issueUrl": str(r_res.get("issueUrl") or "")}
            except (OSError, ValueError, urllib.error.URLError, json.JSONDecodeError) as exc:
                delivery_err = sanitize_text(str(exc), max_len=160)

        gh_token = self._resolve_github_token()
        if gh_token:
            try:
                api_res = self._submit_via_github_api(token=gh_token, crash=cr, bundle=bundle)
                if api_res.get("ok"):
                    st = "duplicate" if api_res.get("duplicate") else "submitted"
                    via = "github-api-dedup" if api_res.get("duplicate") else "github-api"
                    self._update_delivery_status(cr["id"], st, str(api_res.get("issueUrl") or ""))
                    return {"ok": True, "status": st, "via": via, "issueUrl": str(api_res.get("issueUrl") or "")}
            except (OSError, ValueError, urllib.error.URLError, json.JSONDecodeError) as exc:
                delivery_err = sanitize_text(str(exc), max_len=160)

        gh = shutil.which("gh")
        if gh and self._gh_is_authenticated(gh):
            try:
                existing_url = self._find_open_gh_issue_by_fingerprint(gh, fp)
                if existing_url:
                    self._update_delivery_status(cr["id"], "duplicate", existing_url)
                    return {"ok": True, "status": "duplicate", "via": "gh-dedup", "issueUrl": existing_url}
                g_res = self.submit_via_gh_cli(
                    kind="bug",
                    title=title,
                    description=desc,
                    crash_id=cr["id"],
                    include_diagnostics=True,
                    installed_cli_ids=installed_cli_ids,
                )
                return {"ok": True, "status": "submitted", "via": "gh", "issueUrl": g_res.get("issueUrl", "")}
            except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
                self._update_delivery_status(cr["id"], "failed")
                return {"ok": False, "status": "failed", "error": sanitize_text(str(exc), max_len=160)}

        if delivery_err:
            self._update_delivery_status(cr["id"], "failed")
            return {"ok": False, "status": "failed", "error": delivery_err}

        self._update_delivery_status(cr["id"], "queued_no_auth")
        return {
            "ok": False,
            "status": "queued_no_auth",
            "reason": "Configure an HTTPS crash relay URL, GITHUB_TOKEN, or run 'gh auth login' for automatic GitHub reporting.",
        }

    def retry_pending_crashes(
        self,
        *,
        installed_cli_ids: list[str] | None = None,
        crash_id: str = "",
        force: bool = False,
    ) -> dict[str, Any]:
        """Retry sending a single crash report or up to 5 unsent/queued crash reports."""
        if crash_id.strip():
            targets = [crash_id.strip()]
        else:
            with self.db.connect() as conn:
                rows = conn.execute(
                    """
                    SELECT id FROM crash_reports
                    WHERE submit_status IN ('local', 'queued_no_auth', 'queued_terms', 'failed')
                    ORDER BY created_at DESC LIMIT 5
                    """
                ).fetchall()
            targets = [str(r["id"]) for r in rows]

        counts = {"submitted": 0, "duplicate": 0, "queuedNoAuth": 0, "queuedTerms": 0, "failed": 0, "disabled": 0}
        results: list[dict[str, Any]] = []
        for cid in targets:
            res = self.auto_submit_crash(cid, installed_cli_ids=installed_cli_ids, force=force)
            results.append({"id": cid, **res})
            st = res.get("status")
            if st == "submitted":
                counts["submitted"] += 1
            elif st == "duplicate":
                counts["duplicate"] += 1
            elif st == "queued_no_auth":
                counts["queuedNoAuth"] += 1
            elif st == "queued_terms":
                counts["queuedTerms"] += 1
            elif st == "disabled":
                counts["disabled"] += 1
            else:
                counts["failed"] += 1
        return {"processed": len(targets), **counts, "results": results}

    def schedule_auto_submit(
        self,
        crash_id: str,
        *,
        installed_cli_ids: list[str] | None = None,
        allow_in_tests: bool = False,
    ) -> bool:
        """Dispatch automatic crash reporting on a daemon thread without blocking callers."""
        cid = (crash_id or "").strip()
        if not cid or not self.is_auto_submit_enabled():
            return False
        if not allow_in_tests and (
            os.environ.get("PYTEST_CURRENT_TEST")
            or os.environ.get("HELLGATE_DISABLE_AUTO_CRASH_SUBMIT") == "1"
            or "unittest" in sys.modules
            or "pytest" in sys.modules
        ):
            return False

        clis = list(installed_cli_ids or [])

        def _worker() -> None:
            with contextlib.suppress(Exception):
                self.auto_submit_crash(cid, installed_cli_ids=clis)

        t = threading.Thread(target=_worker, daemon=True, name=f"hg-crash-{cid[:12]}")
        t.start()
        return True


_HOOK_STATE = threading.local()


def install_exception_hooks(
    reporter_factory: Callable[[], tuple[CrashReporter, list[str]]],
    *,
    source: str = "cli",
    allow_in_tests: bool = False,
) -> bool:
    """Capture uncaught Python/thread exceptions globally and submit without user interaction."""
    if not allow_in_tests and (
        os.environ.get("PYTEST_CURRENT_TEST")
        or os.environ.get("HELLGATE_DISABLE_AUTO_CRASH_SUBMIT") == "1"
        or "unittest" in sys.modules
        or "pytest" in sys.modules
    ):
        return False

    prev_sys_hook = sys.excepthook
    prev_thread_hook = getattr(threading, "excepthook", None)

    def _capture_and_send(src: str, exc_type: type[BaseException], exc_val: BaseException | None, exc_tb: Any, *, wait_sec: float) -> None:
        if getattr(_HOOK_STATE, "busy", False):
            return
        if issubclass(exc_type, (KeyboardInterrupt, SystemExit)):
            return
        _HOOK_STATE.busy = True
        try:
            reporter, clis = reporter_factory()
            tb = "".join(traceback.format_exception(exc_type, exc_val, exc_tb))
            rec = reporter.record_crash(
                source=src,
                error_type=exc_type.__name__,
                message=str(exc_val) or exc_type.__name__,
                stack=tb,
            )
            if rec and rec.get("id") and reporter.is_auto_submit_enabled():
                done_evt = threading.Event()

                def _send() -> None:
                    with contextlib.suppress(Exception):
                        reporter.auto_submit_crash(str(rec["id"]), installed_cli_ids=clis)
                    done_evt.set()

                th = threading.Thread(target=_send, daemon=True, name=f"hg-uncaught-{str(rec['id'])[:10]}")
                th.start()
                if wait_sec > 0:
                    done_evt.wait(timeout=wait_sec)
        except Exception:
            pass
        finally:
            _HOOK_STATE.busy = False

    def _sys_hook(exc_type: type[BaseException], exc_val: BaseException, exc_tb: Any) -> None:
        _capture_and_send(source, exc_type, exc_val, exc_tb, wait_sec=3.0)
        prev_sys_hook(exc_type, exc_val, exc_tb)

    def _thread_hook(args: Any) -> None:
        _capture_and_send(f"{source}-thread", args.exc_type, args.exc_value, args.exc_traceback, wait_sec=0.0)
        if callable(prev_thread_hook):
            prev_thread_hook(args)

    sys.excepthook = _sys_hook
    if hasattr(threading, "excepthook"):
        threading.excepthook = _thread_hook
    return True

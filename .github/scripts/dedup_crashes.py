#!/usr/bin/env python3
"""Automatically detect, link, and close duplicate crash report issues on GitHub."""
from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.request
from typing import Any

_FP_COMMENT_RE = re.compile(r"<!--\s*hellsgate-fingerprint:\s*([a-f0-9]{8,16})\s*-->", re.IGNORECASE)
_FP_BULLET_RE = re.compile(r"Fingerprint:\*{0,2}\s*`?([a-f0-9]{8,16})`?", re.IGNORECASE)
_ERROR_LINE_RE = re.compile(r"^\s*-\s*\*{0,2}Error:\*{0,2}\s*`?(.+?)`?\s*$", re.IGNORECASE | re.MULTILINE)


def _normalize_signature(text: str) -> str:
    s = re.sub(r"0x[0-9a-fA-F]+", "0xADDR", str(text or ""))
    s = re.sub(r"crash-[0-9a-fA-F]+", "crash-ID", s)
    s = re.sub(r"\bline\s+\d+\b", "line N", s, flags=re.IGNORECASE)
    s = re.sub(r"\b\d{4,}\b", "NUM", s)
    return re.sub(r"\s+", " ", s).strip().lower()


def extract_crash_dedup_key(title: str, body: str) -> str | None:
    """Return a canonical deduplication key for crash issues, or None for non-crash issues."""
    t = str(title or "").strip()
    b = str(body or "")

    for rx in (_FP_COMMENT_RE, _FP_BULLET_RE):
        m = rx.search(b)
        if m:
            return f"fp:{m.group(1).lower()}"

    is_crash = (
        t.lower().startswith("[auto-crash]")
        or "Attached Sanitized Crash Trace" in b
        or "automatically captured and scrubbed crash report" in b.lower()
    )
    if not is_crash:
        return None

    m_err = _ERROR_LINE_RE.search(b)
    if m_err:
        sig_src = m_err.group(1)
    elif t.lower().startswith("[auto-crash]"):
        sig_src = t[len("[auto-crash]") :].strip()
    else:
        sig_src = t
    norm = _normalize_signature(sig_src)[:200]
    if not norm:
        return None
    digest = hashlib.sha256(norm.encode("utf-8", errors="ignore")).hexdigest()[:12]
    return f"sig:{digest}"


class GitHubClient:
    """Minimal stdlib GitHub REST v3 client."""

    def __init__(self, repo: str, token: str) -> None:
        self.repo = repo
        self.token = token
        self.api_base = f"https://api.github.com/repos/{repo}"

    def request(self, method: str, path: str, payload: dict[str, Any] | list[str] | None = None) -> Any:
        url = path if path.startswith("https://") else f"{self.api_base}{path}"
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            method=method,
            headers={
                "Authorization": f"Bearer {self.token}",
                "Accept": "application/vnd.github+json",
                "Content-Type": "application/json",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "HellsGate-Crash-Dedup/1.0",
            },
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read().decode("utf-8", errors="ignore")
            return json.loads(raw) if raw.strip() else {}

    def list_open_issues(self) -> list[dict[str, Any]]:
        issues: list[dict[str, Any]] = []
        page = 1
        while page <= 10:
            batch = self.request(
                "GET",
                f"/issues?state=open&sort=created&direction=asc&per_page=100&page={page}",
            )
            if not isinstance(batch, list) or not batch:
                break
            for item in batch:
                if isinstance(item, dict) and "pull_request" not in item:
                    issues.append(item)
            if len(batch) < 100:
                break
            page += 1
        issues.sort(key=lambda it: int(it.get("number") or 0))
        return issues

    def ensure_duplicate_label(self) -> None:
        try:
            self.request("GET", "/labels/duplicate")
            return
        except urllib.error.HTTPError as exc:
            if exc.code != 404:
                return
        with contextlib.suppress(urllib.error.HTTPError):
            self.request(
                "POST",
                "/labels",
                {
                    "name": "duplicate",
                    "color": "cfd3d7",
                    "description": "This issue or crash report duplicates an existing open issue",
                },
            )

    def list_comments(self, issue_number: int) -> list[dict[str, Any]]:
        res = self.request("GET", f"/issues/{issue_number}/comments?per_page=100")
        return res if isinstance(res, list) else []

    def add_comment(self, issue_number: int, body: str) -> None:
        self.request("POST", f"/issues/{issue_number}/comments", {"body": body})

    def add_labels(self, issue_number: int, labels: list[str]) -> None:
        self.request("POST", f"/issues/{issue_number}/labels", {"labels": labels})

    def close_as_duplicate(self, issue_number: int, canonical_id: int) -> None:
        try:
            self.request(
                "PATCH",
                f"/issues/{issue_number}",
                {
                    "state": "closed",
                    "state_reason": "duplicate",
                    "duplicate_issue_id": canonical_id,
                },
            )
        except urllib.error.HTTPError as exc:
            if exc.code == 422:
                self.request(
                    "PATCH",
                    f"/issues/{issue_number}",
                    {"state": "closed", "state_reason": "not_planned"},
                )
            else:
                raise


def deduplicate_open_issues(
    client: GitHubClient,
    *,
    target_issue_number: int | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Identify and automatically close duplicate crash issues while linking canonical ones."""
    open_issues = client.list_open_issues()
    canonical_by_key: dict[str, dict[str, Any]] = {}
    duplicates: list[tuple[str, dict[str, Any], dict[str, Any]]] = []

    for iss in open_issues:
        key = extract_crash_dedup_key(str(iss.get("title") or ""), str(iss.get("body") or ""))
        if not key:
            continue
        if key not in canonical_by_key:
            canonical_by_key[key] = iss
        else:
            canonical = canonical_by_key[key]
            if int(iss["number"]) != int(canonical["number"]):
                duplicates.append((key, canonical, iss))

    if target_issue_number is not None:
        duplicates = [pair for pair in duplicates if int(pair[2]["number"]) == int(target_issue_number)]

    closed: list[dict[str, Any]] = []
    if duplicates and not dry_run:
        client.ensure_duplicate_label()

    for key, canonical, dup in duplicates:
        c_num = int(canonical["number"])
        d_num = int(dup["number"])
        c_id = int(canonical["id"])
        closed.append({"duplicate": d_num, "canonical": c_num, "key": key})
        if dry_run:
            continue

        existing_comments = client.list_comments(c_num)
        marker = f"#{d_num}"
        if not any(marker in str(c.get("body") or "") for c in existing_comments):
            client.add_comment(
                c_num,
                f"Consolidated duplicate crash report #{d_num} (`{key}`) into this issue.",
            )

        client.add_labels(d_num, ["duplicate"])
        client.add_comment(
            d_num,
            f"Automatically marked and closed as a duplicate of #{c_num} (`{key}`). "
            "All matching anonymous crash reports are tracked in that open issue.",
        )
        client.close_as_duplicate(d_num, c_id)

    return {
        "ok": True,
        "openCount": len(open_issues),
        "closedCount": len(closed),
        "closed": closed,
        "dryRun": dry_run,
    }


def main() -> int:
    repo = str(os.environ.get("GITHUB_REPOSITORY") or "").strip()
    token = str(os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or "").strip()
    if not repo or not token:
        print("Missing GITHUB_REPOSITORY or GH_TOKEN/GITHUB_TOKEN", file=sys.stderr)
        return 1

    raw_num = str(os.environ.get("ISSUE_NUMBER") or "").strip()
    target_num = int(raw_num) if raw_num.isdigit() else None
    dry_run = str(os.environ.get("DRY_RUN") or "").strip().lower() in ("1", "true", "yes")

    client = GitHubClient(repo, token)
    result = deduplicate_open_issues(client, target_issue_number=target_num, dry_run=dry_run)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

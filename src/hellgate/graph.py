"""Knowledge vault graph builder & cross-agent live/recent file activity telemetry."""
from __future__ import annotations

import contextlib
import json
import os
import re
import sqlite3
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

WIKILINK_RE = re.compile(r"\[\[([^\]|#\n]+)(?:#[^\]|\n]+)?(?:\|[^\]]+)?\]\]")
MDLINK_RE = re.compile(r"\[[^\]]+\]\(([^)\s]+)\)")
TAG_RE = re.compile(r"(?:^|\s)#([A-Za-z][A-Za-z0-9_/-]{1,40})")
WRITE_TOOLS = {"write_file", "write_to_file", "edit_file", "replace_file_content", "multi_replace_file_content"}
READ_TOOLS = {"read_file", "view_file", "view_file_outline", "view_code_item", "grep_search", "find_by_name"}


def _iso_from_epoch(ts: float | int) -> str:
    val = float(ts)
    if val > 1e12:  # milliseconds
        val /= 1000.0
    return datetime.fromtimestamp(val, tz=UTC).replace(microsecond=0).isoformat()


def _parse_iso_epoch(raw: str) -> float:
    txt = (raw or "").strip()
    if not txt:
        return 0.0
    try:
        return datetime.fromisoformat(txt.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return 0.0


def _short_path(raw: str) -> str:
    txt = str(raw or "").strip()
    home = str(Path.home())
    if txt.startswith(home + os.sep):
        return "~" + txt[len(home) :]
    return txt


def _read_tail_lines(path: Path, max_bytes: int = 220_000) -> list[str]:
    try:
        size = path.stat().st_size
        with open(path, "rb") as fh:
            if size > max_bytes:
                fh.seek(size - max_bytes)
                fh.readline()  # discard partial first line
            raw = fh.read().decode("utf-8", errors="ignore")
        return raw.splitlines()
    except OSError:
        return []


def _extract_vault_graph(workspaces: list[dict[str, Any]], max_nodes: int = 180) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, str]]:
    """Scan registered workspaces cleanly and build note/canvas nodes plus wikilink/canvas edges."""
    all_entries: list[dict[str, Any]] = []
    lookup: dict[str, str] = {}
    abs_to_id: dict[str, str] = {}

    for w in workspaces:
        if not w.get("exists"):
            continue
        root = Path(w["rootPath"])
        ws_name = str(w["name"])
        try:
            real_root = root.resolve()
        except OSError:
            real_root = root

        for dirpath, dirnames, filenames in os.walk(real_root):
            dirnames[:] = sorted(d for d in dirnames if not d.startswith(".") and d not in ("raw", "_processed", "node_modules"))
            for fn in sorted(filenames):
                if not (fn.endswith(".md") or fn.endswith(".canvas")):
                    continue
                fp = Path(dirpath) / fn
                if fn.endswith(".excalidraw.md"):
                    ext = "excalidraw"
                elif fn.endswith(".canvas"):
                    ext = "canvas"
                else:
                    ext = "md"
                try:
                    inner = fp.relative_to(real_root).as_posix()
                    rel = f"{ws_name}/{inner}"
                    abs_str = str(fp.resolve())
                    mtime = fp.stat().st_mtime
                except OSError:
                    continue
                node_id = f"vault:{rel}"
                folder = inner.rsplit("/", 1)[0] if "/" in inner else ""
                stem = fn[:-7] if fn.endswith(".canvas") else (fn[:-14] if fn.endswith(".excalidraw.md") else fn[:-3])
                all_entries.append(
                    {
                        "id": node_id,
                        "label": stem,
                        "path": rel,
                        "absPath": abs_str,
                        "workspace": ws_name,
                        "folder": folder,
                        "ext": ext,
                        "kind": "vault-canvas" if ext in ("canvas", "excalidraw") else "vault-note",
                        "mtime": mtime,
                        "inDegree": 0,
                        "outDegree": 0,
                    }
                )
                abs_to_id[abs_str] = node_id
                for key in (
                    rel.lower(),
                    f"{ws_name}/{inner.rsplit('.', 1)[0]}".lower(),
                    inner.lower(),
                    inner.rsplit(".", 1)[0].lower(),
                    fn.lower(),
                    stem.lower(),
                ):
                    lookup.setdefault(key, node_id)

    all_entries.sort(key=lambda e: e["mtime"], reverse=True)
    selected = all_entries[:max_nodes]
    node_map = {n["id"]: n for n in selected}
    edges: list[dict[str, Any]] = []
    seen_edges: set[tuple[str, str, str]] = set()

    def add_link(src_id: str, target_raw: str, kind: str) -> None:
        cleaned = (target_raw or "").split("#")[0].split("|")[0].strip().replace("\\", "/")
        if not cleaned or cleaned.startswith(("http://", "https://", "mailto:")):
            return
        t_low = cleaned.lower().lstrip("./")
        dst_id = lookup.get(t_low) or lookup.get(f"{t_low}.md") or lookup.get(t_low.split("/")[-1])
        if not dst_id or dst_id == src_id or dst_id not in node_map:
            return
        sig = (src_id, dst_id, kind)
        if sig in seen_edges:
            return
        seen_edges.add(sig)
        edges.append({"source": src_id, "target": dst_id, "kind": kind})
        node_map[src_id]["outDegree"] += 1
        node_map[dst_id]["inDegree"] += 1

    for n in selected:
        try:
            text = Path(n["absPath"]).read_text(encoding="utf-8", errors="ignore")[:49152]
        except OSError:
            continue
        if n["ext"] == "canvas":
            try:
                cdata = json.loads(text)
                for cn in cdata.get("nodes") or []:
                    if isinstance(cn, dict) and cn.get("type") == "file" and cn.get("file"):
                        add_link(n["id"], str(cn["file"]), "canvas-link")
                    elif isinstance(cn, dict) and cn.get("text"):
                        for m in WIKILINK_RE.findall(str(cn["text"])):
                            add_link(n["id"], m, "canvas-link")
            except ValueError:
                pass
        elif n["ext"] == "md":
            for m in WIKILINK_RE.findall(text):
                add_link(n["id"], m, "wikilink")
            for m in MDLINK_RE.findall(text):
                if m.endswith((".md", ".canvas")) or "://" not in m:
                    add_link(n["id"], m, "mdlink")

    return selected, edges, abs_to_id


def _detect_live_processes(platforms_mgr: Any) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    """Detect currently running agent CLIs cleanly, plus active Linux conversation UUIDs from /proc/<pid>/fd."""
    live: list[dict[str, Any]] = []
    live_convs: dict[str, dict[str, Any]] = {}
    seen_pids: set[int] = set()

    try:
        agy = platforms_mgr.agy_manager_status(include_doctor=False)
        for inst in agy.get("instances") or []:
            pid = int(inst.get("pid") or 0)
            if pid <= 0:
                continue
            seen_pids.add(pid)
            started_ts = float(inst.get("started_at") or time.time())
            entry = {
                "platform": "agy",
                "account": str(inst.get("account") or ""),
                "pid": pid,
                "cwd": str(inst.get("cwd") or ""),
                "mode": str(inst.get("mode") or "TUI"),
                "startedAt": _iso_from_epoch(started_ts),
                "conversationIds": [],
            }
            _inspect_linux_proc(pid, entry, live_convs)
            live.append(entry)
    except Exception:
        pass

    # Detect additional live POSIX CLI agent processes (opencode, claude, codex, standalone agy) cleanly.
    if os.name != "nt":
        try:
            out = subprocess.check_output(["ps", "-eo", "pid=,comm=,args="], text=True, timeout=2.0)
            for ln in out.splitlines():
                parts = ln.strip().split(None, 2)
                if len(parts) < 2:
                    continue
                try:
                    pid = int(parts[0])
                except ValueError:
                    continue
                if pid in seen_pids:
                    continue
                comm = Path(parts[1]).name.lower()
                args = parts[2] if len(parts) > 2 else comm
                plat = ""
                if comm == "agy" or comm.startswith("antigravity"):
                    plat = "agy"
                elif comm == "opencode" or "/opencode " in args:
                    plat = "opencode"
                elif comm == "claude":
                    plat = "claude"
                elif comm == "codex":
                    plat = "codex"
                if not plat:
                    continue
                seen_pids.add(pid)
                cwd = ""
                started = ""
                pdir = Path(f"/proc/{pid}")
                if pdir.is_dir():
                    try:
                        cwd = os.readlink(pdir / "cwd")
                    except OSError:
                        cwd = ""
                    try:
                        started = _iso_from_epoch(pdir.stat().st_mtime)
                    except OSError:
                        started = ""
                entry = {
                    "platform": plat,
                    "account": "",
                    "pid": pid,
                    "cwd": cwd,
                    "mode": "CLI",
                    "startedAt": started,
                    "conversationIds": [],
                }
                _inspect_linux_proc(pid, entry, live_convs)
                live.append(entry)
        except Exception:
            pass

    return live, live_convs


def _inspect_linux_proc(pid: int, entry: dict[str, Any], live_convs: dict[str, dict[str, Any]]) -> None:
    """Inspect user-owned /proc/<pid>/fd and cwd safely to map open AGY conversation DBs."""
    pdir = Path(f"/proc/{pid}")
    if not pdir.is_dir():
        return
    if not entry.get("cwd"):
        with contextlib.suppress(OSError):
            entry["cwd"] = os.readlink(pdir / "cwd")
    fd_dir = pdir / "fd"
    if not fd_dir.is_dir():
        return
    try:
        for fd in fd_dir.iterdir():
            try:
                target = os.readlink(fd)
            except OSError:
                continue
            m = re.search(r"/conversations/([0-9a-f-]{32,})\.db$", target)
            if m:
                cid = m.group(1)
                if cid not in entry["conversationIds"]:
                    entry["conversationIds"].append(cid)
                live_convs[cid] = {
                    "pid": pid,
                    "platform": entry["platform"],
                    "account": entry.get("account") or "",
                    "cwd": entry.get("cwd") or "",
                }
    except OSError:
        pass


def _scan_agy_transcripts(cutoff_epoch: float, live_convs: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """Extract timestamped file read/edit actions cleanly from recent AGY brain transcript logs."""
    events: list[dict[str, Any]] = []
    brain_roots: list[tuple[str, Path]] = []

    host_brain = Path.home() / ".gemini" / "antigravity-cli" / "brain"
    if host_brain.is_dir():
        brain_roots.append(("", host_brain))

    mgr_accts = Path.home() / ".agy-cli-manager" / "accounts"
    if mgr_accts.is_dir():
        try:
            for d in mgr_accts.iterdir():
                b = d / ".gemini" / "antigravity-cli" / "brain"
                if b.is_dir():
                    brain_roots.append((d.name, b))
        except OSError:
            pass

    for acct_name, broot in brain_roots:
        try:
            conv_dirs = [d for d in broot.iterdir() if d.is_dir()]
        except OSError:
            continue
        # Inspect newest conversations first.
        scored: list[tuple[float, str, Path]] = []
        for cd in conv_dirs:
            tf = cd / ".system_generated" / "logs" / "transcript.jsonl"
            if not tf.is_file():
                continue
            try:
                mt = tf.stat().st_mtime
            except OSError:
                continue
            if mt >= cutoff_epoch or cd.name in live_convs:
                scored.append((mt, cd.name, tf))
        scored.sort(reverse=True)

        for _, conv_id, tf in scored[:12]:
            live_meta = live_convs.get(conv_id)
            effective_acct = (live_meta or {}).get("account") or acct_name or "active"
            is_live_conv = bool(live_meta)
            lines = _read_tail_lines(tf, max_bytes=200_000)
            per_file_latest: dict[tuple[str, str], dict[str, Any]] = {}

            for ln in lines:
                if '"tool_calls"' not in ln:
                    continue
                try:
                    rec = json.loads(ln)
                except ValueError:
                    continue
                tcalls = rec.get("tool_calls") or []
                if not isinstance(tcalls, list):
                    continue
                raw_ts = str(rec.get("created_at") or "")
                epoch = _parse_iso_epoch(raw_ts)
                if not is_live_conv and epoch and epoch < cutoff_epoch:
                    continue
                for tc in tcalls:
                    if not isinstance(tc, dict):
                        continue
                    tname = str(tc.get("name") or "").strip()
                    args = tc.get("args") or {}
                    if not isinstance(args, dict):
                        continue
                    if tname in WRITE_TOOLS:
                        act = "edit"
                    elif tname in READ_TOOLS:
                        act = "read"
                    else:
                        continue
                    fpath = ""
                    for k in ("Path", "TargetFile", "AbsolutePath", "path", "file_path"):
                        val = args.get(k)
                        if isinstance(val, str) and val.strip():
                            fpath = val.strip().strip('"').strip("'")
                            break
                    if not fpath or fpath.startswith("."):
                        continue
                    key = (fpath, act)
                    prev = per_file_latest.get(key)
                    cnt = (prev["count"] + 1) if prev else 1
                    if not prev or epoch >= prev["epoch"]:
                        per_file_latest[key] = {
                            "agent": "agy",
                            "account": effective_acct,
                            "conversationId": conv_id,
                            "pid": (live_meta or {}).get("pid"),
                            "status": "live" if (is_live_conv and (time.time() - epoch) < 1200) else "recent",
                            "action": act,
                            "tool": tname,
                            "file": fpath,
                            "shortFile": _short_path(fpath),
                            "timestamp": raw_ts or _iso_from_epoch(epoch),
                            "epoch": epoch,
                            "count": cnt,
                            "source": "transcript",
                        }
                    else:
                        prev["count"] = cnt

            events.extend(per_file_latest.values())
    return events


def _scan_opencode_sessions(cutoff_epoch: float, live_procs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Read OpenCode v2 SQLite session directory & diff metadata cleanly in read-only mode."""
    events: list[dict[str, Any]] = []
    db_file = Path.home() / ".local" / "share" / "opencode" / "opencode.db"
    if not db_file.is_file():
        return events
    live_cwds = {p["cwd"] for p in live_procs if p["platform"] == "opencode" and p.get("cwd")}
    try:
        conn = sqlite3.connect(f"file:{db_file}?mode=ro", uri=True, timeout=2.0)
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT id, directory, title, agent, time_updated, summary_diffs FROM session_v2 ORDER BY time_updated DESC LIMIT 20"
        ).fetchall()
        conn.close()
    except Exception:
        return events

    for r in rows:
        ts_val = float(r["time_updated"] or 0)
        epoch = ts_val / 1000.0 if ts_val > 1e12 else ts_val
        if epoch < cutoff_epoch:
            continue
        directory = str(r["directory"] or "").strip()
        is_live = directory in live_cwds or (time.time() - epoch) < 600
        diffs_raw = r["summary_diffs"]
        touched: list[str] = []
        if isinstance(diffs_raw, str) and diffs_raw.strip().startswith("["):
            try:
                parsed = json.loads(diffs_raw)
                for item in parsed[:12]:
                    if isinstance(item, dict) and item.get("file"):
                        f = str(item["file"])
                        touched.append(f if os.path.isabs(f) else (os.path.join(directory, f) if directory else f))
            except ValueError:
                pass
        if touched:
            for f in touched:
                events.append(
                    {
                        "agent": "opencode",
                        "account": str(r["agent"] or "default"),
                        "status": "live" if is_live else "recent",
                        "action": "edit",
                        "tool": "diff",
                        "file": f,
                        "shortFile": _short_path(f),
                        "timestamp": _iso_from_epoch(epoch),
                        "epoch": epoch,
                        "count": 1,
                        "source": "opencode-db",
                    }
                )
        elif directory:
            events.append(
                {
                    "agent": "opencode",
                    "account": str(r["agent"] or "default"),
                    "status": "live" if is_live else "recent",
                    "action": "session",
                    "tool": "opencode",
                    "file": directory,
                    "shortFile": _short_path(directory),
                    "note": str(r["title"] or ""),
                    "timestamp": _iso_from_epoch(epoch),
                    "epoch": epoch,
                    "count": 1,
                    "source": "opencode-db",
                }
            )
    return events


def _scan_agent_memory_and_launches(workspaces: list[dict[str, Any]], platforms_mgr: Any, cutoff_epoch: float) -> list[dict[str, Any]]:
    """Combine Agent-Memory daily markdown logs and Hell'sGate agent_sessions launch history."""
    events: list[dict[str, Any]] = []
    mem_ws = next((w for w in workspaces if w.get("exists") and w.get("name") == "Agent-Memory"), None)
    if mem_ws:
        log_dir = Path(mem_ws["rootPath"]) / "logs"
        if log_dir.is_dir():
            log_files = sorted(log_dir.glob("????-??-??.md"), reverse=True)[:5]
            for lf in log_files:
                day_str = lf.stem
                try:
                    lines = lf.read_text(encoding="utf-8", errors="ignore").splitlines()
                except OSError:
                    continue
                cur_agent = ""
                cur_ts = ""
                cur_epoch = 0.0
                for ln in lines:
                    hm = re.match(r"^##\s+(\d{2}:\d{2})\s+[—-]\s+([^—\n]+)\s+[—-]\s+(.+)$", ln.strip())
                    if hm:
                        cur_ts = f"{day_str}T{hm.group(1)}:00"
                        cur_agent = hm.group(2).strip().lower()
                        cur_epoch = _parse_iso_epoch(cur_ts) or lf.stat().st_mtime
                        continue
                    if cur_agent and ln.strip().startswith("-"):
                        refs = re.findall(
                            r"(?:file://([^\s)>#]+)|\[\[([^\]|#\n]+)(?:#[^\]\n]+)?(?:\|[^\]]+)?\]\]|`(/[^`\n]+)`)",
                            ln,
                        )
                        for ref in refs[:4]:
                            clean_ref = next((x for x in ref if x), "").strip()
                            if clean_ref:
                                events.append(
                                    {
                                        "agent": cur_agent,
                                        "account": "",
                                        "status": "logged",
                                        "action": "log",
                                        "tool": "daily-log",
                                        "file": clean_ref,
                                        "shortFile": _short_path(clean_ref),
                                        "timestamp": cur_ts,
                                        "epoch": cur_epoch,
                                        "count": 1,
                                        "source": f"log:{lf.name}",
                                    }
                                )

    for launch in platforms_mgr.list_recent_launches(limit=25):
        ep = _parse_iso_epoch(launch["launchedAt"])
        if ep and ep < cutoff_epoch:
            continue
        cwd = launch["cwd"] or str(Path.home())
        events.append(
            {
                "agent": launch["platform"],
                "account": launch["account"],
                "status": "launched",
                "action": "launch",
                "tool": "hellgate",
                "file": cwd,
                "shortFile": _short_path(cwd),
                "note": launch["title"],
                "timestamp": launch["launchedAt"],
                "epoch": ep,
                "count": 1,
                "source": "hellgate-launch",
            }
        )
    return events


def build_knowledge_and_agent_graph(app: Any, *, hours: int = 72) -> dict[str, Any]:
    """Assemble full vault link graph plus live & historical agent-to-file activity graph & timeline."""
    cutoff = time.time() - max(1, hours) * 3600
    workspaces = app.workspaces.list_workspaces()
    vault_nodes, vault_edges, abs_to_vault_id = _extract_vault_graph(workspaces)

    live_procs, live_convs = _detect_live_processes(app.platforms)
    raw_events: list[dict[str, Any]] = []
    raw_events.extend(_scan_agy_transcripts(cutoff, live_convs))
    raw_events.extend(_scan_opencode_sessions(cutoff, live_procs))
    raw_events.extend(_scan_agent_memory_and_launches(workspaces, app.platforms, cutoff))

    # Deduplicate & sort events newest first.
    raw_events.sort(key=lambda e: float(e.get("epoch") or 0.0), reverse=True)
    timeline = raw_events[:80]

    nodes: list[dict[str, Any]] = list(vault_nodes)
    node_ids = {n["id"] for n in nodes}
    edges: list[dict[str, Any]] = list(vault_edges)
    seen_agent_edges: set[tuple[str, str, str]] = set()

    def ensure_agent_node(agent_name: str, acct: str = "", *, is_live: bool = False, pid: int | None = None, cwd: str = "", ts: str = "") -> str:
        clean_agent = re.sub(r"[^a-z0-9._-]+", "-", (agent_name or "agent").lower()).strip("-") or "agent"
        label = f"{clean_agent} ({acct})" if acct else clean_agent
        aid = f"agent:{clean_agent}:{acct}" if acct else f"agent:{clean_agent}"
        existing = next((n for n in nodes if n["id"] == aid), None)
        if existing:
            if is_live:
                existing["live"] = True
            if pid and pid not in existing["pids"]:
                existing["pids"].append(pid)
            if cwd and not existing.get("cwd"):
                existing["cwd"] = cwd
            if ts and ts > str(existing.get("lastSeen") or ""):
                existing["lastSeen"] = ts
            existing["eventCount"] += 1
            return aid
        node = {
            "id": aid,
            "label": label,
            "kind": "agent",
            "agent": clean_agent,
            "account": acct,
            "live": is_live,
            "pids": [pid] if pid else [],
            "cwd": cwd,
            "lastSeen": ts,
            "workspace": "_agents",
            "ext": "agent",
            "inDegree": 0,
            "outDegree": 0,
            "eventCount": 1,
        }
        nodes.append(node)
        node_ids.add(aid)
        return aid

    # Seed currently live OS agent processes even if idle without recent tool writes.
    for lp in live_procs:
        aid = ensure_agent_node(
            lp["platform"],
            lp.get("account") or "",
            is_live=True,
            pid=lp.get("pid"),
            cwd=lp.get("cwd") or "",
            ts=lp.get("startedAt") or "",
        )
        if lp.get("cwd"):
            target_id = abs_to_vault_id.get(lp["cwd"])
            if not target_id:
                target_id = f"dir:{lp['cwd']}"
                if target_id not in node_ids:
                    nodes.append(
                        {
                            "id": target_id,
                            "label": Path(lp["cwd"]).name or lp["cwd"],
                            "path": _short_path(lp["cwd"]),
                            "absPath": lp["cwd"],
                            "workspace": "_active_dirs",
                            "kind": "workspace-dir",
                            "ext": "dir",
                            "live": True,
                            "inDegree": 0,
                            "outDegree": 0,
                        }
                    )
                    node_ids.add(target_id)
            sig = (aid, target_id, "live-cwd")
            if sig not in seen_agent_edges:
                seen_agent_edges.add(sig)
                edges.append({"source": aid, "target": target_id, "kind": "agent-live", "timestamp": lp.get("startedAt") or ""})

    extra_file_budget = 40
    for ev in timeline[:60]:
        f_raw = str(ev.get("file") or "").strip()
        if not f_raw:
            continue
        is_live = ev.get("status") == "live"
        aid = ensure_agent_node(
            ev["agent"],
            ev.get("account") or "",
            is_live=is_live,
            pid=ev.get("pid"),
            ts=ev.get("timestamp") or "",
        )
        # Map touched file into vault node if present, else add top workspace file node.
        resolved_target = abs_to_vault_id.get(f_raw)
        if not resolved_target:
            f_low = f_raw.lower().lstrip("./")
            resolved_target = next(
                (
                    n["id"]
                    for n in vault_nodes
                    if n["path"].lower() in (f_low, f_low + ".md")
                    or f_raw.endswith("/" + n["path"])
                    or n["path"].lower().endswith("/" + f_low + ".md")
                    or n["label"].lower() == f_low
                ),
                None,
            )
        if not resolved_target:
            is_dir = ev.get("action") in ("session", "launch") or Path(f_raw).is_dir()
            kind = "workspace-dir" if is_dir else "workspace-file"
            tid = f"{'dir' if is_dir else 'file'}:{f_raw}"
            if tid not in node_ids:
                if extra_file_budget <= 0:
                    continue
                extra_file_budget -= 1
                nodes.append(
                    {
                        "id": tid,
                        "label": Path(f_raw).name or f_raw,
                        "path": _short_path(f_raw),
                        "absPath": f_raw,
                        "workspace": "_projects",
                        "kind": kind,
                        "ext": "dir" if is_dir else (Path(f_raw).suffix.lstrip(".") or "file"),
                        "live": is_live,
                        "inDegree": 0,
                        "outDegree": 0,
                    }
                )
                node_ids.add(tid)
            resolved_target = tid

        edge_kind = "agent-live" if is_live else ("agent-edit" if ev.get("action") == "edit" else "agent-touch")
        sig = (aid, resolved_target, edge_kind)
        if sig not in seen_agent_edges:
            seen_agent_edges.add(sig)
            edges.append(
                {
                    "source": aid,
                    "target": resolved_target,
                    "kind": edge_kind,
                    "action": ev.get("action") or "",
                    "timestamp": ev.get("timestamp") or "",
                }
            )

    # Recompute degrees for layout weighting
    deg_map = {n["id"]: [0, 0] for n in nodes}
    for e in edges:
        if e["source"] in deg_map and e["target"] in deg_map:
            deg_map[e["source"]][0] += 1
            deg_map[e["target"]][1] += 1
    for n in nodes:
        n["outDegree"], n["inDegree"] = deg_map.get(n["id"], [0, 0])

    return {
        "generatedAt": datetime.now(UTC).replace(microsecond=0).isoformat(),
        "summary": {
            "vaultNodes": len(vault_nodes),
            "vaultEdges": len(vault_edges),
            "liveAgents": len(live_procs),
            "agentNodes": sum(1 for n in nodes if n["kind"] == "agent"),
            "timelineCount": len(timeline),
        },
        "workspaces": [w["name"] for w in workspaces if w.get("exists")],
        "nodes": nodes,
        "edges": edges,
        "liveAgents": live_procs,
        "timeline": timeline,
    }

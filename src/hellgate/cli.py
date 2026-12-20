"""Hell'sGate CLI entry point for Windows, macOS, and Linux."""
from __future__ import annotations

import argparse
import getpass
import json
import os
import platform
import sys
import threading
import time
from pathlib import Path
from typing import Any

from . import __version__
from .commands import _has_real_cmd
from .config import TERMS_VERSION, accept_terms, load_settings, resolve_paths
from .migrate import migrate_gate_studio
from .plugins import scaffold_plugin, validate_plugin_dir
from .service import (
    ensure_service_running,
    install_service,
    is_service_healthy,
    uninstall_service,
    windows_startup_status,
)
from .skills import install_bundled_skills, list_bundled_skills
from .telemetry import install_exception_hooks, load_terms_text
from .terminal import detect_terminal
from .webapp import find_chromium_browser, open_webapp, toggle_webapp


def _is_windows() -> bool:
    return os.name == "nt"


def _cmd_doctor(app: object, *, as_json: bool) -> int:
    platforms = app.platforms.list_platforms()
    settings = load_settings(app.paths)
    browser = find_chromium_browser()
    term = detect_terminal(str(settings.get("preferredTerminal") or "auto"))
    checks = [
        {"name": "version", "ok": True, "detail": f"Hell'sGate {__version__} ({platform.system()} / Python {platform.python_version()})"},
        {"name": "database", "ok": app.paths.db_path.is_file(), "detail": str(app.paths.db_path)},
        {"name": "browser_webapp", "ok": bool(browser), "detail": browser or "default system browser fallback"},
        {"name": "terminal", "ok": bool(term), "detail": term or "none detected on PATH"},
        {
            "name": "connected_platforms",
            "ok": any(p["connected"] for p in platforms),
            "detail": ", ".join(f"{p['id']}({'ok' if p['available'] else 'missing'})" for p in platforms if p["connected"]) or "none",
        },
        {"name": "external_keys", "ok": True, "detail": f"{len(app.keys.list_keys())} configured key(s)"},
        {
            "name": "bundled_skills",
            "ok": list_bundled_skills()["total"] > 0,
            "detail": f"{list_bundled_skills()['total']} bundled skill(s) ready",
        },
    ]
    if _is_windows():
        ws = windows_startup_status()
        hk_disp = ws["hotkey"] or "disabled"
        checks.append(
            {
                "name": "windows_startup",
                "ok": bool(ws["startupExists"] and ws["startMenuExists"]),
                "detail": (
                    f"startup={'yes' if ws['startupExists'] else 'no'}, "
                    f"start-menu={'yes' if ws['startMenuExists'] else 'no'}, "
                    f"open-on-logon={'yes' if ws['openOnLogon'] else 'no'}, "
                    f"hotkey={hk_disp}"
                ),
            }
        )
    payload = {"ok": True, "checks": checks}
    if as_json:
        print(json.dumps(payload, indent=2))
    else:
        for c in checks:
            print(f"{'ok ' if c['ok'] else 'warn'} {c['name']:<20} {c['detail']}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="hellsgate", description="Hell'sGate — Personal Command, Study Pathway & Multi-Agent Studio")
    p.add_argument("--root", default=None, help="Override storage root directory")
    sub = p.add_subparsers(dest="cmd")

    s_serve = sub.add_parser("serve", help="Start the Hell'sGate web server")
    s_serve.add_argument("--host", default=None, help="Bind address (default 127.0.0.1)")
    s_serve.add_argument("--port", type=int, default=None, help="Bind port (default 8765)")
    s_serve.add_argument("--open", action="store_true", help="Open webapp window after starting")

    s_open = sub.add_parser("open", help="Open Hell'sGate in standalone Chromium/Brave/Edge webapp mode")
    s_open.add_argument("--tab", default="", help="Initial tab hash (e.g. study, agents, overview)")
    s_open.add_argument("--host", default=None, help="Override target server host")
    s_open.add_argument("--port", type=int, default=None, help="Override target server port")
    s_open.add_argument("--toggle", action="store_true", help="Minimize if currently open, else reopen/focus")
    s_open.add_argument("--no-auto-start", action="store_true", help="Do not auto-install or start the background daemon before opening")
    s_open.add_argument("--no-install-service", action="store_true", help="If server is stopped, spawn it detached without re-registering OS autostart")
    s_open.add_argument("--startup", action="store_true", help="Logon startup mode: start server and open window only when windowsOpenOnLogon is enabled")

    s_tog = sub.add_parser("toggle", help="Toggle Hell'sGate webapp window (minimize when open, reopen on repeat press)")
    s_tog.add_argument("--tab", default="", help="Initial tab hash if launching for the first time")
    s_tog.add_argument("--host", default=None, help="Override target server host")
    s_tog.add_argument("--port", type=int, default=None, help="Override target server port")
    s_tog.add_argument("--no-auto-start", action="store_true", help="Do not auto-install or start the background daemon before toggling")
    s_tog.add_argument("--no-install-service", action="store_true", help="If server is stopped, spawn it detached without re-registering OS autostart")

    s_doc = sub.add_parser("doctor", help="Inspect OS paths, installed CLIs, browser, terminal, and DB")
    s_doc.add_argument("--json", action="store_true")

    s_inst = sub.add_parser("install-service", help="Install OS user background service / Windows Startup app & shortcuts")
    s_inst.add_argument("--host", default="127.0.0.1")
    s_inst.add_argument("--port", type=int, default=8765)
    s_inst.add_argument("--hotkey", default=None, help="Windows Start Menu global toggle hotkey (default Ctrl+Alt+Shift+G; 'none' to disable)")
    s_inst.add_argument("--no-open-on-logon", action="store_true", help="Windows: start server silently at logon without opening the dashboard window")
    s_inst.add_argument("--no-desktop-shortcut", action="store_true", help="Windows: skip creating the Desktop shortcut")

    sub.add_parser("uninstall-service", help="Remove OS user background service")

    s_upd = sub.add_parser("update", help="Check for Hell'sGate updates and safely upgrade (detached swap on Windows)")
    s_upd.add_argument("--check", action="store_true", help="Only check for updates without installing")
    s_upd.add_argument("--channel", choices=["stable", "main"], default=None, help="Update channel (stable=PyPI/Releases, main=GitHub main)")
    s_upd.add_argument("--force", action="store_true", help="Force reinstall even if already on the latest version/commit")
    s_upd.add_argument("--record-current", action="store_true", help="Record current install channel and baseline commit SHA")
    s_upd.add_argument("--json", action="store_true")

    s_mig = sub.add_parser("migrate", aliases=["migrate-gate-studio"], help="Import existing gate-studio data & Obsidian vaults cleanly")
    s_mig.add_argument("--obsidian-root", default=None, help="Path to Obsidian Vault parent directory")

    s_ag = sub.add_parser("agent", help="Manage connected agentic platforms")
    ag_sub = s_ag.add_subparsers(dest="agent_cmd", required=True)
    ag_sub.add_parser("list", help="List platforms and connection status")
    ag_conn = ag_sub.add_parser("connect", help="Connect a platform")
    ag_conn.add_argument("platform_id")
    ag_disc = ag_sub.add_parser("disconnect", help="Disconnect a platform")
    ag_disc.add_argument("platform_id")
    ag_run = ag_sub.add_parser("run", help="Launch parallel isolated terminal session")
    ag_run.add_argument("platform_id")
    ag_run.add_argument("account", nargs="?", default="")
    ag_auth = ag_sub.add_parser("auth", help="Run interactive isolated OAuth/CLI sign-in for an account")
    ag_auth.add_argument("platform_id")
    ag_auth.add_argument("account")
    ag_auth.add_argument("--no-browser", action="store_true", help="Print URL/code flow instead of opening browser")
    ag_add = ag_sub.add_parser("add", help="Add and sign in an isolated account")
    ag_add.add_argument("platform_id")
    ag_add.add_argument("account")
    ag_add.add_argument("--email", default="")
    ag_add.add_argument("--no-login", action="store_true", help="Create profile skeleton without launching login immediately")
    ag_add.add_argument("--no-browser", action="store_true")
    ag_imp = ag_sub.add_parser("import", help="Import the current logged-in session into a named isolated account")
    ag_imp.add_argument("platform_id")
    ag_imp.add_argument("account")
    ag_rm = ag_sub.add_parser("remove", help="Remove an isolated account profile")
    ag_rm.add_argument("platform_id")
    ag_rm.add_argument("account")
    ag_sh = ag_sub.add_parser("share-history", help="Link or detach main conversation history across isolated parallel accounts")
    ag_sh.add_argument("--enable", action="store_true", help="Share main chat history across accounts")
    ag_sh.add_argument("--disable", action="store_true", help="Keep account chat histories isolated")
    ag_sh.add_argument("--json", action="store_true")

    s_cmd = sub.add_parser("cmd", help="Search the cross-platform Linux / macOS / Windows Command & Package Directory")
    s_cmd.add_argument("query", nargs="?", default="", help="Search terms, command name, or package")
    s_cmd.add_argument(
        "--os",
        dest="os_filter",
        default="auto",
        choices=["auto", "all", "linux", "macos", "windowsPs", "windowsCmd"],
        help="Target OS filter (default: auto-detected host OS; use 'all' to compare all OSes)",
    )
    s_cmd.add_argument("--cat", default="", help="Filter by category")
    s_cmd.add_argument("--packages", action="store_true", help="List Linux & cross-OS package playbooks")
    s_cmd.add_argument("--pkg", default="", help="Print full Install-to-Uninstall playbook for a package ID or name")
    s_cmd.add_argument("--json", action="store_true")

    s_sk = sub.add_parser("skills", help="Inspect and install bundled Hell'sGate & companion AI agent skills")
    sk_sub = s_sk.add_subparsers(dest="skills_cmd", required=True)
    sk_list = sk_sub.add_parser("list", help="List bundled skills and host agent detection")
    sk_list.add_argument("--json", action="store_true")
    sk_inst = sk_sub.add_parser("install", help="Install bundled skills into AI agent folders (~/.agents, ~/.gemini, ~/.claude, ~/.codex, opencode)")
    sk_inst.add_argument("--target", default="auto", help="auto | all | agents | gemini | claude | codex | opencode | <dir>")
    sk_inst.add_argument("--force", action="store_true", help="Overwrite existing matching skill folders")
    sk_inst.add_argument("--json", action="store_true")

    s_plg = sub.add_parser("plugin", help="Community Plugin SDK: store, install, init, validate, enable/disable, list")
    plg_sub = s_plg.add_subparsers(dest="plugin_cmd", required=True)
    plg_sub.add_parser("list", help="List installed community plugins and trust hashes")
    plg_store = plg_sub.add_parser("store", help="Browse available Community Plugin Store entries")
    plg_store.add_argument("--refresh", action="store_true", help="Fetch remote GitHub plugin registry updates")
    plg_store.add_argument("--json", action="store_true")
    plg_inst = plg_sub.add_parser("install", help="Install a plugin from Store ID, owner/repo, HTTPS archive, or local path")
    plg_inst.add_argument("source", help="Store plugin ID, GitHub URL, owner/repo, .zip/.tar.gz URL, or local directory")
    plg_inst.add_argument("--subdir", default="", help="Optional subfolder inside repo or archive")
    plg_inst.add_argument("--force", action="store_true", help="Overwrite if plugin ID is already installed")
    plg_inst.add_argument("--json", action="store_true")
    plg_rm = plg_sub.add_parser("remove", help="Uninstall a community plugin cleanly")
    plg_rm.add_argument("plugin_id")
    plg_init = plg_sub.add_parser("init", help="Scaffold a new community plugin starter project")
    plg_init.add_argument("plugin_id")
    plg_init.add_argument("--dir", default=".")
    plg_init.add_argument("--name", default="")
    plg_val = plg_sub.add_parser("validate", help="Audit manifest schema, security AST, and isolated subprocess probe")
    plg_val.add_argument("path")
    plg_val.add_argument("--no-probe", action="store_true")
    plg_val.add_argument("--json", action="store_true")
    plg_en = plg_sub.add_parser("enable", help="Validate, SHA-256 trust-pin, and enable a plugin")
    plg_en.add_argument("plugin_id")
    plg_dis = plg_sub.add_parser("disable", help="Disable a community plugin")
    plg_dis.add_argument("plugin_id")

    s_rep = sub.add_parser("report", help="Privacy-safe local crash log & GitHub feedback preview")
    rep_sub = s_rep.add_subparsers(dest="report_cmd", required=True)
    rep_sub.add_parser("list", help="List stored sanitized local crash traces")
    rep_sub.add_parser("clear", help="Clear stored local crash traces")
    rep_prev = rep_sub.add_parser("preview", help="Preview anonymized GitHub issue URL & Markdown payload")
    rep_prev.add_argument("--kind", default="bug", choices=["bug", "feature", "feedback"])
    rep_prev.add_argument("--title", default="")
    rep_prev.add_argument("--crash-id", default="")
    rep_subm = rep_sub.add_parser("submit", help="Submit pending sanitized crash traces to GitHub via relay or gh CLI")
    rep_subm.add_argument("--crash-id", default="")
    rep_subm.add_argument("--force", action="store_true")

    s_key = sub.add_parser("key", help="Manage External API Keys (masked display)")
    key_sub = s_key.add_subparsers(dest="key_cmd", required=True)
    key_sub.add_parser("list", help="List configured keys (masked)")
    key_add = key_sub.add_parser("add", help="Add or update an External API key")
    key_add.add_argument("--label", required=True)
    key_add.add_argument("--provider", required=True, choices=["gemini", "openai", "anthropic", "openrouter", "openai-compatible"])
    key_add.add_argument("--model", default="")
    key_add.add_argument("--base-url", default="")
    key_del = key_sub.add_parser("delete", help="Delete an External API key")
    key_del.add_argument("key_id")

    s_study = sub.add_parser("study", help="List or manage Study Pathways")
    st_sub = s_study.add_subparsers(dest="study_cmd", required=True)
    st_sub.add_parser("list", help="List all pathways and progress")

    s_terms = sub.add_parser("terms", help="View or accept Hell'sGate Terms & Conditions (anonymous crash reporting)")
    tm_sub = s_terms.add_subparsers(dest="terms_cmd", required=True)
    tm_sub.add_parser("show", help="Display full Terms & Conditions text")
    tm_st = tm_sub.add_parser("status", help="Show Terms acceptance & anonymous crash reporting status")
    tm_st.add_argument("--json", action="store_true")
    tm_acc = tm_sub.add_parser("accept", help="Accept Terms & Conditions and enable anonymous crash reporting")
    tm_acc.add_argument("--disable-crashes", action="store_true", help="Accept license terms while keeping crash reporting disabled")
    tm_acc.add_argument("--json", action="store_true")

    return p


def _client_host(bind_host: str) -> str:
    return "127.0.0.1" if bind_host in ("0.0.0.0", "::", "") else bind_host


def _ensure_cli_daemon(args: argparse.Namespace, settings: dict[str, Any]) -> tuple[str, int]:
    bind_host = str(getattr(args, "host", None) or settings["host"])
    bind_port = int(getattr(args, "port", None) or settings["port"])
    if not getattr(args, "no_auto_start", False):
        allow_install = (args.root is None) and (not bool(getattr(args, "no_install_service", False)))
        ens_kwargs: dict[str, Any] = {
            "root": args.root,
            "allow_install_service": allow_install,
        }
        if bool(getattr(args, "startup", False)):
            ens_kwargs["timeout"] = 15.0
        status = ensure_service_running(bind_host, bind_port, **ens_kwargs)
        if not status.get("ok"):
            print(
                f"Warning: Hell'sGate server at http://{_client_host(bind_host)}:{bind_port}/ did not respond yet.",
                file=sys.stderr,
            )
    return _client_host(bind_host), bind_port


def _open_when_healthy(
    host: str,
    port: int,
    url: str,
    launch_kwargs: dict[str, Any],
    *,
    timeout: float = 12.0,
) -> None:
    deadline = time.monotonic() + max(0.5, float(timeout))
    while time.monotonic() < deadline:
        if is_service_healthy(host, port, timeout=0.5):
            break
        time.sleep(0.15)
    open_webapp(url, **launch_kwargs)


def _webapp_launch_kwargs(paths: Any, settings: dict[str, Any]) -> dict[str, Any]:
    use_isolated = bool(settings.get("webappIsolatedProfile", True))
    return {
        "profile_directory": str(settings.get("browserProfile") or ""),
        "user_data_dir": (paths.data_dir / "webapp-profile") if use_isolated else None,
    }


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    paths = resolve_paths(args.root)
    cmd = args.cmd or "serve"

    def _cli_reporter_factory():
        from .server import HellGateApp

        cli_app = HellGateApp(paths=paths)
        return cli_app.crashes, cli_app.installed_cli_ids()

    install_exception_hooks(_cli_reporter_factory, source="cli")

    if cmd == "terms":
        if args.terms_cmd == "show":
            print(load_terms_text())
            return 0
        if args.terms_cmd == "status":
            s = load_settings(paths)
            payload = {
                "accepted": bool(s.get("termsAccepted", False)),
                "acceptedAt": str(s.get("termsAcceptedAt") or ""),
                "version": str(s.get("termsVersion") or ""),
                "currentVersion": TERMS_VERSION,
                "crashCollectionEnabled": bool(s.get("crashCollectionEnabled", True)),
                "autoSubmitCrashReports": bool(s.get("autoSubmitCrashReports", True)),
            }
            if args.json:
                print(json.dumps(payload, indent=2))
            else:
                state = f"accepted (v{payload['version']} at {payload['acceptedAt']})" if payload["accepted"] else "not accepted yet"
                print(f"Terms: {state}")
                print(f"Anonymous crash collection: {payload['crashCollectionEnabled']}")
                print(f"Auto-send crash reports:    {payload['autoSubmitCrashReports']}")
            return 0
        if args.terms_cmd == "accept":
            enabled = not bool(getattr(args, "disable_crashes", False))
            updated = accept_terms(paths, crash_collection_enabled=enabled, auto_submit_enabled=enabled)
            payload = {
                "ok": True,
                "termsAccepted": bool(updated.get("termsAccepted", False)),
                "termsAcceptedAt": str(updated.get("termsAcceptedAt") or ""),
                "termsVersion": str(updated.get("termsVersion") or TERMS_VERSION),
                "crashCollectionEnabled": bool(updated.get("crashCollectionEnabled", True)),
                "autoSubmitCrashReports": bool(updated.get("autoSubmitCrashReports", True)),
            }
            if args.json:
                print(json.dumps(payload, indent=2))
            else:
                print(
                    f"Terms & Conditions v{payload['termsVersion']} accepted "
                    f"(anonymous crash reporting: {'enabled' if enabled else 'disabled'})."
                )
            return 0

    if cmd == "update":
        from .updater import apply_update_detached, check_for_update, record_current_install

        if args.record_current:
            st = record_current_install(paths, channel=args.channel or "main")
            print(json.dumps(st, indent=2) if args.json else f"Recorded update channel '{st['channel']}' (version={st['installedVersion']}).")
            return 0
        info = check_for_update(paths, channel=args.channel, force=True)
        if args.check:
            if args.json:
                print(json.dumps(info, indent=2))
            else:
                st_lbl = info.get("status")
                target = info.get("latestVersion") or (info.get("latestCommit") or "")[:7] or "unknown"
                cur = info.get("currentVersion")
                print(f"Update status: {st_lbl} (current={cur}, channel={info.get('channel')}, target={target})")
                if info.get("error"):
                    print(f"Note: {info['error']}", file=sys.stderr)
            return 0 if info.get("ok") else 1
        if info.get("isEditable"):
            msg = "Editable source checkout detected — update via git pull."
            print(json.dumps({**info, "started": False, "message": msg}, indent=2) if args.json else msg)
            return 0
        if not info.get("ok"):
            print(json.dumps(info, indent=2) if args.json else f"Update check failed: {info.get('error')}", file=sys.stderr if not args.json else sys.stdout)
            return 1
        if not info.get("updateAvailable") and not args.force:
            msg = f"Hell'sGate is up to date ({info.get('currentVersion')}, channel={info.get('channel')})."
            print(json.dumps({**info, "started": False, "message": msg}, indent=2) if args.json else msg)
            return 0
        settings = load_settings(paths)
        res = apply_update_detached(
            paths,
            info,
            host=str(settings.get("host") or "127.0.0.1"),
            port=int(settings.get("port") or 8765),
        )
        if args.json:
            print(json.dumps(res, indent=2))
        elif res.get("started"):
            print(f"Update started in background (log: {res.get('logPath')}). Hell'sGate will restart automatically when finished.")
        else:
            print(f"Update status: {res.get('status')} {res.get('error') or ''}".strip())
        return 0 if res.get("ok") else 1

    if cmd == "serve":
        from .server import serve

        settings = load_settings(paths)
        host = getattr(args, "host", None) or str(settings["host"])
        port = int(getattr(args, "port", None) or settings["port"])
        if getattr(args, "open", False):
            url = f"http://{_client_host(host)}:{port}/"
            threading.Thread(
                target=_open_when_healthy,
                args=(host, port, url, _webapp_launch_kwargs(paths, settings)),
                daemon=True,
            ).start()
        serve(host=host, port=port, root=args.root)
        return 0

    if cmd == "toggle" or (cmd == "open" and getattr(args, "toggle", False)):
        settings = load_settings(paths)
        client_host, bind_port = _ensure_cli_daemon(args, settings)
        hash_part = f"#{args.tab.lstrip('#')}" if getattr(args, "tab", "") else ""
        url = f"http://{client_host}:{bind_port}/{hash_part}"
        result = toggle_webapp(url, **_webapp_launch_kwargs(paths, settings))
        print(f"Toggled {url}: {result}")
        return 0

    if cmd == "open":
        settings = load_settings(paths)
        client_host, bind_port = _ensure_cli_daemon(args, settings)
        if getattr(args, "startup", False) and not bool(settings.get("windowsOpenOnLogon", True)):
            print(f"Server ready at http://{client_host}:{bind_port}/ (auto-open disabled on logon).")
            return 0
        hash_part = f"#{args.tab.lstrip('#')}" if args.tab else ""
        url = f"http://{client_host}:{bind_port}/{hash_part}"
        if _is_windows() or getattr(args, "startup", False):
            launcher = toggle_webapp(url, **_webapp_launch_kwargs(paths, settings), minimize_if_active=False)
        else:
            launcher = open_webapp(url, **_webapp_launch_kwargs(paths, settings))
        print(f"Opened {url} via {launcher}")
        return 0

    from .server import HellGateApp

    app = HellGateApp(paths=paths)

    if cmd == "doctor":
        return _cmd_doctor(app, as_json=bool(args.json))

    if cmd == "install-service":
        try:
            print(
                install_service(
                    host=args.host,
                    port=args.port,
                    hotkey=args.hotkey,
                    open_on_logon=(False if args.no_open_on_logon else None),
                    desktop_shortcut=not bool(args.no_desktop_shortcut),
                )
            )
            return 0
        except ValueError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 2

    if cmd == "uninstall-service":
        print(uninstall_service())
        return 0

    if cmd in ("migrate", "migrate-gate-studio"):
        obs = Path(args.obsidian_root).expanduser() if args.obsidian_root else None
        rep = migrate_gate_studio(paths, app.db, app.workspaces, app.keys, obsidian_root=obs)
        print(json.dumps(rep, indent=2))
        return 0

    if cmd == "key":
        if args.key_cmd == "list":
            for k in app.keys.list_keys():
                print(f"{k['id']:<20} {k['provider']:<18} {k['maskedPreview']:<12} enabled={k['enabled']}")
            return 0
        if args.key_cmd == "add":
            secret = getpass.getpass("Enter API Secret Key: ").strip()
            saved = app.keys.save_key(
                label=args.label,
                provider=args.provider,
                secret=secret,
                base_url=args.base_url,
                default_model=args.model,
            )
            print(f"Saved key '{saved['id']}' ({saved['maskedPreview']})")
            return 0
        if args.key_cmd == "delete":
            app.keys.delete_key(args.key_id)
            print(f"Deleted key '{args.key_id}'")
            return 0

    if cmd == "study" and args.study_cmd == "list":
        for pw in app.study.list_pathways(include_topics=True):
            print(f"{pw['id']:<24} {pw['coveragePct']:>3}%  ({pw['completedTopics']}/{pw['totalTopics']})  {pw['title']}")
        return 0

    if cmd == "agent":
        if args.agent_cmd == "list":
            for p in app.platforms.list_platforms():
                st = "connected" if p["connected"] else "disconnected"
                av = p["resolvedPath"] or "missing"
                print(f"{p['id']:<12} {st:<13} {len(p['profiles'])} profile(s)   binary={av}")
            return 0
        if args.agent_cmd == "connect":
            p = app.platforms.toggle_platform(args.platform_id, True)
            print(f"Connected {p['id']}")
            return 0
        if args.agent_cmd == "disconnect":
            p = app.platforms.toggle_platform(args.platform_id, False)
            print(f"Disconnected {p['id']}")
            return 0
        if args.agent_cmd == "run":
            res = app.platforms.launch_terminal_session(args.platform_id, account_name=args.account)
            print(json.dumps(res))
            return 0
        if args.agent_cmd == "auth":
            return app.platforms.run_account_auth_blocking(
                args.platform_id,
                args.account,
                no_browser=bool(args.no_browser),
                interactive_pause=True,
            )
        if args.agent_cmd == "add":
            if args.no_login:
                prof = app.platforms.create_profile(
                    platform_id=args.platform_id,
                    name=args.account,
                    account_email=args.email,
                )
                print(json.dumps(prof, indent=2))
                return 0
            return app.platforms.run_account_auth_blocking(
                args.platform_id,
                args.account,
                no_browser=bool(args.no_browser),
                interactive_pause=False,
            )
        if args.agent_cmd == "import":
            prof = app.platforms.import_current_account(args.platform_id, args.account)
            print(json.dumps(prof, indent=2))
            return 0
        if args.agent_cmd == "remove":
            app.platforms.delete_profile(args.platform_id, args.account)
            print(f"Removed {args.account} from {args.platform_id}")
            return 0
        if args.agent_cmd == "share-history":
            if args.enable or args.disable:
                res = app.platforms.toggle_shared_history(bool(args.enable and not args.disable))
                print(json.dumps(res, indent=2) if args.json else f"Shared conversation history: {res['enabled']}")
                return 0
            st = app.platforms.agy_manager_status(include_doctor=False)
            payload = {"setting": load_settings(app.paths).get("shareAgentHistory", False), "agy": st.get("sharedHistory", {})}
            print(json.dumps(payload, indent=2))
            return 0

    if cmd == "cmd":
        res = app.commands.list_commands(
            query=args.query,
            category=args.cat,
            os_filter=args.os_filter,
            plugin_commands=app.plugins.collect_contributed_commands(),
        )
        if args.json:
            print(json.dumps(res, indent=2))
            return 0
        if getattr(args, "pkg", ""):
            qpk = str(args.pkg).strip().lower()
            all_pkgs = res.get("packages", [])
            match = (
                next(
                    (
                        pk
                        for pk in all_pkgs
                        if pk["id"].lower() in (qpk, f"pkg-{qpk}") or pk["name"].lower() == qpk
                    ),
                    None,
                )
                or next(
                    (pk for pk in all_pkgs if qpk in [b.lower() for b in pk.get("binaries", [])]),
                    None,
                )
                or next(
                    (
                        pk
                        for pk in all_pkgs
                        if qpk in pk["id"].lower()
                        or qpk in pk["name"].lower()
                        or any(qpk in b.lower() for b in pk.get("binaries", []))
                    ),
                    None,
                )
            )
            if not match:
                print(f"Package '{args.pkg}' not found. Run 'hellsgate cmd --packages' to list available suites.", file=sys.stderr)
                return 1
            bin_note = f" [{match['detectedBinary']}]" if match.get("detectedBinary") else ""
            print(f"{match['name']} [{match['category']}] ({'installed' + bin_note if match['installed'] else 'not detected'})")
            print(f"{match['summary']}")
            if match.get("hostInstallCmd"):
                print(f"Host install ({res.get('hostOs', 'linux')}): {match['hostInstallCmd']}")
            ic = match.get("installCommands") or {}
            ic_parts = [f"{k}: {v}" for k, v in ic.items() if v]
            if ic_parts:
                print(f"Install commands: {' | '.join(ic_parts)}")
            if match["configPaths"]:
                print(f"Config paths: {', '.join(match['configPaths'])}")
            print()
            for st in match["stages"]:
                print(f"== {st['stage']} ==")
                for item in st["items"]:
                    print(f"  [{item['risk']}] {item['label']}")
                    print(f"    $ {item['cmd']}")
                print()
            for tip in match["tips"]:
                print(f"Tip: {tip}")
            return 0
        if getattr(args, "packages", False):
            pkgs = res.get("packages", [])
            print(f"Matched {len(pkgs)}/{res.get('totalPackages', len(pkgs))} package playbook(s):\n")
            for pk in pkgs:
                st_str = "installed" if pk["installed"] else "not detected"
                print(f"{pk['id']:<24} {pk['name']:<38} [{st_str:<12}] ({pk['commandCount']:>2} cmds) | {pk['category']}")
            return 0
        active_os = str(res.get("osFilter") or (res["hostOs"] if args.os_filter == "auto" else args.os_filter))
        os_labels = [
            ("linux", "Linux"),
            ("macos", "macOS"),
            ("windowsPs", "Win PS"),
            ("windowsCmd", "Win CMD"),
        ]
        print(f"Matched {res['matched']}/{res['total']} command(s) (os={active_os}, host={res['hostOs']}):\n")
        for it in res["commands"][:25]:
            print(f"[{it['category']}] {it['title']} ({it['risk']})")
            for key, lbl in os_labels:
                if active_os != "all" and key != active_os:
                    continue
                val = str(it.get(key) or "").strip()
                if val and (active_os == "all" or _has_real_cmd(val)):
                    print(f"  {lbl + ':':<11} {val}")
            print()
        return 0

    if cmd == "skills":
        if args.skills_cmd == "list":
            rep = list_bundled_skills()
            if args.json:
                print(json.dumps(rep, indent=2))
                return 0
            print(f"Bundled skills source: {rep['sourceDir']}\n")
            for sk in rep["skills"]:
                tgts = ", ".join(sk["installedTargets"]) or "not installed yet"
                print(f"{sk['id']:<24} {sk['sizeKb']:>4} KB   targets={tgts}")
            return 0
        if args.skills_cmd == "install":
            res = install_bundled_skills(target=args.target, force=bool(args.force))
            if args.json:
                print(json.dumps(res, indent=2))
                return 0
            print(f"Installed/updated {res['installed']} skill deployment(s) across {len(res['targets'])} target(s):")
            for t in res["targets"]:
                print(f"  - {t['id']}: {t['path']}")
            return 0

    if cmd == "plugin":
        if args.plugin_cmd == "list":
            print(f"Plugins directory: {app.paths.plugins_dir}")
            for pl in app.plugins.list_plugins():
                print(f"{pl['id']:<28} {pl['trustStatus']:<10} enabled={pl['enabled']} perms={','.join(pl['permissions'])}")
            return 0
        if args.plugin_cmd == "store":
            cat = app.plugins.list_store_catalog(refresh=bool(args.refresh), registry_url=str(load_settings(app.paths).get("pluginRegistryUrl") or ""))
            if args.json:
                print(json.dumps(cat, indent=2))
                return 0
            print(f"{cat['registryName']} ({len(cat['items'])} plugins)")
            if cat.get("warning"):
                print(f"Note: {cat['warning']}")
            for it in cat["items"]:
                st = f"installed:{it['trustStatus']}" if it["installed"] else ("bundled" if it["bundled"] else "remote")
                print(f"  {it['id']:<24} v{it['version']:<7} [{st}]  {it['name']} — {it['description']}")
            return 0
        if args.plugin_cmd == "install":
            reg_u = str(load_settings(app.paths).get("pluginRegistryUrl") or "")
            pl = app.plugins.install_plugin_from_source(args.source, subdir=args.subdir, overwrite=bool(args.force), registry_url=reg_u)
            if args.json:
                print(json.dumps(pl, indent=2))
                return 0
            print(f"Installed '{pl['id']}' v{pl['version']} (status={pl['trustStatus']}, sha256={pl['currentHash'][:16]})")
            print(f"Review permissions ({', '.join(pl['permissions']) or 'none'}), then run: hellsgate plugin enable {pl['id']}")
            return 0
        if args.plugin_cmd == "remove":
            app.plugins.remove_plugin(args.plugin_id)
            print(f"Removed plugin '{args.plugin_id}'")
            return 0
        if args.plugin_cmd == "init":
            created = scaffold_plugin(Path(args.dir), args.plugin_id, name=args.name)
            print(f"Scaffolded Hell'sGate plugin starter at: {created}")
            return 0
        if args.plugin_cmd == "validate":
            rep = validate_plugin_dir(Path(args.path), run_probe=not args.no_probe)
            if args.json:
                print(json.dumps(rep, indent=2))
            else:
                print(f"Valid: {rep['ok']} · Digest: {rep['digest']}")
                for w in rep["warnings"]:
                    print(f"  WARN: {w}")
                for e in rep["errors"]:
                    print(f"  ERROR: {e}")
            return 0 if rep["ok"] else 1
        if args.plugin_cmd == "enable":
            pl = app.plugins.set_plugin_enabled(args.plugin_id, True)
            print(f"Enabled '{pl['id']}' (hash={pl['approvedHash'][:16]})")
            return 0
        if args.plugin_cmd == "disable":
            pl = app.plugins.set_plugin_enabled(args.plugin_id, False)
            print(f"Disabled '{pl['id']}'")
            return 0

    if cmd == "report":
        if args.report_cmd == "list":
            crashes = app.crashes.list_crashes()
            if not crashes:
                print("No local crash reports recorded.")
            for c in crashes:
                st = c.get("submitStatus", "local")
                url = f" -> {c['issueUrl']}" if c.get("issueUrl") else ""
                print(f"{c['id']}  [{st}]  {c['createdAt']}  {c['source']}  {c['errorType']}: {c['message']}{url}")
            return 0
        if args.report_cmd == "clear":
            print(f"Cleared {app.crashes.clear_crashes()} local crash report(s).")
            return 0
        if args.report_cmd == "preview":
            bundle = app.crashes.build_feedback_bundle(
                kind=args.kind,
                title=args.title,
                crash_id=args.crash_id,
                include_diagnostics=True,
                installed_cli_ids=app.installed_cli_ids(),
            )
            print(f"GitHub URL: {bundle['githubUrl']}\n\n{bundle['body']}")
            return 0
        if args.report_cmd == "submit":
            res = app.crashes.retry_pending_crashes(
                installed_cli_ids=app.installed_cli_ids(),
                crash_id=args.crash_id,
                force=bool(args.force),
            )
            print(json.dumps(res, indent=2))
            return 0

    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())

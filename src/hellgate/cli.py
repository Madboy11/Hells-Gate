"""Hell'sGate CLI entry point for Windows, macOS, and Linux."""
from __future__ import annotations

import argparse
import getpass
import json
import platform
import sys

from . import __version__
from .config import load_settings, resolve_paths
from .migrate import migrate_gate_studio
from .service import install_service, uninstall_service
from .terminal import detect_terminal
from .webapp import find_chromium_browser, open_webapp, toggle_webapp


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
    ]
    payload = {"ok": True, "checks": checks}
    if as_json:
        print(json.dumps(payload, indent=2))
    else:
        for c in checks:
            print(f"{'ok ' if c['ok'] else 'warn'} {c['name']:<20} {c['detail']}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="hellgate", description="Hell'sGate — Personal Command, Study Pathway & Multi-Agent Studio")
    p.add_argument("--root", default=None, help="Override storage root directory")
    sub = p.add_subparsers(dest="cmd")

    s_serve = sub.add_parser("serve", help="Start the Hell'sGate web server")
    s_serve.add_argument("--host", default=None, help="Bind address (default 127.0.0.1)")
    s_serve.add_argument("--port", type=int, default=None, help="Bind port (default 8765)")
    s_serve.add_argument("--open", action="store_true", help="Open webapp window after starting")

    s_open = sub.add_parser("open", help="Open Hell'sGate in standalone Chromium/Brave/Edge webapp mode")
    s_open.add_argument("--tab", default="", help="Initial tab hash (e.g. study, agents, overview)")
    s_open.add_argument("--toggle", action="store_true", help="Minimize if currently open, else reopen/focus")

    s_tog = sub.add_parser("toggle", help="Toggle Hell'sGate webapp window (minimize when open, reopen on repeat press)")
    s_tog.add_argument("--tab", default="", help="Initial tab hash if launching for the first time")

    s_doc = sub.add_parser("doctor", help="Inspect OS paths, installed CLIs, browser, terminal, and DB")
    s_doc.add_argument("--json", action="store_true")

    s_inst = sub.add_parser("install-service", help="Install OS user background service")
    s_inst.add_argument("--host", default="127.0.0.1")
    s_inst.add_argument("--port", type=int, default=8765)

    sub.add_parser("uninstall-service", help="Remove OS user background service")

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

    return p


def _client_host(bind_host: str) -> str:
    return "127.0.0.1" if bind_host in ("0.0.0.0", "::", "") else bind_host


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    paths = resolve_paths(args.root)
    cmd = args.cmd or "serve"

    if cmd == "serve":
        from .server import serve

        settings = load_settings(paths)
        host = args.host or str(settings["host"])
        port = int(args.port or settings["port"])
        if getattr(args, "open", False):
            open_webapp(f"http://{_client_host(host)}:{port}/", profile_directory=str(settings.get("browserProfile") or ""))
        serve(host=host, port=port, root=args.root)
        return 0

    if cmd == "toggle" or (cmd == "open" and getattr(args, "toggle", False)):
        settings = load_settings(paths)
        hash_part = f"#{args.tab.lstrip('#')}" if getattr(args, "tab", "") else ""
        url = f"http://{_client_host(str(settings['host']))}:{settings['port']}/{hash_part}"
        result = toggle_webapp(url, profile_directory=str(settings.get("browserProfile") or ""))
        print(f"Toggled {url}: {result}")
        return 0

    if cmd == "open":
        settings = load_settings(paths)
        hash_part = f"#{args.tab.lstrip('#')}" if args.tab else ""
        url = f"http://{_client_host(str(settings['host']))}:{settings['port']}/{hash_part}"
        launcher = open_webapp(url, profile_directory=str(settings.get("browserProfile") or ""))
        print(f"Opened {url} via {launcher}")
        return 0

    from .server import HellGateApp

    app = HellGateApp(paths=paths)

    if cmd == "doctor":
        return _cmd_doctor(app, as_json=bool(args.json))

    if cmd == "install-service":
        print(install_service(host=args.host, port=args.port))
        return 0

    if cmd == "uninstall-service":
        print(uninstall_service())
        return 0

    if cmd in ("migrate", "migrate-gate-studio"):
        from pathlib import Path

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

    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())

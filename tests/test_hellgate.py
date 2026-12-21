"""Comprehensive unit and HTTP integration tests for HellGate."""
from __future__ import annotations

import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import tomllib
import unittest
import urllib.error
import urllib.parse
import urllib.request
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest import mock

os.environ.setdefault("HELLGATE_DISABLE_AUTO_CRASH_SUBMIT", "1")

from hellgate import cli
from hellgate.config import resolve_paths, save_settings
from hellgate.migrate import migrate_gate_studio
from hellgate.server import HellGateApp, HellGateRequestHandler


class HellGateTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = unittest.util.safe_repr  # no-op reference check

        self.td = tempfile.TemporaryDirectory()
        self.root = (Path(self.td.name) / "hg-root").resolve()
        self.paths = resolve_paths(self.root)
        self.app = HellGateApp(paths=self.paths, allow_os_keyring=False)

    def tearDown(self) -> None:
        self.td.cleanup()

    def test_clean_initial_seed_and_legacy_migration(self) -> None:
        self.assertEqual(self.app.study.list_pathways(), [])

        legacy = self.paths.legacy_gate_studio_state
        self.assertEqual(legacy.resolve(), (self.root / "legacy-gate-studio").resolve())
        legacy.mkdir(parents=True, exist_ok=True)
        (legacy / "syllabus-progress.json").write_text(
            json.dumps({"completed": {"02-Engineering-Mathematics::Bayes' theorem": True}}),
            encoding="utf-8",
        )
        (legacy / "schedule-store.json").write_text(
            json.dumps({"version": 1, "schedules": {}, "todos": [{"id": "t1", "title": "Test", "completed": False}], "habits": [], "habitLogs": {}}),
            encoding="utf-8",
        )
        obs = Path(self.td.name) / "Obsidian Vault"
        for v in ("Study", "Projects", "Personal", "Lampitex", "Agent-Memory"):
            (obs / v).mkdir(parents=True, exist_ok=True)
        env_file = Path(self.td.name) / "ingest.env"
        env_file.write_text("GEMINI_API_KEY=AIzaTestSecret987654\n", encoding="utf-8")
        from hellgate.config import save_settings

        save_settings(self.paths, {"legacyIngestEnv": str(env_file)})
        rep = migrate_gate_studio(self.paths, self.app.db, self.app.workspaces, self.app.keys, obsidian_root=obs)
        self.assertEqual(rep["importedTopics"], 0)
        self.assertTrue(rep["scheduleCopied"])
        self.assertEqual(len(rep["registeredVaults"]), 5)
        self.assertTrue(rep["importedIngestKey"])

        # Legacy pathway progress imports cleanly if an existing pathway row matches legacy_key
        saved_custom = self.app.study.save_pathway(
            {
                "title": "GATE CS 2027",
                "category": "exam",
                "units": [
                    {
                        "num": 1,
                        "title": "Engineering Mathematics",
                        "folder": "02-Engineering-Mathematics",
                        "topics": [{"title": "Bayes' theorem"}],
                    }
                ],
            }
        )
        with self.app.db.connect() as conn:
            conn.execute(
                "UPDATE pathway_topics SET legacy_key = '02-Engineering-Mathematics::Bayes'' theorem' WHERE pathway_id = ?",
                (saved_custom["id"],),
            )
        rep2 = migrate_gate_studio(self.paths, self.app.db, self.app.workspaces, self.app.keys, obsidian_root=obs)
        self.assertEqual(rep2["importedTopics"], 1)
        gate_after = self.app.study.get_pathway(saved_custom["id"])
        self.assertEqual(gate_after["completedTopics"], 1)
        self.app.study.delete_pathway(saved_custom["id"])
        self.assertEqual(self.app.study.list_pathways(), [])
        keys = self.app.keys.list_keys()
        self.assertEqual(keys[0]["maskedPreview"], "AIz...7654")

    def test_external_keys_masking_and_task_routing(self) -> None:
        saved = self.app.keys.save_key(
            label="Personal OpenAI",
            provider="openai",
            secret="sk-proj-verysecret1234abcd",
            default_model="gpt-4o-mini",
        )
        self.assertEqual(saved["maskedPreview"], "sk-...abcd")
        self.assertNotIn("verysecret1234", json.dumps(self.app.keys.list_keys()))
        self.assertEqual(self.app.secrets.get_secret(saved["id"]), "sk-proj-verysecret1234abcd")
        if os.name != "nt":
            self.assertEqual(self.paths.secrets_path.stat().st_mode & 0o777, 0o600)

        with self.assertRaises(ValueError):
            self.app.keys.save_key(label="Bad", provider="openai-compatible", secret="x", base_url="ftp://bad.host")

        route = self.app.keys.set_route(
            task_key="pathway_builder",
            target_type="key",
            target_id=saved["id"],
            model="gpt-4o",
        )
        self.assertEqual(route["targetType"], "key")

        sample_json = json.dumps(
            {
                "title": "Distributed Systems",
                "description": "Core consensus & storage",
                "units": [
                    {
                        "num": 1,
                        "title": "Consensus",
                        "topics": [{"title": "Raft", "details": "Leader election & log replication"}],
                    }
                ],
            }
        )
        with mock.patch.object(self.app.keys, "call_llm", return_value=f"```json\n{sample_json}\n```") as m_call:
            draft = self.app.study.generate_structured_draft(
                title="Distributed Systems",
                raw_input="Unit 1: Consensus - Raft",
                mode="ai",
            )
        m_call.assert_called_once()
        self.assertEqual(draft["sourceEngine"], f"key:{saved['id']}")
        self.assertEqual(draft["units"][0]["topics"][0]["title"], "Raft")

        saved_pw = self.app.study.save_pathway(draft, workspace_root=self.paths.default_notes_dir)
        self.assertTrue((self.paths.default_notes_dir / "pathways" / f"{saved_pw['slug']}.md").is_file())

        # Deleting a key cleanly clears dependent task routes
        self.app.keys.delete_key(saved["id"])
        self.assertEqual(self.app.keys.list_keys(), [])
        self.assertEqual(self.app.keys.get_route("pathway_builder")["targetType"], "agent")

    def test_platform_connect_disconnect_and_multi_account_env(self) -> None:
        # Uninstalled binary cannot report connected or be toggled connected
        with mock.patch.object(self.app.platforms, "find_binary", return_value=""):
            plat_uninstalled = self.app.platforms.get_platform("claude")
            self.assertFalse(plat_uninstalled["installed"])
            self.assertFalse(plat_uninstalled["connected"])
            with self.assertRaises(ValueError):
                self.app.platforms.toggle_platform("claude", True)
            with self.assertRaises(RuntimeError):
                self.app.platforms.build_exec_spec("claude", mode="headless", prompt="hello")

        with self.assertRaises(ValueError):
            self.app.platforms.create_profile(platform_id="claude", name="..")

        # Reject nonexistent custom binary path; accept real existing file
        with self.assertRaises(ValueError):
            self.app.platforms.update_binary_path("claude", str(self.root / "missing-claude-bin"))
        fake_claude = self.root / "fake-claude"
        fake_claude.write_text("#!/bin/sh\necho ok\n", encoding="utf-8")
        plat_configured = self.app.platforms.update_binary_path("claude", str(fake_claude))
        self.assertTrue(plat_configured["installed"])
        self.assertTrue(plat_configured["connected"])

        self.app.platforms.toggle_platform("claude", False)
        with self.assertRaises(RuntimeError):
            self.app.platforms.build_exec_spec("claude", mode="headless", prompt="hello")

        self.app.platforms.toggle_platform("claude", True)
        prof = self.app.platforms.create_profile(
            platform_id="claude",
            name="work",
            account_email="work@example.com",
            is_default=True,
        )
        self.assertEqual(prof["name"], "work")
        argv, env = self.app.platforms.build_exec_spec(
            "claude",
            mode="headless",
            prompt="structure syllabus",
        )
        self.assertEqual(argv, [str(fake_claude), "-p", "structure syllabus"])
        self.assertEqual(env["CLAUDE_CONFIG_DIR"], str(self.paths.profiles_dir / "claude" / "work" / ".claude"))

        # Verify agy headless uses `run <acct> -- -p <prompt>` cleanly
        with mock.patch.object(self.app.platforms, "agy_manager_bin", return_value="/fake/agy-cli-manager"), \
             mock.patch.object(
                 self.app.platforms,
                 "list_platforms",
                 return_value=[
                     {
                         "id": "agy",
                         "label": "AGY",
                         "installed": True,
                         "available": True,
                         "connected": True,
                         "resolvedPath": "/fake/agy",
                         "binaryName": "agy",
                         "config": {},
                         "profiles": [{"name": "deepo", "source": "agy-cli-manager"}],
                     }
                 ],
             ):
            agy_argv, _ = self.app.platforms.build_exec_spec("agy", account_name="deepo", mode="headless", prompt="hello")
            self.assertEqual(agy_argv, ["/fake/agy-cli-manager", "run", "deepo", "--", "-p", "hello"])

        # Custom CLI platform lifecycle + validation
        with self.assertRaises(ValueError):
            self.app.platforms.add_or_update_custom_platform(
                platform_id="bad", label="Bad", binary_name="bad", interactive_args="not-a-list"  # type: ignore[arg-type]
            )
        with mock.patch.object(self.app.platforms, "find_binary", return_value=""):
            custom = self.app.platforms.add_or_update_custom_platform(
                platform_id="aider",
                label="Aider",
                binary_name="aider",
            )
            self.assertTrue(custom["isCustom"])
            self.assertFalse(custom["installed"])
            self.assertFalse(custom["connected"])
        self.app.platforms.delete_custom_platform("aider")

    def test_http_end_to_end_security_and_offline_pathway_drop(self) -> None:
        srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(HellGateRequestHandler, self.app))
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            base = f"http://127.0.0.1:{port}"

            def get_json(path: str):
                with urllib.request.urlopen(base + path, timeout=5) as r:
                    return r.status, json.loads(r.read().decode("utf-8"))

            def post_json(path: str, payload: dict):
                req = urllib.request.Request(
                    base + path,
                    data=json.dumps(payload).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=5) as r:
                    return r.status, json.loads(r.read().decode("utf-8"))

            # Static UI & gate boot script render
            with urllib.request.urlopen(base + "/", timeout=5) as r:
                html = r.read().decode("utf-8")
                self.assertIn("<title>Hell'sGate</title>", html)
                self.assertIn("Hell's", html)
                self.assertIn("/static/gate-boot.js", html)
            _, h_res = get_json("/api/health")
            self.assertEqual(h_res["app"], "Hell'sGate")
            for asset in (
                "gate-boot.js",
                "app.js",
                "styles.css",
                "favicon.svg",
                "fonts/ibm-plex-sans-latin.woff2",
                "fonts/newsreader-latin.woff2",
            ):
                with urllib.request.urlopen(base + "/static/" + asset, timeout=5) as r:
                    self.assertEqual(r.status, 200)

            # Create custom Study pathway via local parser over HTTP
            code, res = post_json(
                "/api/study/pathways/generate",
                {
                    "title": "Compiler Internals",
                    "category": "engineering",
                    "mode": "local",
                    "saveImmediately": True,
                    "rawInput": "# Unit 1: Frontend\n- Lexing & Scanning\n- LL and LR Parsing\n# Unit 2: Backend\n- SSA Form & Register Allocation",
                },
            )
            self.assertEqual(code, 200)
            pw = res["pathway"]
            self.assertEqual(pw["totalTopics"], 3)

            # Toggle topic progress
            tid = pw["units"][0]["topics"][0]["id"]
            post_json("/api/study/topic/toggle", {"id": tid, "done": True})
            st_code, state = get_json("/api/state")
            self.assertEqual(st_code, 200)
            self.assertIn("vaultCatalog", state)
            self.assertIsInstance(state["vaultCatalog"], list)
            found_pw = next(p for p in state["pathways"] if p["id"] == pw["id"])
            self.assertEqual(found_pw["completedTopics"], 1)

            # Store API key and verify HTTP state never exposes secret
            post_json(
                "/api/keys",
                {
                    "label": "Anthropic Backup",
                    "provider": "anthropic",
                    "secret": "sk-ant-topsecret9999",
                },
            )
            _, keys_res = get_json("/api/keys")
            self.assertNotIn("topsecret9999", json.dumps(keys_res))

            # Schedule / To-Do / Habit / Clip-YouTube compatibility routes over HTTP
            post_json("/api/todos", {"action": "add", "title": "Review Raft paper", "pinned": True})
            post_json("/api/habits", {"action": "add", "title": "Daily Systems Block", "targetDaysPerWeek": 6})
            post_json(
                "/api/schedule/task",
                {"action": "add", "day": "mon", "time": "09:00 - 10:00", "title": "Deep Study", "category": "study"},
            )
            _, sched = get_json("/api/schedule?day=mon")
            self.assertEqual(len(sched["todos"]), 1)
            self.assertEqual(len(sched["habits"]), 1)
            self.assertEqual(len(sched["scheduledTasks"]), 1)

            clip_code, clip_res = post_json(
                "/api/clip-youtube",
                {
                    "title": "Consensus Lecture",
                    "url": "https://youtu.be/dQw4w9WgXcQ",
                    "transcript": "**00:10** · Consensus intro",
                    "hasTranscript": True,
                },
            )
            self.assertEqual(clip_code, 200)
            self.assertTrue(Path(clip_res["path"]).is_file())

            # Security: CORS evil prefix rejection, text/plain CSRF block, static '.' traversal & .env block
            csrf_req = urllib.request.Request(
                base + "/api/platforms/toggle",
                data=b'{"platformId":"agy","connected":false}',
                headers={"Content-Type": "text/plain", "Origin": "http://localhost.evil.com"},
                method="POST",
            )
            with self.assertRaises(urllib.error.HTTPError) as c1:
                urllib.request.urlopen(csrf_req, timeout=5)
            self.assertEqual(c1.exception.code, 403)
            c1.exception.close()

            bad_ct_req = urllib.request.Request(
                base + "/api/platforms/toggle",
                data=b'{"platformId":"agy","connected":false}',
                headers={"Content-Type": "text/plain"},
                method="POST",
            )
            with self.assertRaises(urllib.error.HTTPError) as c2:
                urllib.request.urlopen(bad_ct_req, timeout=5)
            self.assertEqual(c2.exception.code, 415)
            c2.exception.close()

            null_int_req = urllib.request.Request(
                base + "/api/generate-pyq",
                data=json.dumps({"topics": "Bayes", "hard": None}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with self.assertRaises(urllib.error.HTTPError) as c3:
                urllib.request.urlopen(null_int_req, timeout=5)
            self.assertEqual(c3.exception.code, 400)
            c3.exception.close()

            with self.assertRaises(urllib.error.HTTPError) as c4:
                urllib.request.urlopen(base + "/static/.", timeout=5)
            self.assertEqual(c4.exception.code, 404)
            c4.exception.close()

            (self.paths.default_notes_dir / ".env").write_text("SECRET=1\n", encoding="utf-8")
            with self.assertRaises(urllib.error.HTTPError) as c5:
                urllib.request.urlopen(base + "/api/note?path=Local%20Notes%2F.env", timeout=5)
            self.assertEqual(c5.exception.code, 404)
            c5.exception.close()

            # Path traversal guard on /api/note
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(base + "/api/note?path=../../etc/passwd", timeout=5)
            self.assertEqual(ctx.exception.code, 404)
            ctx.exception.close()
        finally:
            srv.shutdown()
            srv.server_close()

    def test_cross_platform_paths_terminal_and_webapp_detection(self) -> None:
        from hellgate import config as hg_cfg
        from hellgate import terminal, webapp

        with mock.patch.dict(os.environ, {"APPDATA": r"C:\Users\u\AppData\Roaming", "LOCALAPPDATA": r"C:\Users\u\AppData\Local"}, clear=False), \
             mock.patch.object(hg_cfg, "_is_windows", return_value=True):
            cfg, data, cache = hg_cfg._platform_base_dirs(pure=True)
            self.assertIn("AppData", str(cfg))
            self.assertIn("HellGate", str(data))
            self.assertIn("Cache", str(cache))

        with mock.patch.object(hg_cfg, "_is_windows", return_value=False), \
             mock.patch.object(hg_cfg.sys, "platform", "darwin"):
            cfg_m, data_m, _ = hg_cfg._platform_base_dirs(pure=True)
            self.assertIn("Application Support/HellGate", str(cfg_m))
            self.assertIn("Application Support/HellGate", str(data_m))

        with mock.patch.object(terminal, "_is_windows", return_value=True), \
             mock.patch.object(terminal, "detect_terminal", return_value="/fake/win/powershell.exe"), \
             mock.patch.object(terminal.subprocess, "Popen") as m_popen:
            used_t = terminal.spawn_terminal(["claude", "-p", "$(calc.exe); evil"], title="Test", cwd=self.root)
            self.assertEqual(used_t, "powershell.exe")
            ps_cmd = m_popen.call_args[0][0]
            self.assertIn("-EncodedCommand", ps_cmd)
            self.assertNotIn("$(calc.exe)", " ".join(ps_cmd))

        with mock.patch.object(webapp, "find_chromium_browser", return_value="/fake/brave"), \
             mock.patch.object(webapp.subprocess, "Popen") as m_popen:
            used = webapp.open_webapp("http://127.0.0.1:8765/", profile_directory="Profile 1")
            self.assertEqual(used, "brave")
            cmd = m_popen.call_args[0][0]
            self.assertIn("--app=http://127.0.0.1:8765/", cmd)
            self.assertIn("--profile-directory=Profile 1", cmd)

        # Verify Hyprland single-instance toggle: minimize when open, reopen on repeat, debounce cold launch
        win_open = {
            "address": "0xabc1",
            "class": "brave-127.0.0.1__-Profile_1",
            "initialTitle": "127.0.0.1_/",
            "title": "Hell'sGate",
            "workspace": {"id": 3, "name": "3"},
            "focusHistoryID": 0,
        }
        win_term = {
            "address": "0xdef2",
            "class": "kitty",
            "title": "shell",
            "workspace": {"id": 3, "name": "3"},
            "focusHistoryID": 1,
        }
        dispatches: list[str] = []
        mon_special = ["special:hellsgate"]

        def fake_query(kind: str):
            if kind == "clients":
                return [win_open, win_term]
            if kind == "activeworkspace":
                return {"id": 3, "name": "3"}
            if kind == "monitors":
                return [{"focused": True, "specialWorkspace": {"name": mon_special[0]}}]
            return {}

        def fake_dispatch(expr: str) -> None:
            dispatches.append(expr)
            if 'toggle_special("hellsgate")' in expr:
                mon_special[0] = ""

        with mock.patch.object(webapp.sys, "platform", "linux"), \
             mock.patch.dict(os.environ, {"HYPRLAND_INSTANCE_SIGNATURE": "sig1"}, clear=False), \
             mock.patch.object(webapp.shutil, "which", return_value="/usr/bin/hyprctl"), \
             mock.patch.object(webapp, "_hypr_query", side_effect=fake_query), \
             mock.patch.object(webapp, "_hypr_dispatch", side_effect=fake_dispatch):
            res_min = webapp.toggle_webapp("http://127.0.0.1:8765/")
            self.assertEqual(res_min, "minimized")
            self.assertTrue(any('special:hellsgate' in d and '0xabc1' in d for d in dispatches))
            self.assertTrue(any('toggle_special("hellsgate")' in d for d in dispatches))
            self.assertTrue(any('0xdef2' in d for d in dispatches))

            dispatches.clear()
            win_open["workspace"] = {"id": -98, "name": "special:hellsgate"}
            res_reopen = webapp.toggle_webapp("http://127.0.0.1:8765/")
            self.assertEqual(res_reopen, "reopened")
            self.assertTrue(any('workspace = 3' in d and '0xabc1' in d for d in dispatches))
            self.assertTrue(any('hl.dsp.focus' in d and '0xabc1' in d for d in dispatches))

        # Cold launch debounces rapid double-presses when no window exists yet
        with mock.patch.object(webapp.sys, "platform", "linux"), \
             mock.patch.dict(os.environ, {"HYPRLAND_INSTANCE_SIGNATURE": "sig1"}, clear=False), \
             mock.patch.object(webapp.shutil, "which", return_value="/usr/bin/hyprctl"), \
             mock.patch.object(webapp, "_hypr_query", side_effect=lambda k: [] if k in ("clients", "monitors") else {"id": 1}), \
             mock.patch.object(webapp.tempfile, "gettempdir", return_value=str(self.root)), \
             mock.patch.object(webapp, "open_webapp", return_value="brave") as m_open:
            self.assertEqual(webapp.toggle_webapp("http://127.0.0.1:8765/", launch_cooldown=5.0), "launched:brave")
            self.assertEqual(webapp.toggle_webapp("http://127.0.0.1:8765/", launch_cooldown=5.0), "debounced")
            m_open.assert_called_once()

        with mock.patch.object(cli, "ensure_service_running", return_value={"ok": True, "status": "already-running", "method": "existing"}) as m_ens, \
             mock.patch.object(cli, "toggle_webapp", return_value="minimized") as m_tog, \
             mock.patch("sys.stdout"):
            self.assertEqual(cli.main(["--root", str(self.root), "toggle"]), 0)
            m_ens.assert_called_once()
            m_tog.assert_called_once()

        # Verify Linux scope isolation & interactive recovery wrapper keep profile env off host GUI
        with mock.patch.dict(os.environ, {"HOME": "/home/testuser", "XDG_RUNTIME_DIR": "/run/user/1000"}, clear=False), \
             mock.patch.object(terminal.sys, "platform", "linux"), \
             mock.patch.object(terminal, "_is_windows", return_value=False), \
             mock.patch.object(terminal, "detect_terminal", return_value="/usr/bin/kitty"), \
             mock.patch.object(terminal.shutil, "which", return_value="/usr/bin/systemd-run"), \
             mock.patch.object(terminal.subprocess, "run", return_value=mock.Mock(returncode=1, stdout="")), \
             mock.patch.object(terminal.Path, "exists", return_value=True), \
             mock.patch.object(terminal.subprocess, "Popen") as m_popen:
            prof_env = dict(os.environ)
            prof_env["HOME"] = "/tmp/isolated-claude"
            prof_env["CLAUDE_CONFIG_DIR"] = "/tmp/isolated-claude/.claude"
            used_linux = terminal.spawn_terminal(["claude"], title="Test Claude", cwd=self.root, env=prof_env)
            self.assertEqual(used_linux, "kitty")
            launched_cmd = m_popen.call_args[0][0]
            launched_env = m_popen.call_args.kwargs["env"]
            self.assertEqual(launched_cmd[:5], ["/usr/bin/systemd-run", "--user", "--scope", "--quiet", "--collect"])
            self.assertEqual(launched_env.get("HOME"), "/home/testuser")
            sh_idx = launched_cmd.index("/bin/sh")
            self.assertIn("/tmp/isolated-claude/.claude", launched_cmd[sh_idx + 2])
            self.assertIn("relaunch", launched_cmd[sh_idx + 2])

        # Verify systemd service unit uses KillMode=process so restarts never kill launched terminals
        from hellgate import service as hg_service

        with tempfile.TemporaryDirectory() as td_unit:
            fake_unit = Path(td_unit) / "hellgate.service"
            with mock.patch.object(hg_service.sys, "platform", "linux"), \
                 mock.patch.object(hg_service, "linux_unit_path", return_value=fake_unit), \
                 mock.patch.object(hg_service.shutil, "which", return_value=None):
                hg_service.install_service(host="127.0.0.1", port=8765)
            unit_txt = fake_unit.read_text(encoding="utf-8")
            self.assertIn("KillMode=process", unit_txt)
            self.assertIn("Hell'sGate", unit_txt)

    def test_duplicate_folder_pathway_save_and_cli_commands(self) -> None:
        saved = self.app.study.save_pathway(
            {
                "title": "Edge Units",
                "units": [
                    {"num": 1, "title": "Intro", "folder": "same", "topics": ["T1"]},
                    {"num": 2, "title": "Next", "folder": "same", "topics": ["T2"]},
                ],
            }
        )
        self.assertEqual(len(saved["units"]), 2)
        with mock.patch("sys.stdout"):
            rc = cli.main(["--root", str(self.root), "doctor", "--json"])
            self.assertEqual(rc, 0)
            self.assertEqual(cli.main(["--root", str(self.root), "study", "list"]), 0)
            self.assertEqual(cli.main(["--root", str(self.root), "key", "list"]), 0)
        self.assertEqual(cli.main(["--root", str(self.root), "agent", "disconnect", "codex"]), 0)
        self.assertFalse(self.app.platforms.get_platform("codex")["connected"])

    def test_vault_catalog_hierarchy_and_canvas_indexing(self) -> None:
        ws = self.app.workspaces.get_default_workspace()
        ws_root = Path(ws["rootPath"])
        (ws_root / "notes").mkdir(parents=True, exist_ok=True)
        (ws_root / "whiteboards").mkdir(parents=True, exist_ok=True)
        (ws_root / "notes" / "draft-guide.md").write_text("---\nstatus: draft-by-gemini\n---\n# Draft\n", encoding="utf-8")
        (ws_root / "whiteboards" / "Arch.canvas").write_text('{"nodes":[],"edges":[]}', encoding="utf-8")
        (ws_root / "whiteboards" / "Sketch.excalidraw.md").write_text("## Drawing\n```compressed-json\n{}\n```", encoding="utf-8")

        cat = self.app.workspaces.scan_catalog()
        self.assertIn("vaultCatalog", cat)
        entry = next(v for v in cat["vaultCatalog"] if v["id"] == ws["id"])
        by_rel = {f["relPath"]: f for f in entry["files"]}
        self.assertIn("notes/draft-guide.md", by_rel)
        self.assertTrue(by_rel["notes/draft-guide.md"]["isDraft"])
        self.assertEqual(by_rel["notes/draft-guide.md"]["folder"], "notes")
        self.assertEqual(by_rel["notes/draft-guide.md"]["ext"], "md")
        self.assertEqual(by_rel["whiteboards/Arch.canvas"]["ext"], "canvas")
        self.assertEqual(by_rel["whiteboards/Sketch.excalidraw.md"]["ext"], "excalidraw")

    def test_launch_directory_picker_and_vault_graph(self) -> None:
        ws = self.app.workspaces.get_default_workspace()
        ws_root = Path(ws["rootPath"])
        (ws_root / "notes").mkdir(parents=True, exist_ok=True)
        (ws_root / "whiteboards").mkdir(parents=True, exist_ok=True)
        (ws_root / "notes" / "alpha.md").write_text("# Alpha\nLinks to [[beta]]\n", encoding="utf-8")
        (ws_root / "notes" / "beta.md").write_text("# Beta\n", encoding="utf-8")
        (ws_root / "whiteboards" / "Flow.canvas").write_text(
            json.dumps({"nodes": [{"id": "n1", "type": "file", "file": "notes/alpha.md"}], "edges": []}),
            encoding="utf-8",
        )
        proj_dir = self.root / "SampleProject"
        (proj_dir / "backend").mkdir(parents=True, exist_ok=True)
        self.app.platforms.record_session_launch("agy", "om", str(proj_dir), "AGY Sample")

        srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(HellGateRequestHandler, self.app))
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            base = f"http://127.0.0.1:{port}"
            with urllib.request.urlopen(base + "/api/fs/dirs?path=" + urllib.parse.quote(str(self.root)), timeout=5) as r:
                fs_res = json.loads(r.read().decode("utf-8"))
            self.assertEqual(Path(fs_res["path"]).resolve(), self.root.resolve())
            self.assertIn("SampleProject", [d["name"] for d in fs_res["dirs"]])

            req = urllib.request.Request(
                base + "/api/settings",
                data=json.dumps({
                    "launchCwd": str(proj_dir),
                    "dismissedGuides": ["overview", "invalid-tab"],
                    "askLaunchDirOnEveryLaunch": False,
                    "gateIntroEnabled": False,
                    "obsidianMode": True,
                    "rememberLastTab": False,
                    "shareAgentHistory": True,
                }).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=5) as r:
                set_res = json.loads(r.read().decode("utf-8"))
            self.assertEqual(set_res["settings"]["launchCwd"], str(proj_dir.resolve()))
            self.assertEqual(set_res["settings"]["dismissedGuides"], ["overview"])
            self.assertFalse(set_res["settings"]["askLaunchDirOnEveryLaunch"])
            self.assertFalse(set_res["settings"]["gateIntroEnabled"])
            self.assertTrue(set_res["settings"]["obsidianMode"])
            self.assertFalse(set_res["settings"]["rememberLastTab"])
            self.assertTrue(set_res["settings"]["shareAgentHistory"])

            with urllib.request.urlopen(base + "/api/graph?hours=24", timeout=5) as r:
                g = json.loads(r.read().decode("utf-8"))
            self.assertGreaterEqual(g["summary"]["vaultNodes"], 3)
            self.assertTrue(any(e["kind"] == "wikilink" for e in g["edges"]))
            self.assertTrue(any(e["kind"] == "canvas-link" for e in g["edges"]))
            self.assertTrue(any(ev["agent"] == "agy" and ev["account"] == "om" for ev in g["timeline"]))

            # Brand SVG / icon serving & HTTP security headers
            with urllib.request.urlopen(base + "/static/brand/hellsgate-mark.svg", timeout=5) as r:
                svg_bytes = r.read().decode("utf-8")
                self.assertEqual(r.headers.get("X-Content-Type-Options"), "nosniff")
                self.assertEqual(r.headers.get("X-Frame-Options"), "DENY")
                self.assertIn("#ea622c", svg_bytes)
                self.assertIn("#efeae4", svg_bytes)
        finally:
            srv.shutdown()
            srv.server_close()

    def test_command_dictionary_favorites_custom_and_cli(self) -> None:
        all_res = self.app.commands.list_commands(os_filter="all")
        self.assertGreaterEqual(all_res["total"], 200)
        self.assertEqual(len(all_res["commands"]), all_res["total"])
        self.assertGreaterEqual(all_res["totalPackages"], 25)
        self.assertIn("Networking, Ports & DNS", all_res["categories"])
        self.assertTrue(any(p["id"] == "pkg-pacman" and p["stages"] for p in all_res["packages"]))

        # Verify zero placeholder comment strings in bundled command dictionary
        from hellgate.commands import _has_real_cmd, load_builtin_commands

        for entry in load_builtin_commands():
            for os_key in ("linux", "macos", "windowsPs", "windowsCmd"):
                val = entry[os_key].strip()
                if val:
                    self.assertTrue(_has_real_cmd(val), f"{entry['id']}.{os_key} has placeholder string: {val!r}")

        ports_hit = self.app.commands.list_commands(query="8765", os_filter="windowsPs")
        self.assertTrue(any(c["id"] == "net-ports" for c in ports_hit["commands"]))

        custom = self.app.commands.add_custom_command(
            title="Check HellGate Port",
            category="Networking, Ports & DNS",
            linux="ss -tulpn | grep 8765",
            windows_ps="Get-NetTCPConnection -LocalPort 8765",
            risk="safe",
            tags=["hellgate", "port"],
        )
        self.assertEqual(custom["source"], "custom")
        self.assertTrue(self.app.commands.toggle_favorite(custom["id"]))
        favs = self.app.commands.list_commands(favorites_only=True, os_filter="all")
        self.assertEqual([c["id"] for c in favs["commands"]], [custom["id"]])
        self.app.commands.delete_custom_command(custom["id"])
        self.assertFalse(any(c["id"] == custom["id"] for c in self.app.commands.list_commands(os_filter="all")["commands"]))

        with mock.patch("sys.stdout"):
            self.assertEqual(cli.main(["--root", str(self.root), "cmd", "tar", "--json"]), 0)
            self.assertEqual(cli.main(["--root", str(self.root), "cmd", "--packages"]), 0)
            self.assertEqual(cli.main(["--root", str(self.root), "cmd", "--pkg", "pacman"]), 0)

    def test_command_dictionary_os_detection_and_filtering(self) -> None:
        from hellgate.commands import _detect_host_os_key, _has_real_cmd

        self.assertFalse(_has_real_cmd(""))
        self.assertFalse(_has_real_cmd("# Linux only"))
        self.assertFalse(_has_real_cmd("REM Windows only"))
        self.assertTrue(_has_real_cmd("ls -la"))

        for sys_name, expected_os, present_id, absent_id in [
            ("Linux", "linux", "prc-systemctl", "pm-winget"),
            ("Darwin", "macos", "pm-brew", "prc-systemctl"),
            ("Windows", "windowsPs", "pm-winget", "pm-brew"),
        ]:
            with mock.patch("hellgate.commands.platform.system", return_value=sys_name):
                self.assertEqual(_detect_host_os_key(), expected_os)
                auto_res = self.app.commands.list_commands()
                self.assertEqual(auto_res["hostOs"], expected_os)
                self.assertEqual(auto_res["osFilter"], expected_os)
                ids = {c["id"] for c in auto_res["commands"]}
                self.assertIn(present_id, ids)
                self.assertNotIn(absent_id, ids)
                for c in auto_res["commands"]:
                    self.assertTrue(_has_real_cmd(c[expected_os]), f"{c['id']} empty on {expected_os}")

        # Placeholder comment strings in plugin/custom commands are omitted when OS-filtered
        plugin_cmds = [{"id": "plg-placeholder", "title": "Placeholder Test", "linux": "echo ok", "macos": "# Linux only"}]
        mac_res = self.app.commands.list_commands(os_filter="macos", plugin_commands=plugin_cmds)
        self.assertFalse(any(c["id"] == "plg-placeholder" for c in mac_res["commands"]))

        # CLI `cmd` defaults to --os auto and prints only host OS syntax unless --os all is passed
        buf_auto = io.StringIO()
        with mock.patch("hellgate.commands.platform.system", return_value="Darwin"), mock.patch("sys.stdout", buf_auto):
            self.assertEqual(cli.main(["--root", str(self.root), "cmd", "brew"]), 0)
        out_auto = buf_auto.getvalue()
        self.assertIn("os=macos, host=macos", out_auto)
        self.assertIn("macOS:", out_auto)
        self.assertNotIn("Win PS:", out_auto)

        buf_all = io.StringIO()
        with mock.patch("hellgate.commands.platform.system", return_value="Linux"), mock.patch("sys.stdout", buf_all):
            self.assertEqual(cli.main(["--root", str(self.root), "cmd", "tar", "--os", "all"]), 0)
        out_all = buf_all.getvalue()
        self.assertIn("os=all, host=linux", out_all)
        self.assertIn("Linux:", out_all)
        self.assertIn("macOS:", out_all)

        # HTTP /api/commands respects os=auto vs os=all
        srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(HellGateRequestHandler, self.app))
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            base = f"http://127.0.0.1:{port}"
            with mock.patch("hellgate.commands.platform.system", return_value="Darwin"):
                with urllib.request.urlopen(base + "/api/commands", timeout=5) as r:
                    http_auto = json.loads(r.read().decode("utf-8"))
                self.assertEqual(http_auto["hostOs"], "macos")
                self.assertEqual(http_auto["osFilter"], "macos")
                self.assertTrue(any(c["id"] == "pm-brew" for c in http_auto["commands"]))
                self.assertFalse(any(c["id"] == "pm-winget" for c in http_auto["commands"]))

                with urllib.request.urlopen(base + "/api/commands?os=all", timeout=5) as r:
                    http_all = json.loads(r.read().decode("utf-8"))
                self.assertGreaterEqual(http_all["matched"], 200)
                self.assertTrue(any(c["id"] == "pm-winget" for c in http_all["commands"]))
        finally:
            srv.shutdown()
            srv.server_close()

    def test_packages_directory_normalization_and_cli_lookup(self) -> None:
        from hellgate.commands import (
            CANONICAL_STAGES,
            INSTALL_COMMAND_KEYS,
            load_builtin_commands,
            load_builtin_packages,
        )

        pkgs = load_builtin_packages()
        self.assertGreaterEqual(len(pkgs), 110)
        by_id = {p["id"]: p for p in pkgs}
        self.assertEqual(len(by_id), len(pkgs))

        required_pkgs = {
            "pkg-usbutils": "lsusb",
            "pkg-pciutils": "lspci",
            "pkg-lshw": "lshw",
            "pkg-smartctl": "smartctl",
            "pkg-lm-sensors": "sensors",
            "pkg-strace": "strace",
            "pkg-lsof": "lsof",
            "pkg-nmap": "nmap",
            "pkg-bind": "dig",
            "pkg-iproute2": "ss",
            "pkg-firefox": "firefox",
            "pkg-obsidian": "obsidian",
            "pkg-homebrew": "brew",
            "pkg-winget": "winget",
        }
        for pid, expected_bin in required_pkgs.items():
            self.assertIn(pid, by_id, f"Missing expected package {pid}")
            self.assertIn(expected_bin, by_id[pid]["binaries"], f"{pid} missing binary {expected_bin}")

        for p in pkgs:
            self.assertEqual(tuple(p["installCommands"].keys()), INSTALL_COMMAND_KEYS)
            self.assertTrue(any(p["installCommands"].values()), f"{p['id']} missing installCommands")
            self.assertEqual([st["stage"] for st in p["stages"]], list(CANONICAL_STAGES))

        # Every command pkgRef must resolve cleanly to a real package ID
        for cmd_entry in load_builtin_commands():
            if cmd_entry.get("pkgRef"):
                self.assertIn(cmd_entry["pkgRef"], by_id, f"Broken pkgRef in {cmd_entry['id']}")

        # Mocked OS platforms + Linux package manager detection populate hostInstallCmd accurately
        with mock.patch("hellgate.commands.platform.system", return_value="Linux"), \
             mock.patch("hellgate.commands.shutil.which", side_effect=lambda b: f"/usr/bin/{b}" if b in ("pacman", "lsusb", "lspci") else None):
            lin_arch = {p["id"]: p for p in load_builtin_packages()}
        self.assertEqual(lin_arch["pkg-usbutils"]["hostInstallCmd"], "sudo pacman -S usbutils")
        self.assertTrue(lin_arch["pkg-usbutils"]["installed"])
        self.assertEqual(lin_arch["pkg-usbutils"]["detectedBinary"], "lsusb")
        self.assertTrue(lin_arch["pkg-pciutils"]["installed"])
        self.assertEqual(lin_arch["pkg-pciutils"]["detectedBinary"], "lspci")
        self.assertFalse(lin_arch["pkg-nmap"]["installed"])

        with mock.patch("hellgate.commands.platform.system", return_value="Linux"), \
             mock.patch("hellgate.commands.shutil.which", side_effect=lambda b: f"/usr/bin/{b}" if b == "apt-get" else None):
            lin_deb = {p["id"]: p for p in load_builtin_packages()}
        self.assertEqual(lin_deb["pkg-usbutils"]["hostInstallCmd"], "sudo apt install -y usbutils")
        self.assertEqual(lin_deb["pkg-nmap"]["hostInstallCmd"], "sudo apt install -y nmap")

        with mock.patch("hellgate.commands.platform.system", return_value="Linux"), \
             mock.patch("hellgate.commands.shutil.which", side_effect=lambda b: f"/usr/bin/{b}" if b == "dnf" else None):
            lin_fed = {p["id"]: p for p in load_builtin_packages()}
        self.assertEqual(lin_fed["pkg-usbutils"]["hostInstallCmd"], "sudo dnf install -y usbutils")

        with mock.patch("hellgate.commands.platform.system", return_value="Darwin"), \
             mock.patch("hellgate.commands.shutil.which", return_value=None):
            mac_pkgs = {p["id"]: p for p in load_builtin_packages()}
        self.assertEqual(mac_pkgs["pkg-nmap"]["hostInstallCmd"], "brew install nmap")
        self.assertEqual(mac_pkgs["pkg-usbutils"]["hostInstallCmd"], "")
        self.assertIn("curl -fsSL", mac_pkgs["pkg-homebrew"]["hostInstallCmd"])

        with mock.patch("hellgate.commands.platform.system", return_value="Windows"), \
             mock.patch("hellgate.commands.shutil.which", return_value=None):
            win_pkgs = {p["id"]: p for p in load_builtin_packages()}
        self.assertEqual(win_pkgs["pkg-nmap"]["hostInstallCmd"], "winget install Insecure.Nmap")
        self.assertEqual(win_pkgs["pkg-usbutils"]["hostInstallCmd"], "")
        self.assertIn("DesktopAppInstaller", win_pkgs["pkg-winget"]["hostInstallCmd"])

        # CLI `cmd --packages` and `cmd --pkg` resolution (by package name and by binary name)
        buf_list = io.StringIO()
        with mock.patch("sys.stdout", buf_list):
            self.assertEqual(cli.main(["--root", str(self.root), "cmd", "--packages"]), 0)
        self.assertIn("pkg-usbutils", buf_list.getvalue())

        buf_usb = io.StringIO()
        with mock.patch("hellgate.commands.platform.system", return_value="Linux"), \
             mock.patch("hellgate.commands.shutil.which", side_effect=lambda b: "/usr/bin/pacman" if b == "pacman" else None), \
             mock.patch("sys.stdout", buf_usb):
            self.assertEqual(cli.main(["--root", str(self.root), "cmd", "--pkg", "usbutils"]), 0)
        usb_out = buf_usb.getvalue()
        self.assertIn("usbutils", usb_out)
        self.assertIn("lsusb -t", usb_out)
        self.assertIn("sudo pacman -S usbutils", usb_out)

        buf_bin = io.StringIO()
        with mock.patch("sys.stdout", buf_bin):
            self.assertEqual(cli.main(["--root", str(self.root), "cmd", "--pkg", "lsusb"]), 0)
        self.assertIn("usbutils", buf_bin.getvalue())

        with mock.patch("sys.stderr", io.StringIO()):
            self.assertEqual(cli.main(["--root", str(self.root), "cmd", "--pkg", "missing-pkg-xyz"]), 1)

    def test_terminal_help_center_ui_and_package_detail_page(self) -> None:
        srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(HellGateRequestHandler, self.app))
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            base = f"http://127.0.0.1:{port}"
            with urllib.request.urlopen(base + "/", timeout=5) as r:
                html = r.read().decode("utf-8")
            for needle in (
                'id="cmd-toolbar-card"',
                'id="btn-pkg-installed-only"',
                'id="pkg-detail-page"',
                'id="cmd-os-select"',
                'id="pkg-cards-grid"',
                'data-cmdview="packages"',
            ):
                self.assertIn(needle, html)

            with urllib.request.urlopen(base + "/static/app.js", timeout=5) as r:
                js = r.read().decode("utf-8")
            for needle in (
                "Command & Terminal Help Center",
                "openPkgDetailPage",
                "closePkgDetailPage",
                "renderPkgDetailPage",
                "getPkgInstallRows",
                "getPkgQuickStep",
                "getPkgRelatedCommands",
                "PKG_INSTALLED_ONLY",
                "EXPANDED_PKGS",
                "Open package page ->",
                "<- Back to all packages",
            ):
                self.assertIn(needle, js)
            self.assertNotIn(".innerHTML", js)

            with urllib.request.urlopen(base + "/static/styles.css", timeout=5) as r:
                css = r.read().decode("utf-8")
            for needle in (
                ".pkg-inline-drawer",
                ".pkg-detail-shell",
                ".pkg-detail-grid",
                ".pkg-install-stack .cmd-os-row",
            ):
                self.assertIn(needle, css)

            with urllib.request.urlopen(base + "/api/commands?os=linux", timeout=5) as r:
                payload = json.loads(r.read().decode("utf-8"))
            usbutils = next((p for p in payload["packages"] if p["id"] == "pkg-usbutils"), None)
            self.assertIsNotNone(usbutils)
            self.assertIn("lsusb", usbutils["binaries"])
            self.assertEqual([st["stage"] for st in usbutils["stages"]], ["Install", "Setup", "Daily", "Debug", "Clean", "Uninstall"])
            sys_lsusb = next((c for c in payload["commands"] if c["id"] == "sys-lsusb"), None)
            self.assertIsNotNone(sys_lsusb)
            self.assertEqual(sys_lsusb["pkgRef"], "pkg-usbutils")
        finally:
            srv.shutdown()
            srv.server_close()

    def test_privacy_telemetry_scrubbing_and_feedback_bundle(self) -> None:
        from hellgate.telemetry import sanitize_text

        fake_home = str(Path.home())
        noisy = (
            f"Error in {fake_home}/Projects/secret.py user={fake_home.split('/')[-1]} "
            "email=dev@example.com token=sk-proj-abc1234567890XYZ999 Authorization: Bearer ghp_1234567890abcdefghij123456"
        )
        cleaned = sanitize_text(noisy)
        self.assertNotIn(fake_home, cleaned)
        self.assertNotIn("dev@example.com", cleaned)
        self.assertNotIn("sk-proj-abc1234567890XYZ999", cleaned)
        self.assertNotIn("ghp_1234567890abcdefghij123456", cleaned)
        self.assertIn("<redacted-email>", cleaned)
        self.assertIn("<redacted-secret>", cleaned)

        rec = self.app.crashes.record_crash(
            source="test-suite",
            error_type="RuntimeError",
            message=f"Failed reading {fake_home}/secret for user@example.com with AIzaSyDUMMYKEY12345678901234",
            stack=f'File "{fake_home}/Projects/HellGate/a.py", line 12',
            app_tab="agents",
        )
        assert rec is not None
        self.assertNotIn("user@example.com", rec["message"])
        self.assertNotIn("AIzaSyDUMMYKEY", rec["message"])
        self.assertNotIn(fake_home, rec["stack"])

        bundle = self.app.crashes.build_feedback_bundle(
            kind="bug",
            title="Crash test for dev@example.com",
            description=f"Path {fake_home}/notes leaked sk-ant-secretkey1234567890",
            crash_id=rec["id"],
            include_diagnostics=True,
            installed_cli_ids=["agy"],
        )
        self.assertTrue(bundle["githubUrl"].startswith("https://github.com/Madboy11/Hells-Gate/issues/new?"))
        self.assertNotIn("dev@example.com", bundle["body"])
        self.assertNotIn("sk-ant-secretkey1234567890", bundle["body"])
        self.assertNotIn(fake_home, bundle["body"])

        with mock.patch("sys.stdout"):
            self.assertEqual(cli.main(["--root", str(self.root), "report", "list"]), 0)
            self.assertEqual(cli.main(["--root", str(self.root), "report", "preview", "--kind", "feature"]), 0)
            self.assertEqual(cli.main(["--root", str(self.root), "report", "clear"]), 0)
        self.assertEqual(self.app.crashes.list_crashes(), [])

    def test_community_plugin_sdk_security_and_tamper_blocking(self) -> None:
        from hellgate.plugins import scaffold_plugin, validate_plugin_dir

        plg_dir = scaffold_plugin(self.app.paths.plugins_dir, "dev-pack", name="Dev Pack", author="Tester")
        rep = validate_plugin_dir(plg_dir, run_probe=True)
        self.assertTrue(rep["ok"], rep["errors"])

        # Listed disabled by default (zero-trust until approved)
        listed = self.app.plugins.list_plugins()
        self.assertEqual(len(listed), 1)
        self.assertEqual(listed[0]["trustStatus"], "disabled")
        self.assertFalse(listed[0]["enabled"])

        # Enable & trust pins SHA-256 hash and isolates subprocess env
        enabled = self.app.plugins.set_plugin_enabled("dev-pack", True)
        self.assertTrue(enabled["enabled"])
        self.assertEqual(enabled["trustStatus"], "trusted")

        cmds = self.app.plugins.collect_contributed_commands()
        self.assertTrue(any(c["id"] == "dev-pack-sample-check" for c in cmds))
        widgets = self.app.plugins.collect_widgets({"pathwayCount": 2, "connectedPlatforms": 1})
        self.assertEqual(len(widgets), 1)
        self.assertEqual(widgets[0]["pluginId"], "dev-pack")

        # Tampering a plugin file on disk must immediately invalidate trust & block execution
        (plg_dir / "commands.json").write_text("[]", encoding="utf-8")
        tampered = self.app.plugins.list_plugins()[0]
        self.assertEqual(tampered["trustStatus"], "tampered")
        self.assertFalse(tampered["enabled"])
        self.assertEqual(self.app.plugins.collect_widgets({}), [])

        # AST security scanner must block plugins trying to read secrets or execute eval/exec
        bad_dir = self.root / "bad-plugin"
        bad_dir.mkdir(parents=True, exist_ok=True)
        (bad_dir / "hellgate-plugin.json").write_text(
            json.dumps(
                {
                    "schemaVersion": 1,
                    "id": "bad-plugin",
                    "name": "Bad Plugin",
                    "version": "0.1.0",
                    "permissions": ["invalid:perm"],
                    "entrypoints": {"python": "plugin.py"},
                }
            ),
            encoding="utf-8",
        )
        (bad_dir / "plugin.py").write_text("eval('1+1')\nopen('secrets.json')\n", encoding="utf-8")
        bad_rep = validate_plugin_dir(bad_dir, run_probe=False)
        self.assertFalse(bad_rep["ok"])
        self.assertTrue(any("Unknown permission" in e for e in bad_rep["errors"]))
        self.assertTrue(any("eval" in e for e in bad_rep["errors"]))
        self.assertTrue(any("secrets.json" in e for e in bad_rep["errors"]))

        with mock.patch("sys.stdout"):
            self.assertEqual(cli.main(["--root", str(self.root), "plugin", "list"]), 0)
            self.assertEqual(cli.main(["--root", str(self.root), "plugin", "validate", str(plg_dir)]), 0)

    def test_profile_auth_inspection_and_symlink_safe_deletion(self) -> None:
        from hellgate.platforms import _inspect_profile_auth, _safe_remove_profile_dir

        self.app.platforms.add_or_update_custom_platform(
            platform_id="fakeagy",
            label="Fake AGY",
            binary_name="python3",
            binary_path=sys.executable,
        )
        # Check empty profile starts as needs_login & shared symlink targets survive deletion
        prof = self.app.platforms.create_profile(platform_id="fakeagy", name="workacct")
        self.assertFalse(prof["authenticated"])
        self.assertEqual(prof["authStatus"], "needs_login")

        pdir = Path(prof["profileDir"])
        shared_dir = self.root / "shared-host-skills"
        shared_dir.mkdir(parents=True, exist_ok=True)
        secret_note = shared_dir / "important-skill.md"
        secret_note.write_text("# Keep Me", encoding="utf-8")
        with contextlib.suppress(OSError):
            (pdir / ".shared_skills_link").symlink_to(shared_dir, target_is_directory=True)
        _safe_remove_profile_dir(pdir)
        self.assertTrue(secret_note.is_file())

        # Verify AGY token artifact inspection
        agy_p = self.root / "agy-prof"
        tok = agy_p / ".gemini" / "antigravity-cli" / "antigravity-oauth-token-unified"
        tok.parent.mkdir(parents=True, exist_ok=True)
        tok.write_text('{"access_token":"dummy-token-value"}', encoding="utf-8")
        (agy_p / ".gemini" / "google_accounts.json").write_text('{"active":"coder@example.com"}', encoding="utf-8")
        info = _inspect_profile_auth("agy", agy_p)
        self.assertTrue(info["authenticated"])
        self.assertEqual(info["detectedEmail"], "coder@example.com")

    def test_shared_conversation_history_merge_and_detach(self) -> None:
        from hellgate.platforms import _symlink_dir_merge, _unlink_history_symlinks

        main_conv = self.root / "main-home" / ".gemini" / "antigravity-cli" / "conversations"
        main_conv.mkdir(parents=True, exist_ok=True)
        (main_conv / "main-chat.db").write_text("main-data", encoding="utf-8")

        prof_dir = self.root / "prof-alt"
        alt_conv = prof_dir / ".gemini" / "antigravity-cli" / "conversations"
        alt_conv.mkdir(parents=True, exist_ok=True)
        (alt_conv / "alt-only.db").write_text("alt-data", encoding="utf-8")

        _symlink_dir_merge(main_conv, alt_conv)
        if os.name != "nt" or alt_conv.is_symlink():
            self.assertTrue(alt_conv.is_symlink())
            self.assertTrue((main_conv / "alt-only.db").is_file())
            self.assertTrue((alt_conv / "main-chat.db").is_file())

        _unlink_history_symlinks(prof_dir, (Path(".gemini/antigravity-cli/conversations"),))
        self.assertFalse(alt_conv.is_symlink())
        self.assertTrue((main_conv / "main-chat.db").is_file())

    def test_bundled_skills_list_and_install(self) -> None:
        from hellgate.skills import install_bundled_skills, list_bundled_skills

        fake_home = self.root / "skills-home"
        (fake_home / ".gemini").mkdir(parents=True, exist_ok=True)

        # Custom pre-existing skill without .hellsgate-bundled marker must never be overwritten without force=True
        custom_dir = fake_home / ".agents" / "skills" / "self-learning"
        custom_dir.mkdir(parents=True, exist_ok=True)
        (custom_dir / "SKILL.md").write_text("# User Customized Skill", encoding="utf-8")

        listing = list_bundled_skills(home_override=fake_home)
        names = {s["id"] for s in listing["skills"]}
        for required in ("hellsgate", "self-learning", "unslop", "design-taste-frontend", "hyprland-rice", "linux-wayland-rice", "ai-dev-pipeline"):
            self.assertIn(required, names)

        res = install_bundled_skills(target="auto", force=False, home_override=fake_home)
        self.assertTrue(res["ok"])
        self.assertTrue((fake_home / ".agents" / "skills" / "hellsgate" / "SKILL.md").is_file())
        self.assertTrue((fake_home / ".gemini" / "config" / "skills" / "hyprland-rice" / "SKILL.md").is_file())
        # Pre-existing unmanaged skill kept intact
        self.assertEqual((custom_dir / "SKILL.md").read_text(encoding="utf-8"), "# User Customized Skill")

        # Refresh with force=True replaces cleanly
        res_force = install_bundled_skills(target="agents", force=True, home_override=fake_home)
        self.assertTrue(res_force["ok"])
        self.assertIn("name: self-learning", (custom_dir / "SKILL.md").read_text(encoding="utf-8"))

        with mock.patch("sys.stdout"):
            self.assertEqual(cli.main(["--root", str(self.root), "skills", "list", "--json"]), 0)

    def test_plugin_store_catalog_zip_install_and_security(self) -> None:
        import zipfile

        cat = self.app.plugins.list_store_catalog(refresh=False)
        ids = {it["id"] for it in cat["items"]}
        for expected in ("hello-hellgate-plugin", "docker-ops-pack", "git-worktree-flow", "hyprland-wayland-pack", "desktop-accent-theme"):
            self.assertIn(expected, ids)

        # Install from bundled Store pack cleanly (always starts disabled)
        installed = self.app.plugins.install_plugin_from_source("docker-ops-pack")
        self.assertEqual(installed["id"], "docker-ops-pack")
        self.assertFalse(installed["enabled"])
        self.assertEqual(installed["trustStatus"], "disabled")

        trusted = self.app.plugins.set_plugin_enabled("docker-ops-pack", True)
        self.assertEqual(trusted["trustStatus"], "trusted")
        cmds = self.app.commands.list_commands(plugin_commands=self.app.plugins.collect_contributed_commands())
        self.assertTrue(any(c["id"] == "docker-ops-ps-clean" for c in cmds["commands"]))
        widgets = self.app.plugins.collect_widgets({})
        self.assertTrue(any(w["pluginId"] == "docker-ops-pack" for w in widgets))

        self.app.plugins.remove_plugin("docker-ops-pack")
        self.assertEqual(self.app.plugins.list_plugins(), [])

        # Install from GitHub-style wrapped .zip archive cleanly
        zip_path = self.root / "remote-pack.zip"
        with zipfile.ZipFile(zip_path, "w") as zf:
            zf.writestr(
                "Repo-main/hellgate-plugin.json",
                json.dumps(
                    {
                        "schemaVersion": 1,
                        "id": "zip-sample-pack",
                        "name": "Zip Sample Pack",
                        "version": "0.1.0",
                        "author": "Community",
                        "permissions": ["commands:contribute"],
                        "entrypoints": {"python": "plugin.py", "commands": "commands.json"},
                    }
                ),
            )
            zf.writestr("Repo-main/commands.json", json.dumps([{"id": "zip-cmd-1", "title": "Zip ping", "linux": "echo ok", "risk": "safe"}]))
            zf.writestr(
                "Repo-main/plugin.py",
                "import json, sys\nreq=json.loads(sys.stdin.read() or '{}')\nprint(json.dumps({'ok': True, 'commands': []}))\n",
            )

        zip_inst = self.app.plugins.install_plugin_from_source(str(zip_path))
        self.assertEqual(zip_inst["id"], "zip-sample-pack")
        self.assertFalse(zip_inst["enabled"])

        # Reject zip-slip traversal cleanly
        bad_zip = self.root / "evil-slip.zip"
        with zipfile.ZipFile(bad_zip, "w") as zf:
            zf.writestr("../../outside.txt", "pwn")
        with self.assertRaises(ValueError):
            self.app.plugins.install_plugin_from_source(str(bad_zip))

        with mock.patch("sys.stdout"):
            self.assertEqual(cli.main(["--root", str(self.root), "plugin", "store", "--json"]), 0)
            self.assertEqual(cli.main(["--root", str(self.root), "plugin", "install", "git-worktree-flow", "--json"]), 0)
            self.assertEqual(cli.main(["--root", str(self.root), "plugin", "remove", "git-worktree-flow"]), 0)

    def test_buy_me_a_coffee_footer_present(self) -> None:
        html = Path(__file__).resolve().parents[1] / "src" / "hellgate" / "static" / "index.html"
        html_txt = html.read_text(encoding="utf-8")
        self.assertIn('id="app-footer"', html_txt)
        self.assertIn("https://buymeacoffee.com/Madboy11", html_txt)
        self.assertIn("#i-coffee", html_txt)

        root = Path(__file__).resolve().parents[1]
        self.assertIn("buy_me_a_coffee: Madboy11", (root / ".github" / "FUNDING.yml").read_text(encoding="utf-8"))
        self.assertIn("https://buymeacoffee.com/Madboy11", (root / "README.md").read_text(encoding="utf-8"))
        self.assertIn("https://buymeacoffee.com/Madboy11", (root / "docs" / "wiki" / "Home.md").read_text(encoding="utf-8"))
        self.assertIn("https://buymeacoffee.com/Madboy11", (root / "docs" / "wiki" / "_Sidebar.md").read_text(encoding="utf-8"))

    def test_ui_theme_sanitizer_desktop_accent_and_http_mode_switch(self) -> None:
        from hellgate.plugins import (
            ALLOWED_THEME_ACCENT_TOKENS,
            VALID_PERMISSIONS,
            _sanitize_theme_spec,
            validate_plugin_dir,
        )

        self.assertIn("ui:theme", VALID_PERMISSIONS)

        # 1. Strict _sanitize_theme_spec XSS / injection / unknown property rejection
        self.assertIsNone(
            _sanitize_theme_spec(
                {
                    "tokensFull": {
                        "--accent": "url(https://evil.example/a.png)",
                        "--bg": "#121212; background: red",
                        "--surface": "#121212\nbody{display:none}",
                        "--text": "expression(alert(1))",
                        "--text-2": "javascript:alert(1)",
                        "--muted": "rgba(999, 0, 0, 1)",
                        "--surface-2": "rgba(10, 10, 10, 2.5)",
                        "--surface-3": "var(--bg)",
                        "--evil-prop": "#ffffff",
                        "background-image": "url(x)",
                    }
                },
                plugin_id="evil-theme",
                plugin_name="Evil Theme",
            )
        )

        # Accepts valid #RGB, #RRGGBB, #RRGGBBAA, rgba(r,g,b,a); strips surface keys from tokensAccent
        sanitized = _sanitize_theme_spec(
            {
                "name": "Clean Custom",
                "tokensFull": {
                    "--accent": "#ABC",
                    "--accent-soft": "rgba(170, 187, 204, 0.14)",
                    "--bg": "#101214FF",
                    "--evil-key": "#ffffff",
                },
                "tokensAccent": {
                    "--accent": "#ABC",
                    "--bg": "#ffffff",
                },
            },
            plugin_id="clean-theme",
            plugin_name="Clean Theme",
        )
        assert sanitized is not None
        self.assertEqual(sanitized["tokensFull"]["--accent"], "#abc")
        self.assertEqual(sanitized["tokensFull"]["--accent-soft"], "rgba(170, 187, 204, 0.14)")
        self.assertEqual(sanitized["tokensFull"]["--bg"], "#101214ff")
        self.assertNotIn("--evil-key", sanitized["tokensFull"])
        self.assertEqual(list(sanitized["tokensAccent"].keys()), ["--accent"])

        # 2. Static theme.json entrypoint validation & permission enforcement
        static_dir = self.app.paths.plugins_dir / "static-theme-pack"
        static_dir.mkdir(parents=True, exist_ok=True)
        (static_dir / "hellgate-plugin.json").write_text(
            json.dumps(
                {
                    "schemaVersion": 1,
                    "id": "static-theme-pack",
                    "name": "Static Theme Pack",
                    "version": "0.1.0",
                    "permissions": ["ui:theme"],
                    "entrypoints": {"theme": "theme.json"},
                }
            ),
            encoding="utf-8",
        )
        (static_dir / "theme.json").write_text(
            json.dumps({"name": "Static Ember", "tokensFull": {"--accent": "#22d3ee", "--bg": "#0f1419"}}),
            encoding="utf-8",
        )
        self.assertTrue(validate_plugin_dir(static_dir, run_probe=True)["ok"])
        self.app.plugins.set_plugin_enabled("static-theme-pack", True)
        st_theme = self.app.plugins.collect_active_theme("full")
        assert st_theme is not None
        self.assertEqual(st_theme["pluginId"], "static-theme-pack")
        self.assertEqual(st_theme["tokens"]["--accent"], "#22d3ee")

        # Missing ui:theme permission blocks theme collection even with theme.json
        (static_dir / "hellgate-plugin.json").write_text(
            json.dumps(
                {
                    "schemaVersion": 1,
                    "id": "static-theme-pack",
                    "name": "Static Theme Pack",
                    "version": "0.1.0",
                    "permissions": ["ui:widget"],
                    "entrypoints": {"theme": "theme.json"},
                }
            ),
            encoding="utf-8",
        )
        self.app.plugins.set_plugin_enabled("static-theme-pack", True)
        self.assertIsNone(self.app.plugins.collect_active_theme("full"))
        self.app.plugins.remove_plugin("static-theme-pack")

        # 3. Registry parity + bundled desktop-accent-theme validation & Store install
        root = Path(__file__).resolve().parents[1]
        reg_src = json.loads((root / "src" / "hellgate" / "data" / "plugin_registry.json").read_text(encoding="utf-8"))
        reg_pub = json.loads((root / "registry" / "community-plugins.json").read_text(encoding="utf-8"))
        self.assertTrue(any(p["id"] == "desktop-accent-theme" for p in reg_src["plugins"]))
        self.assertTrue(any(p["id"] == "desktop-accent-theme" for p in reg_pub["plugins"]))

        pack_dir = root / "src" / "hellgate" / "data" / "plugin_packs" / "desktop-accent-theme"
        with mock.patch("sys.stdout"):
            self.assertEqual(cli.main(["--root", str(self.root), "plugin", "validate", str(pack_dir)]), 0)

        inst = self.app.plugins.install_plugin_from_source("desktop-accent-theme")
        self.assertEqual(inst["id"], "desktop-accent-theme")
        self.assertEqual(inst["version"], "0.2.0")
        self.assertEqual(inst["permissions"], ["ui:theme", "ui:widget"])
        self.assertFalse(inst["enabled"])
        self.assertIsNone(self.app.plugins.collect_active_theme())

        trusted = self.app.plugins.set_plugin_enabled("desktop-accent-theme", True)
        self.assertEqual(trusted["trustStatus"], "trusted")

        # 4. Mocked Linux GTK4, Matugen Obsidian, Light-mode contrast guard, and fallback
        fake_home = self.root / "fake-home"
        cfg_dir = fake_home / ".config"
        cache_dir = fake_home / ".cache"
        (cfg_dir / "gtk-4.0").mkdir(parents=True, exist_ok=True)
        (cfg_dir / "matugen" / "generated").mkdir(parents=True, exist_ok=True)
        cache_dir.mkdir(parents=True, exist_ok=True)

        env_patch = {
            "HOME": str(fake_home),
            "USERPROFILE": str(fake_home),
            "XDG_CONFIG_HOME": str(cfg_dir),
            "XDG_CACHE_HOME": str(cache_dir),
        }

        def hex_lum(h: str) -> float:
            r, g, b = int(h[1:3], 16) / 255.0, int(h[3:5], 16) / 255.0, int(h[5:7], 16) / 255.0
            lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4  # noqa: E731
            return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)

        with mock.patch("sys.platform", "linux"), mock.patch.dict(os.environ, env_patch, clear=False):
            # Case A: GTK4 CSS dark palette
            (cfg_dir / "gtk-4.0" / "gtk.css").write_text(
                ":root {\n  --accent-bg-color: #38bdf8;\n  --window-bg-color: #0e141b;\n"
                "  --card-bg-color: #161f29;\n  --window-fg-color: #e6edf3;\n}\n",
                encoding="utf-8",
            )
            gtk_theme = self.app.plugins.collect_active_theme("full")
            assert gtk_theme is not None
            self.assertIn("GTK 4 CSS", gtk_theme["source"])
            self.assertEqual(gtk_theme["tokens"]["--accent"], "#38bdf8")
            self.assertLessEqual(hex_lum(gtk_theme["tokens"]["--bg"]), 0.08)
            self.assertLessEqual(hex_lum(gtk_theme["tokens"]["--surface-3"]), 0.08)
            self.assertGreater(hex_lum(gtk_theme["tokens"]["--text"]), hex_lum(gtk_theme["tokens"]["--text-2"]))
            self.assertGreater(hex_lum(gtk_theme["tokens"]["--text-2"]), hex_lum(gtk_theme["tokens"]["--muted"]))
            self.assertIn("--border", gtk_theme["tokens"])
            self.assertIn("--border-strong", gtk_theme["tokens"])
            widgets = self.app.plugins.collect_widgets({"themeMode": "full"})
            self.assertTrue(any(w["pluginId"] == "desktop-accent-theme" and w["badge"] == "#38bdf8" for w in widgets))

            # Case B: Matugen Obsidian CSS when GTK4 CSS absent
            (cfg_dir / "gtk-4.0" / "gtk.css").unlink()
            (cfg_dir / "matugen" / "generated" / "obsidian.css").write_text(
                "body.theme-dark {\n  --interactive-accent: #f5bc6f;\n  --background-primary: #18120b;\n"
                "  --background-secondary: #211b13;\n  --text-normal: #ede0d4;\n}\n",
                encoding="utf-8",
            )
            mat_theme = self.app.plugins.collect_active_theme("full")
            assert mat_theme is not None
            self.assertIn("Matugen Obsidian CSS", mat_theme["source"])
            self.assertEqual(mat_theme["tokens"]["--accent"], "#f5bc6f")
            self.assertEqual(mat_theme["tokens"]["--bg"], "#18120b")
            self.assertEqual(mat_theme["tokens"]["--surface"], "#211b13")
            self.assertEqual(mat_theme["tokens"]["--text"], "#ede0d4")

            # Case C: Light desktop theme must stay dark-safe (Y <= 0.08)
            (cfg_dir / "gtk-4.0" / "gtk.css").write_text(
                ":root { --accent-color: #2563eb; --window-bg-color: #ffffff; --window-fg-color: #111111; }\n",
                encoding="utf-8",
            )
            light_guard = self.app.plugins.collect_active_theme("full")
            assert light_guard is not None
            self.assertLessEqual(hex_lum(light_guard["tokens"]["--bg"]), 0.08)
            self.assertGreaterEqual(hex_lum(light_guard["tokens"]["--text"]), 0.45)

            # Case D: Ryoku Material 3 JSON beats older GTK4 CSS (when "Theme apps" toggled off) + KDE fallback
            (cache_dir / "ryoku").mkdir(parents=True, exist_ok=True)
            ryoku_json = cache_dir / "ryoku" / "colors.json"
            ryoku_json.write_text(
                json.dumps({"primary": "#f2b96d", "background": "#0e0a06", "surfaceContainerLow": "#18130e", "onSurface": "#ecdfd3"}),
                encoding="utf-8",
            )
            old_t = time.time() - 120.0
            os.utime(cfg_dir / "gtk-4.0" / "gtk.css", (old_t, old_t))
            os.utime(ryoku_json, (time.time() + 10.0, time.time() + 10.0))
            ryoku_theme = self.app.plugins.collect_active_theme("full")
            assert ryoku_theme is not None
            self.assertIn("Ryoku Material 3 JSON", ryoku_theme["source"])
            self.assertGreater(hex_lum(ryoku_theme["tokens"]["--text-2"]), hex_lum(ryoku_theme["tokens"]["--muted"]))

            (cfg_dir / "gtk-4.0" / "gtk.css").unlink()
            ryoku_json.unlink()
            (cfg_dir / "matugen" / "generated" / "obsidian.css").unlink()
            (cfg_dir / "kdeglobals").write_text(
                "[Colors:Selection]\nBackgroundNormal=234,98,44\n[Colors:Window]\nBackgroundNormal=16,14,14\nForegroundNormal=240,235,230\n",
                encoding="utf-8",
            )
            kde_theme = self.app.plugins.collect_active_theme("full")
            assert kde_theme is not None
            self.assertIn("KDE Plasma", kde_theme["source"])
            (cfg_dir / "kdeglobals").unlink()
            (cfg_dir / "gtk-4.0" / "gtk.css").write_text(
                ":root { --accent-color: #2563eb; --window-bg-color: #0e141b; --window-fg-color: #e6edf3; }\n",
                encoding="utf-8",
            )

            # Case E: Ryoku v2.0+ shell signature & fixed themePalette override wallpaper GTK4/colors.json
            (cfg_dir / "ryoku").mkdir(parents=True, exist_ok=True)
            (cfg_dir / "ryoku" / "ryogami.json").write_text(
                json.dumps({"theme": {"policy": "ryoku"}}),
                encoding="utf-8",
            )
            (cfg_dir / "ryoku" / "shell.json").write_text(
                json.dumps({"theme": {"colours": "ryoku", "contrast": "standard"}, "themePalette": None}),
                encoding="utf-8",
            )
            ryoku_sig = self.app.plugins.collect_active_theme("full")
            assert ryoku_sig is not None
            self.assertIn("Ryoku Lithic Signature", ryoku_sig["source"])
            self.assertEqual(ryoku_sig["tokens"]["--accent"], "#ce5e32")

            (cfg_dir / "ryoku" / "ryogami.json").write_text(
                json.dumps({"theme": {"policy": "fixed"}}),
                encoding="utf-8",
            )
            (cfg_dir / "ryoku" / "shell.json").write_text(
                json.dumps(
                    {
                        "theme": {"colours": "wallpaper", "contrast": "standard"},
                        "themePalette": {"primary": "#e75a50", "surface": "#1b1b1b", "onSurface": "#efebdc"},
                    }
                ),
                encoding="utf-8",
            )
            ryoku_fixed = self.app.plugins.collect_active_theme("full")
            assert ryoku_fixed is not None
            self.assertIn("Ryoku Shell Fixed Scheme", ryoku_fixed["source"])
            self.assertEqual(ryoku_fixed["tokens"]["--accent"], "#e75a50")

            (cfg_dir / "ryoku" / "ryogami.json").write_text(
                json.dumps({"theme": {"policy": "wallpaper"}}),
                encoding="utf-8",
            )
            ryoku_wall = self.app.plugins.collect_active_theme("full")
            assert ryoku_wall is not None
            self.assertIn("GTK 4 CSS", ryoku_wall["source"])
            (cfg_dir / "ryoku" / "ryogami.json").unlink()
            (cfg_dir / "ryoku" / "shell.json").unlink()

            # 5. HTTP /api/state, /api/plugins/theme-mode, /api/plugins/theme-refresh, disable & remove clean revert
            srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(HellGateRequestHandler, self.app))
            port = srv.server_address[1]
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            try:
                base = f"http://127.0.0.1:{port}"

                def post_json(ep: str, payload: dict):
                    req = urllib.request.Request(
                        base + ep,
                        data=json.dumps(payload).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    with urllib.request.urlopen(req, timeout=5) as r:
                        return r.status, json.loads(r.read().decode("utf-8"))

                with urllib.request.urlopen(base + "/api/state", timeout=5) as r:
                    st_full = json.loads(r.read().decode("utf-8"))
                self.assertEqual(st_full["pluginThemeMode"], "full")
                self.assertIsNotNone(st_full["activeTheme"])
                self.assertEqual(st_full["activeTheme"]["mode"], "full")
                self.assertIn("--bg", st_full["activeTheme"]["tokens"])
                self.assertIn("--accent", st_full["activeTheme"]["tokens"])

                code, acc_res = post_json("/api/plugins/theme-mode", {"mode": "accent"})
                self.assertEqual(code, 200)
                self.assertEqual(acc_res["mode"], "accent")
                self.assertEqual(set(acc_res["activeTheme"]["tokens"].keys()), set(ALLOWED_THEME_ACCENT_TOKENS))

                with urllib.request.urlopen(base + "/api/state", timeout=5) as r:
                    st_acc = json.loads(r.read().decode("utf-8"))
                self.assertEqual(st_acc["pluginThemeMode"], "accent")
                self.assertNotIn("--bg", st_acc["activeTheme"]["tokens"])

                # Invalid mode rejected cleanly with HTTP 400
                bad_req = urllib.request.Request(
                    base + "/api/plugins/theme-mode",
                    data=json.dumps({"mode": "light-invalid"}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with self.assertRaises(urllib.error.HTTPError) as ctx:
                    urllib.request.urlopen(bad_req, timeout=5)
                self.assertEqual(ctx.exception.code, 400)
                ctx.exception.close()

                # Switch back to full
                post_json("/api/plugins/theme-mode", {"mode": "full"})

                # Disabling reverts activeTheme to None
                _, dis_res = post_json("/api/plugins/toggle", {"pluginId": "desktop-accent-theme", "enabled": False})
                self.assertIsNone(dis_res["activeTheme"])
                with urllib.request.urlopen(base + "/api/state", timeout=5) as r:
                    st_dis = json.loads(r.read().decode("utf-8"))
                self.assertIsNone(st_dis["activeTheme"])

                # Re-enable then test live theme-refresh & remove cleanly reverting activeTheme
                _, en_res = post_json("/api/plugins/toggle", {"pluginId": "desktop-accent-theme", "enabled": True})
                self.assertIsNotNone(en_res["activeTheme"])

                (cfg_dir / "gtk-4.0" / "gtk.css").write_text(
                    ":root { --accent-color: #10b981; --window-bg-color: #0b1411; --window-fg-color: #e6f4ef; }\n",
                    encoding="utf-8",
                )
                code_ref, ref_res = post_json("/api/plugins/theme-refresh", {})
                self.assertEqual(code_ref, 200)
                self.assertEqual(ref_res["activeTheme"]["accent"], "#10b981")

                _, rm_res = post_json("/api/plugins/remove", {"pluginId": "desktop-accent-theme"})
                self.assertIsNone(rm_res["activeTheme"])
                with urllib.request.urlopen(base + "/api/state", timeout=5) as r:
                    st_rm = json.loads(r.read().decode("utf-8"))
                self.assertIsNone(st_rm["activeTheme"])

                # Store semver updateAvailable detection (simulated older 0.1.0 -> 0.2.0 upgrade)
                old_inst = self.app.plugins.install_plugin_from_source("desktop-accent-theme")
                manifest_fp = Path(old_inst["path"]) / "hellgate-plugin.json"
                mdata = json.loads(manifest_fp.read_text(encoding="utf-8"))
                mdata["version"] = "0.1.0"
                manifest_fp.write_text(json.dumps(mdata, indent=2), encoding="utf-8")
                cat_up = self.app.plugins.list_store_catalog(refresh=False)
                entry_up = next(it for it in cat_up["items"] if it["id"] == "desktop-accent-theme")
                self.assertTrue(entry_up["updateAvailable"])
                self.assertEqual(entry_up["installedVersion"], "0.1.0")
                self.assertEqual(entry_up["version"], "0.2.0")
                upgraded = self.app.plugins.install_plugin_from_source("desktop-accent-theme", overwrite=True)
                self.assertEqual(upgraded["version"], "0.2.0")

                with urllib.request.urlopen(base + "/static/app.js", timeout=5) as r:
                    js = r.read().decode("utf-8")
                self.assertIn("applyActivePluginTheme", js)
                self.assertIn("ALLOWED_PLUGIN_THEME_TOKENS", js)
                self.assertIn("refreshPluginTheme", js)
                self.assertIn("updateStorePlugin", js)
                self.assertNotIn(".innerHTML", js)
            finally:
                srv.shutdown()
                srv.server_close()

    def test_dedicated_plugins_foundry_tab_and_settings_jump_ui(self) -> None:
        srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(HellGateRequestHandler, self.app))
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            base = f"http://127.0.0.1:{port}"
            with urllib.request.urlopen(base + "/", timeout=5) as r:
                html = r.read().decode("utf-8")
            for needle in (
                '<symbol id="i-plugins"',
                'id="nav-plugins" data-tab="plugins"',
                'href="#i-plugins"',
                'id="nav-plugins-count"',
                '<section class="section" id="tab-plugins">',
                'id="plg-architecture-card"',
                "How Hell'sGate Plugins, Store &amp; Community Work",
                'class="plg-workflow-grid"',
                "Store / + Add plugin",
                "AST &amp; archive pre-scan",
                "Isolated python -I subprocess",
                "SHA-256 Trust Pinning &amp; Live Capabilities",
                'id="plg-theme-card"',
                'id="plg-theme-body"',
                'id="settings-plugins-jump-card"',
                'id="btn-settings-open-plugins"',
                "Open Plugins &amp; Store -&gt;",
                'id="btn-settings-focus-registry"',
                'id="set-plugin-registry"',
            ):
                self.assertIn(needle, html)

            saved_cfg = save_settings(self.paths, {"dismissedGuides": ["overview", "plugins", "settings"]})
            self.assertEqual(saved_cfg["dismissedGuides"], ["overview", "plugins", "settings"])

            # Confirm #plugins-card lives inside #tab-plugins and NOT inside #tab-settings
            plugins_sec = html.split('<section class="section" id="tab-plugins">', 1)[1].split('<section class="section" id="tab-settings">', 1)[0]
            settings_sec = html.split('<section class="section" id="tab-settings">', 1)[1].split("</main>", 1)[0]
            self.assertIn('id="plugins-card"', plugins_sec)
            self.assertNotIn('id="plugins-card"', settings_sec)
            self.assertIn('id="settings-plugins-jump-card"', settings_sec)
            self.assertIn('id="set-plugin-registry"', settings_sec)

            with urllib.request.urlopen(base + "/static/app.js", timeout=5) as r:
                js = r.read().decode("utf-8")
            for needle in (
                'plugins: "Plugins"',
                '"plugins"',
                "Browse Store & install Desktop Accent Theme",
                "Trust & enable SHA-256 sandbox",
                "Scaffold & publish via Developer Kit",
                "renderPluginThemeCard",
                "renderSettingsPluginsJumpCard",
                "setPluginThemeMode",
                "togglePluginWithConfirm",
                "installStorePlugin",
                "btn-theme-mode-full",
                "btn-theme-mode-accent",
            ):
                self.assertIn(needle, js)
            self.assertNotIn(".innerHTML", js)

            with urllib.request.urlopen(base + "/static/styles.css", timeout=5) as r:
                css = r.read().decode("utf-8")
            for needle in (
                ".plg-workflow-grid",
                ".plg-wf-step",
                ".plg-theme-body",
                ".plg-theme-mode-seg",
                ".settings-jump-row",
            ):
                self.assertIn(needle, css)
        finally:
            srv.shutdown()
            srv.server_close()

    def test_agy_failover_status_reclaim_secret_service_and_http_api(self) -> None:
        from datetime import UTC, datetime, timedelta

        from hellgate.config import DEFAULT_SETTINGS, load_settings, save_settings

        # 1. Config defaults & clamping
        self.assertTrue(DEFAULT_SETTINGS["autoQuotaReclaimOnReset"])
        self.assertEqual(DEFAULT_SETTINGS["autoQuotaCheckIntervalSec"], 90)
        saved_cfg = save_settings(self.paths, {"autoQuotaCheckIntervalSec": 10, "autoQuotaReclaimOnReset": False})
        self.assertEqual(saved_cfg["autoQuotaCheckIntervalSec"], 30)
        self.assertFalse(saved_cfg["autoQuotaReclaimOnReset"])
        save_settings(self.paths, {"autoQuotaCheckIntervalSec": 90, "autoQuotaReclaimOnReset": True})

        # 2. Headless `account_name="auto"` uses `agy-cli-manager exec -- -p <prompt>`
        with mock.patch.object(self.app.platforms, "agy_manager_bin", return_value="/fake/agy-cli-manager"), \
             mock.patch.object(
                 self.app.platforms,
                 "list_platforms",
                 return_value=[
                     {
                         "id": "agy",
                         "label": "AGY",
                         "installed": True,
                         "available": True,
                         "connected": True,
                         "resolvedPath": "/fake/agy",
                         "binaryName": "agy",
                         "config": {},
                         "profiles": [{"name": "deepo", "source": "agy-cli-manager"}],
                     }
                 ],
             ):
            auto_argv, _ = self.app.platforms.build_exec_spec("agy", account_name="auto", mode="headless", prompt="autonomous task")
            self.assertEqual(auto_argv, ["/fake/agy-cli-manager", "exec", "--", "-p", "autonomous task"])

        # 3. agy_manager_status parses switch-mode, switch-policy, status, cooldown/reset/health/last_error & summary counts
        now = datetime.now(UTC)
        future_soon = (now + timedelta(minutes=25)).replace(microsecond=0).isoformat()
        future_later = (now + timedelta(hours=3)).replace(microsecond=0).isoformat()
        past_ts = (now - timedelta(minutes=5)).replace(microsecond=0).isoformat()

        state_box = {
            "active": "deepo",
            "switch_mode": "auto",
            "strategy": "balanced",
            "short_threshold": 10.0,
            "mbg_short": 0.0,
            "mbg_status": "cooldown",
            "mbg_health": "cooldown",
            "mbg_cooldown": future_soon,
            "mbg_reset": future_soon,
            "mbg_error": "Quota exhausted until reset",
            "deepo_short": 78.0,
            "deepo_reset": future_later,
            "auto_exit": 2,
            "auto_stdout": json.dumps({"event": "no-switch", "active": "deepo", "reason": "rule_not_matched"}) + "\n",
            "auto_stderr": "",
            "switch_rc": 0,
            "switch_stderr": "",
            "calls": [],
        }

        def fake_subproc(cmd, *args, **kwargs):
            state_box["calls"].append(list(cmd))
            sub = cmd[1] if len(cmd) > 1 else ""
            if sub == "list":
                payload = {
                    "active": state_box["active"],
                    "accounts": [
                        {
                            "name": "mbg",
                            "status": state_box["mbg_status"],
                            "enabled": True,
                            "plan_type": "Pro",
                            "identity": {"email": "pro@example.com"},
                            "usage_families": {"gemini": {"short": {"value": state_box["mbg_short"], "reset_at": state_box["mbg_reset"]}}},
                        },
                        {
                            "name": "deepo",
                            "status": "active",
                            "enabled": True,
                            "plan_type": "Free",
                            "identity": {"email": "free@example.com"},
                            "usage_families": {"gemini": {"short": {"value": state_box["deepo_short"], "reset_at": state_box["deepo_reset"]}}},
                        },
                    ],
                    "running_instances": [],
                }
                return mock.Mock(returncode=0, stdout=json.dumps(payload), stderr="")
            if sub == "switch-mode":
                if len(cmd) > 2 and cmd[2] in ("auto", "manual"):
                    state_box["switch_mode"] = cmd[2]
                return mock.Mock(returncode=0, stdout=json.dumps({"switch_mode": state_box["switch_mode"]}), stderr="")
            if sub == "switch-policy":
                if "--candidate-strategy" in cmd:
                    state_box["strategy"] = cmd[cmd.index("--candidate-strategy") + 1]
                if "--short-threshold" in cmd:
                    state_box["short_threshold"] = float(cmd[cmd.index("--short-threshold") + 1])
                pol = {
                    "candidate_strategy": state_box["strategy"],
                    "short_usage_threshold_percent": state_box["short_threshold"],
                    "family_thresholds": {"gemini": state_box["short_threshold"], "other": 10.0},
                }
                return mock.Mock(returncode=0, stdout=json.dumps(pol), stderr="")
            if sub == "status":
                snap = {
                    "active": state_box["active"],
                    "switch_mode": state_box["switch_mode"],
                    "accounts": {
                        "mbg": {
                            "enabled": True,
                            "status": state_box["mbg_status"],
                            "cooldown_until": state_box["mbg_cooldown"],
                            "reset_at": state_box["mbg_reset"],
                            "health_status": state_box["mbg_health"],
                            "last_error": state_box["mbg_error"],
                            "plan_type": "Pro",
                        },
                        "deepo": {
                            "enabled": True,
                            "status": "active",
                            "cooldown_until": None,
                            "reset_at": state_box["deepo_reset"],
                            "health_status": "healthy",
                            "last_error": None,
                            "plan_type": "Free",
                        },
                    },
                }
                return mock.Mock(returncode=0, stdout=json.dumps(snap), stderr="")
            if sub == "auto":
                return mock.Mock(returncode=state_box["auto_exit"], stdout=state_box["auto_stdout"], stderr=state_box["auto_stderr"])
            if sub == "switch":
                target_acct = cmd[2] if len(cmd) > 2 else ""
                if state_box["switch_rc"] != 0:
                    return mock.Mock(returncode=state_box["switch_rc"], stdout="", stderr=state_box["switch_stderr"])
                state_box["active"] = target_acct
                return mock.Mock(returncode=0, stdout=f"switched: {target_acct}\n", stderr="")
            if sub == "refresh-usage":
                return mock.Mock(returncode=0, stdout="{}", stderr="")
            if sub == "doctor":
                return mock.Mock(returncode=0, stdout=json.dumps({"ok": True, "problems": 0, "checks": []}), stderr="")
            if sub == "share-history":
                return mock.Mock(returncode=0, stdout=json.dumps({"links_needed": 0, "chats_to_copy": 0}), stderr="")
            return mock.Mock(returncode=0, stdout="{}", stderr="")

        with mock.patch.object(self.app.platforms, "agy_manager_bin", return_value="/fake/agy-cli-manager"), \
             mock.patch("hellgate.platforms.subprocess.run", side_effect=fake_subproc):
            st = self.app.platforms.agy_manager_status(include_doctor=False)
            self.assertTrue(st["available"])
            self.assertEqual(st["switchMode"], "auto")
            self.assertEqual(st["candidateStrategy"], "balanced")
            self.assertEqual(st["exhaustedCount"], 1)
            self.assertEqual(st["readyCount"], 1)
            self.assertEqual(st["nextResetAccount"], "mbg")
            self.assertEqual(st["nextResetAt"], future_soon)
            mbg_row = next(a for a in st["accounts"] if a["name"] == "mbg")
            self.assertEqual(mbg_row["health_status"], "cooldown")
            self.assertEqual(mbg_row["last_error"], "Quota exhausted until reset")

            # 4. set_agy_failover validation & subprocess invocation
            with self.assertRaises(ValueError):
                self.app.platforms.set_agy_failover(mode="invalid")
            with self.assertRaises(ValueError):
                self.app.platforms.set_agy_failover(strategy="unknown-strat")

            res_set = self.app.platforms.set_agy_failover(
                mode="manual",
                strategy="highest-short",
                short_threshold=15.0,
                reclaim_on_reset=False,
            )
            self.assertEqual(res_set["agy"]["switchMode"], "manual")
            self.assertEqual(res_set["agy"]["candidateStrategy"], "highest-short")
            self.assertEqual(res_set["agy"]["shortThreshold"], 15.0)
            self.assertFalse(load_settings(self.paths)["autoQuotaReclaimOnReset"])

            # 5. reconcile_agy_failover: reset reclaim when reclaim_on_reset=False stays on Free backup
            state_box["mbg_short"] = 100.0
            state_box["mbg_status"] = "standby"
            state_box["mbg_health"] = "healthy"
            state_box["mbg_cooldown"] = past_ts
            state_box["mbg_reset"] = future_later
            state_box["mbg_error"] = None
            state_box["switch_mode"] = "auto"
            self.app.platforms.set_agy_failover(mode="auto", reclaim_on_reset=False)
            rec_no_reclaim = self.app.platforms.reconcile_agy_failover(force_refresh=False)
            self.assertTrue(rec_no_reclaim["ok"])
            self.assertFalse(rec_no_reclaim["reclaimed"])
            self.assertEqual(rec_no_reclaim["agy"]["active"], "deepo")

            # 6. Enable reclaim_on_reset=True -> reclaims freshly reset Pro account `mbg`
            self.app.platforms.set_agy_failover(reclaim_on_reset=True)
            rec_reclaim = self.app.platforms.reconcile_agy_failover(force_refresh=False)
            self.assertTrue(rec_reclaim["ok"])
            self.assertTrue(rec_reclaim["reclaimed"])
            self.assertTrue(rec_reclaim["switched"])
            self.assertEqual(rec_reclaim["action"], "reclaimed")
            self.assertEqual(rec_reclaim["to"], "mbg")
            self.assertEqual(rec_reclaim["agy"]["active"], "mbg")

            # 7. Secret Service lock refusal handled gracefully without crashing
            state_box["active"] = "deepo"
            state_box["switch_rc"] = 2
            state_box["switch_stderr"] = (
                "error: Refusing to switch the Linux Secret Service credential while agy is running. "
                "Close independent or unverified agy sessions and retry."
            )
            rec_locked = self.app.platforms.reconcile_agy_failover(force_refresh=True)
            self.assertTrue(rec_locked["ok"])
            self.assertTrue(rec_locked["secretServiceLocked"])
            self.assertTrue(rec_locked["deferred"])
            self.assertFalse(rec_locked["switched"])
            self.assertEqual(rec_locked["action"], "deferred_secret_service_lock")

            # 8. Background watcher skips automatically in test runner unless forced
            self.assertFalse(self.app.start_failover_loop())
            self.assertTrue(self.app.start_failover_loop(interval_sec=30, force_enable=True))
            self.app.stop_failover_loop()

            # 9. HTTP POST /api/agents/failover integration
            state_box["switch_rc"] = 0
            state_box["switch_stderr"] = ""
            srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(HellGateRequestHandler, self.app))
            port = srv.server_address[1]
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            try:
                base = f"http://127.0.0.1:{port}"

                def post_failover(payload: dict):
                    req = urllib.request.Request(
                        base + "/api/agents/failover",
                        data=json.dumps(payload).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    with urllib.request.urlopen(req, timeout=5) as r:
                        return r.status, json.loads(r.read().decode("utf-8"))

                code, http_res = post_failover(
                    {
                        "mode": "auto",
                        "strategy": "round-robin",
                        "shortThreshold": 12,
                        "reclaimOnReset": True,
                        "checkIntervalSec": 60,
                        "checkNow": True,
                    }
                )
                self.assertEqual(code, 200)
                self.assertTrue(http_res["ok"])
                self.assertEqual(http_res["agy"]["candidateStrategy"], "round-robin")
                self.assertEqual(http_res["settings"]["autoQuotaCheckIntervalSec"], 60)
                self.assertTrue(http_res["reconcile"]["reclaimed"])
                self.assertEqual(http_res["agy"]["active"], "mbg")

                with self.assertRaises(urllib.error.HTTPError) as bad_req:
                    post_failover({"mode": "bogus"})
                self.assertEqual(bad_req.exception.code, 400)
                bad_req.exception.close()

                with urllib.request.urlopen(base + "/static/app.js", timeout=5) as r:
                    js = r.read().decode("utf-8")
                for marker in (
                    "buildAgyFailoverBar",
                    "agy-failover-mode-btn",
                    "agy-failover-strategy",
                    "agy-reclaim-reset-btn",
                    "btn-agy-failover-check",
                    "agy-next-reset-pill",
                    "/api/agents/failover",
                ):
                    self.assertIn(marker, js)
                self.assertNotIn(".innerHTML", js)
            finally:
                srv.shutdown()
                srv.server_close()

    def test_wiki_sdk_and_hellsgate_skill_alignment(self) -> None:
        from hellgate.plugins import ALLOWED_THEME_TOKENS, PLUGIN_ID_RE, VALID_PERMISSIONS

        root = Path(__file__).resolve().parents[1]
        sdk_doc = (root / "docs" / "PLUGIN_SDK.md").read_text(encoding="utf-8")
        wiki_kit = (root / "docs" / "wiki" / "Plugin-Development-Kit.md").read_text(encoding="utf-8")
        wiki_home = (root / "docs" / "wiki" / "Home.md").read_text(encoding="utf-8")
        wiki_sidebar = (root / "docs" / "wiki" / "_Sidebar.md").read_text(encoding="utf-8")
        wiki_store = (root / "docs" / "wiki" / "Plugin-Store-and-Distribution.md").read_text(encoding="utf-8")
        wiki_dir = (root / "docs" / "wiki" / "Community-Plugins-Directory.md").read_text(encoding="utf-8")
        wiki_install = (root / "docs" / "wiki" / "Getting-Started-and-Install.md").read_text(encoding="utf-8")
        wiki_arch = (root / "docs" / "wiki" / "Docs-and-Architecture.md").read_text(encoding="utf-8")
        skill_md = (root / "src" / "hellgate" / "skills" / "hellsgate" / "SKILL.md").read_text(encoding="utf-8")
        skill_ref = (root / "src" / "hellgate" / "skills" / "hellsgate" / "references" / "plugin-and-api.md").read_text(encoding="utf-8")

        for perm in VALID_PERMISSIONS:
            self.assertIn(perm, sdk_doc)
            self.assertIn(perm, wiki_kit)
            self.assertIn(perm, skill_md)
            self.assertIn(perm, skill_ref)

        for tok in ALLOWED_THEME_TOKENS:
            self.assertIn(tok, sdk_doc)
            self.assertIn(tok, wiki_kit)
            self.assertIn(tok, skill_ref)

        reg = json.loads((root / "src" / "hellgate" / "data" / "plugin_registry.json").read_text(encoding="utf-8"))
        for item in reg["plugins"]:
            self.assertIn(item["id"], wiki_dir)

        for doc in (wiki_home, wiki_store, wiki_install, wiki_arch):
            self.assertIn("#plugins", doc)
        self.assertIn("https://madboy11.github.io/Hells-Gate/", wiki_home)
        self.assertIn("https://madboy11.github.io/Hells-Gate/", wiki_sidebar)
        self.assertIn("website/", wiki_home)
        self.assertIn("/api/agents/failover", wiki_arch)

        self.assertIn(PLUGIN_ID_RE.pattern, skill_md)
        self.assertIn(PLUGIN_ID_RE.pattern, skill_ref)
        for marker in ("#plugins", "ui:theme", "desktop-accent-theme", "/api/plugins/theme-mode", "website/"):
            self.assertIn(marker, skill_md)
        for marker in ("/api/plugins/theme-mode", "/api/agents/failover", "ui:theme"):
            self.assertIn(marker, skill_ref)

        faq_doc = (root / "docs" / "FAQ.md").read_text(encoding="utf-8")
        comm_doc = (root / "docs" / "COMMUNITY.md").read_text(encoding="utf-8")
        wiki_faq = (root / "docs" / "wiki" / "FAQ.md").read_text(encoding="utf-8")
        wiki_comm = (root / "docs" / "wiki" / "Community-and-Discord.md").read_text(encoding="utf-8")
        for doc in (faq_doc, wiki_faq):
            self.assertIn("hello-hellgate-plugin", doc)
            self.assertIn("desktop-accent-theme", doc)
            self.assertIn("hellsgate", doc)
        for doc in (comm_doc, wiki_comm):
            self.assertIn("Discord", doc)
            self.assertIn("registry/community-plugins.json", doc)
        self.assertIn("/FAQ", wiki_sidebar)
        self.assertIn("/Community-and-Discord", wiki_sidebar)

    def test_project_website_assets_portal_and_pages_workflow(self) -> None:
        root = Path(__file__).resolve().parents[1]
        website = root / "website"

        chk_gen = subprocess.run(
            [sys.executable, str(root / "scripts" / "build_website.py"), "--check"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(chk_gen.returncode, 0, f"build_website.py --check failed: {chk_gen.stderr}{chk_gen.stdout}")

        required_files = (
            ".nojekyll",
            "index.html",
            "styles.css",
            "app.js",
            "assets/search-index.js",
            "assets/community-plugins.json",
            "assets/fonts/ibm-plex-sans-latin.woff2",
            "assets/fonts/newsreader-latin.woff2",
            "assets/brand/hellsgate-app-icon.svg",
            "assets/media/hero-overview.png",
            "assets/media/commands-dict.png",
            "assets/media/plugins-store.png",
            "assets/media/agents-keys.png",
            "assets/media/vault-graph.png",
            "plugins/index.html",
            "faq/index.html",
            "community/index.html",
            "docs/index.html",
            "docs/installation.html",
            "docs/studio-rooms.html",
            "docs/command-center.html",
            "docs/agents-failover.html",
            "docs/plugin-sdk.html",
            "docs/security.html",
            "docs/cli-and-api.html",
            "docs/troubleshooting.html",
        )
        for rel in required_files:
            self.assertTrue((website / rel).exists(), f"Missing website artifact: {rel}")

        home_html = (website / "index.html").read_text(encoding="utf-8")
        self.assertIn('<html lang="en" data-type="software">', home_html)
        self.assertIn('<meta name="page-type" content="software">', home_html)
        self.assertIn("Built by MadBoy11", home_html)
        self.assertIn("https://buymeacoffee.com/Madboy11", home_html)
        for shot_label in ("Overview", "Command &amp; Terminal Help Center", "Plugins &amp; Store", "Agents &amp; Keys", "Knowledge Graph"):
            self.assertIn(shot_label, home_html)
        for home_link in ('href="./docs/index.html"', 'href="./plugins/index.html"', 'href="./faq/index.html"', 'href="./community/index.html"'):
            self.assertIn(home_link, home_html)
        # Primary header nav links stay inside the multi-page portal rather than redirecting to GitHub Wiki
        nav_block = home_html.split('<nav class="site-nav"', 1)[1].split("</nav>", 1)[0]
        self.assertNotIn("/wiki", nav_block)

        plugins_html = (website / "plugins" / "index.html").read_text(encoding="utf-8")
        for m in ('id="store-grid"', 'id="store-builder"', 'id="btab-manifest"', 'id="btab-python"'):
            self.assertIn(m, plugins_html)
        faq_html = (website / "faq" / "index.html").read_text(encoding="utf-8")
        for m in ('id="faq-search"', 'id="faq-cat-filters"', 'id="faq-list"'):
            self.assertIn(m, faq_html)
        comm_html = (website / "community" / "index.html").read_text(encoding="utf-8")
        self.assertIn("Discord Server Setup Blueprint", comm_html)

        # Verify all HTML pages resolve internal href/src targets cleanly and include Cmd+K search
        attr_re = re.compile(r'(?:href|src)="([^"]+)"')
        for html_file in sorted(website.rglob("*.html")):
            text = html_file.read_text(encoding="utf-8")
            self.assertIn('id="cmdk-dialog"', text, f"Missing Cmd+K dialog in {html_file.name}")
            self.assertIn('id="btn-open-search"', text, f"Missing Search trigger in {html_file.name}")
            for match in attr_re.finditer(text):
                raw_target = match.group(1)
                if raw_target.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                target_path = urllib.parse.unquote(raw_target.split("#", 1)[0])
                if not target_path:
                    continue
                resolved = (html_file.parent / target_path).resolve()
                self.assertTrue(resolved.exists(), f"Broken website link in {html_file.relative_to(website)}: {raw_target}")

        css = (website / "styles.css").read_text(encoding="utf-8")
        for token in ("#0c0b0b", "#121010", "#191716", "#efeae4", "#ea622c", "IBM Plex Sans", "Newsreader", "prefers-reduced-motion"):
            self.assertIn(token, css)

        js = (website / "app.js").read_text(encoding="utf-8")
        idx_js = (website / "assets" / "search-index.js").read_text(encoding="utf-8")
        self.assertNotIn(".innerHTML", js)
        self.assertNotIn(".innerHTML", idx_js)
        self.assertIn("FALLBACK_COMMUNITY_REGISTRY", js)
        self.assertIn("PACK_DETAILS", js)
        self.assertIn("BUILDER_FILES", js)
        self.assertIn("FAQ_ITEMS", js)
        self.assertIn("HELLSGATE_SEARCH_INDEX", idx_js)
        self.assertIn("./assets/media/plugins-store.png", js)
        for doc_slug in ("docs/index.html", "docs/installation.html", "docs/studio-rooms.html", "docs/command-center.html", "docs/agents-failover.html", "docs/plugin-sdk.html", "docs/cli-and-api.html", "docs/security.html", "docs/troubleshooting.html"):
            self.assertIn(doc_slug, idx_js)

        reg_src = json.loads((root / "registry" / "community-plugins.json").read_text(encoding="utf-8"))
        reg_web = json.loads((website / "assets" / "community-plugins.json").read_text(encoding="utf-8"))
        self.assertEqual(reg_src, reg_web)
        self.assertEqual(len(reg_web["plugins"]), 5)

        pages_yml = (root / ".github" / "workflows" / "pages.yml").read_text(encoding="utf-8")
        self.assertRegex(pages_yml, r"actions/upload-pages-artifact@v\d+")
        self.assertRegex(pages_yml, r"actions/deploy-pages@v\d+")
        self.assertIn("/pages", pages_yml)

        # Single-source-of-truth drift guards across docs, skills & website
        from hellgate.plugins import ALLOWED_THEME_TOKENS

        faq_md_count = len(re.findall(r"^### ", (root / "docs" / "FAQ.md").read_text(encoding="utf-8"), re.M))
        faq_js_count = len(re.findall(r'id:\s*"faq-', js))
        self.assertEqual(faq_md_count, faq_js_count, "docs/FAQ.md and website/app.js FAQ_ITEMS drifted out of sync")
        self.assertIn(f"{faq_md_count} Answers", home_html)
        self.assertIn(f"{len(ALLOWED_THEME_TOKENS)} allowlisted CSS tokens", plugins_html)
        self.assertNotIn("13 allowlisted CSS tokens", plugins_html)
        for meta_tag in ('property="og:title"', 'property="og:image"', 'name="twitter:card"', "TERMS.md", "Apache-2.0"):
            self.assertIn(meta_tag, home_html)
        for ref_doc in (
            root / "docs" / "cli.md",
            root / "docs" / "wiki" / "Docs-and-Architecture.md",
            root / "src" / "hellgate" / "skills" / "hellsgate" / "SKILL.md",
        ):
            txt = ref_doc.read_text(encoding="utf-8")
            self.assertIn("report list", txt)
            self.assertIn("submit", txt)
            self.assertIn("terms", txt)

    def test_docs_alignment_and_showcase_media_parity(self) -> None:
        root = Path(__file__).resolve().parents[1]

        # Showcase media exists and matches website/assets/media/ copies byte-for-byte
        docs_media = root / "docs" / "media"
        web_media = root / "website" / "assets" / "media"
        self.assertTrue((docs_media / "plugins-store.png").is_file())
        for png in docs_media.glob("*.png"):
            web_copy = web_media / png.name
            self.assertTrue(web_copy.is_file(), f"Missing website media mirror: {png.name}")
            self.assertEqual(png.read_bytes(), web_copy.read_bytes(), f"Stale website media mirror: {png.name}")

        # Root & docs guides reference Phase 2 features consistently
        readme = (root / "README.md").read_text(encoding="utf-8")
        changelog = (root / "CHANGELOG.md").read_text(encoding="utf-8")
        docs_readme = (root / "docs" / "README.md").read_text(encoding="utf-8")
        ui_ux = (root / "docs" / "ui-ux.md").read_text(encoding="utf-8")
        structure = (root / "docs" / "structure.md").read_text(encoding="utf-8")
        cli_doc = (root / "docs" / "cli.md").read_text(encoding="utf-8")
        roadmap = (root / "docs" / "roadmap.md").read_text(encoding="utf-8")
        gh_setup = (root / "docs" / "GITHUB_SETUP.md").read_text(encoding="utf-8")

        for doc in (readme, changelog, docs_readme, ui_ux, structure, cli_doc, roadmap, gh_setup):
            self.assertIn("#plugins", doc)
            self.assertIn("ui:theme", doc)
        for doc in (readme, changelog, docs_readme, structure, roadmap, gh_setup):
            self.assertIn("https://madboy11.github.io/Hells-Gate/", doc)
            self.assertIn("desktop-accent-theme", doc)
        self.assertIn("docs/media/plugins-store.png", readme)
        self.assertIn("website/", readme)
        self.assertIn("pages.yml", gh_setup)
        self.assertIn("N/24", ui_ux)

        # Validate relative Markdown links and media references across docs and root guides
        link_re = re.compile(r'\[[^\]]*\]\(([^)]+)\)|(?:src|srcset)="([^"]+\.(?:png|webp|jpg|jpeg|svg|gif))"')
        md_files = list(root.glob("*.md")) + list((root / "docs").rglob("*.md")) + [root / "examples" / "hello-hellgate-plugin" / "README.md"]
        broken: list[tuple[str, str]] = []
        for md in md_files:
            text = md.read_text(encoding="utf-8", errors="replace")
            text = re.sub(r"```[\s\S]*?```", "", text)
            text = re.sub(r"`[^`\n]+`", "", text)
            for m in link_re.finditer(text):
                target = (m.group(1) or m.group(2) or "").strip()
                if not target or target.startswith(("http://", "https://", "mailto:", "#", "obsidian://")):
                    continue
                path_part = target.split("#", 1)[0].split(" ", 1)[0].strip()
                if not path_part:
                    continue
                path_part = urllib.parse.unquote(path_part)
                candidate = (root / path_part.lstrip("/")) if path_part.startswith("/") else (md.parent / path_part)
                if not candidate.exists():
                    broken.append((str(md.relative_to(root)), target))
        self.assertEqual(broken, [])

    def test_one_command_installers_and_cli_auto_start_daemon(self) -> None:
        from hellgate import service as hg_service

        root = Path(__file__).resolve().parents[1]
        sh_script = root / "scripts" / "install.sh"
        ps_script = root / "scripts" / "install.ps1"
        self.assertTrue(sh_script.is_file())
        self.assertTrue(ps_script.is_file())
        if os.name != "nt":
            self.assertTrue(os.access(sh_script, os.X_OK), "scripts/install.sh must be executable")
            if shutil.which("bash"):
                chk = subprocess.run(["bash", "-n", str(sh_script)], capture_output=True, text=True, check=False)
                self.assertEqual(chk.returncode, 0, f"bash -n failed: {chk.stderr}")

        sh_txt = sh_script.read_text(encoding="utf-8")
        self.assertNotIn("\r\n", sh_txt, "scripts/install.sh must use LF line endings")
        for marker in (
            "hellsgate",
            "--from",
            "--with-agy-manager",
            "--no-agy-manager",
            "--no-open",
            "--no-service",
            "--host",
            "--port",
            "https://astral.sh/uv/install.sh",
            "uv python install 3.12",
            "uv tool install --force",
            "install-service",
            "skills install",
            "/api/health",
            "archive/refs/heads/main.tar.gz",
        ):
            self.assertIn(marker, sh_txt)

        ps_txt = ps_script.read_text(encoding="utf-8")
        for marker in (
            "hellsgate",
            "param(",
            "[string]$From",
            "[switch]$WithAgyManager",
            "[switch]$NoAgyManager",
            "[switch]$NoOpen",
            "[switch]$NoService",
            "[string]$BindHost",
            "[int]$Port",
            "https://astral.sh/uv/install.ps1",
            "python install 3.12",
            "tool install --force",
            "SetEnvironmentVariable",
            "install-service",
            "skills install",
            "/api/health",
            "Expand-Archive",
        ):
            self.assertIn(marker, ps_txt)

        # is_service_healthy handles 200 OK, mismatched apps, and connection errors
        class _FakeResp:
            def __init__(self, status: int, body: dict[str, object]) -> None:
                self.status = status
                self._raw = json.dumps(body).encode("utf-8")

            def read(self) -> bytes:
                return self._raw

            def __enter__(self) -> _FakeResp:
                return self

            def __exit__(self, *_args: object) -> None:
                return None

        with mock.patch.object(hg_service.urllib.request, "urlopen", return_value=_FakeResp(200, {"ok": True, "app": "Hell'sGate"})):
            self.assertTrue(hg_service.is_service_healthy("0.0.0.0", 8765))
        with mock.patch.object(hg_service.urllib.request, "urlopen", return_value=_FakeResp(200, {"ok": True, "app": "Other"})):
            self.assertFalse(hg_service.is_service_healthy("127.0.0.1", 8765))
        with mock.patch.object(hg_service.urllib.request, "urlopen", side_effect=OSError("refused")):
            self.assertFalse(hg_service.is_service_healthy("127.0.0.1", 8765))

        # 1) Already healthy -> skips install_service & detached spawn
        with mock.patch.object(hg_service, "is_service_healthy", return_value=True), \
             mock.patch.object(hg_service, "install_service") as m_inst, \
             mock.patch.object(hg_service, "_spawn_detached_server") as m_det:
            res = hg_service.ensure_service_running("127.0.0.1", 8765)
            self.assertEqual(res["status"], "already-running")
            m_inst.assert_not_called()
            m_det.assert_not_called()

        # 2) Unreachable -> runs install_service & polls health cleanly
        with mock.patch.object(hg_service, "is_service_healthy", side_effect=[False, True]), \
             mock.patch.object(hg_service, "install_service", return_value="ok") as m_inst, \
             mock.patch.object(hg_service, "_spawn_detached_server") as m_det:
            res = hg_service.ensure_service_running("127.0.0.1", 8765, timeout=2.0)
            self.assertEqual(res, {"ok": True, "status": "started", "method": "service"})
            m_inst.assert_called_once_with(host="127.0.0.1", port=8765)
            m_det.assert_not_called()

        # 3) Headless/D-Bus failure -> falls back to detached background server (POSIX start_new_session & Windows DETACHED_PROCESS)
        with mock.patch.object(hg_service, "is_service_healthy", side_effect=[False, True]), \
             mock.patch.object(hg_service, "install_service", side_effect=RuntimeError("no systemd dbus")), \
             mock.patch.object(hg_service.subprocess, "Popen") as m_popen, \
             mock.patch.object(hg_service, "_is_windows", return_value=False):
            res = hg_service.ensure_service_running("127.0.0.1", 8765, timeout=2.0)
            self.assertEqual(res, {"ok": True, "status": "started", "method": "detached"})
            self.assertTrue(m_popen.call_args.kwargs.get("start_new_session"))

        with mock.patch.object(hg_service.subprocess, "Popen") as m_popen, \
             mock.patch.object(hg_service, "_is_windows", return_value=True):
            hg_service._spawn_detached_server("127.0.0.1", 8799, root=str(self.root))
            flags = m_popen.call_args.kwargs.get("creationflags", 0)
            self.assertTrue(flags & getattr(hg_service.subprocess, "CREATE_NO_WINDOW", 0x08000000))
            self.assertTrue(flags & getattr(hg_service.subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200))
            self.assertFalse(flags & getattr(hg_service.subprocess, "DETACHED_PROCESS", 0x00000008))
            self.assertIn("--root", m_popen.call_args[0][0])

        # 3b) Windows detached server with root=None skips hellsgate.exe shim and uses pythonw.exe (no cmd window)
        with tempfile.TemporaryDirectory() as td_py:
            py_dir = Path(td_py)
            fake_py = py_dir / "python.exe"
            fake_pyw = py_dir / "pythonw.exe"
            fake_py.write_bytes(b"")
            fake_pyw.write_bytes(b"")
            with mock.patch.object(hg_service, "_is_windows", return_value=True), \
                 mock.patch.object(hg_service.sys, "executable", str(fake_py)), \
                 mock.patch.object(hg_service.shutil, "which", return_value=r"C:\Users\demo\.local\bin\hellsgate.exe"), \
                 mock.patch.object(hg_service.subprocess, "Popen") as m_popen:
                hg_service._spawn_detached_server("127.0.0.1", 8765)
                argv = m_popen.call_args[0][0]
                self.assertEqual(argv[:3], [str(fake_pyw), "-m", "hellgate"])
                self.assertEqual(argv[3:], ["serve", "--host", "127.0.0.1", "--port", "8765"])
                flags = m_popen.call_args.kwargs.get("creationflags", 0)
                self.assertTrue(flags & 0x08000000)  # CREATE_NO_WINDOW
                self.assertTrue(flags & 0x00000200)  # CREATE_NEW_PROCESS_GROUP
                self.assertFalse(flags & 0x00000008)  # never DETACHED_PROCESS

            # Versioned Microsoft Store style python3.12.exe -> pythonw3.12.exe
            fake_py_ver = py_dir / "python3.12.exe"
            fake_pyw_ver = py_dir / "pythonw3.12.exe"
            fake_py_ver.write_bytes(b"")
            fake_pyw_ver.write_bytes(b"")
            fake_pyw.unlink()
            with mock.patch.object(hg_service, "_is_windows", return_value=True), \
                 mock.patch.object(hg_service.sys, "executable", str(fake_py_ver)):
                self.assertEqual(hg_service._windows_pythonw_bin(), str(fake_pyw_ver))

            # Fallback when no pythonw.exe exists still uses sys.executable -m hellgate (protected by CREATE_NO_WINDOW)
            fake_pyw_ver.unlink()
            with mock.patch.object(hg_service, "_is_windows", return_value=True), \
                 mock.patch.object(hg_service.sys, "executable", str(fake_py)), \
                 mock.patch.object(hg_service.shutil, "which", return_value=r"C:\Users\demo\.local\bin\hellsgate.exe"):
                argv_fb = hg_service._hellgate_exec_argv("127.0.0.1", 8765, gui_python=True)
                self.assertEqual(argv_fb[:3], [str(fake_py), "-m", "hellgate"])

            # Non-GUI (Linux/macOS systemd/LaunchAgent) still prefers hellsgate CLI binary
            with mock.patch.object(hg_service, "_is_windows", return_value=False), \
                 mock.patch.object(hg_service.shutil, "which", return_value="/usr/local/bin/hellsgate"):
                self.assertEqual(
                    hg_service._hellgate_exec_argv("127.0.0.1", 8765, gui_python=True),
                    ["/usr/local/bin/hellsgate", "serve", "--host", "127.0.0.1", "--port", "8765"],
                )

        # 4) Custom --root never calls install_service (protects personal service/DB)
        with mock.patch.object(hg_service, "is_service_healthy", side_effect=[False, True]), \
             mock.patch.object(hg_service, "install_service") as m_inst, \
             mock.patch.object(hg_service, "_spawn_detached_server") as m_det:
            res = hg_service.ensure_service_running("127.0.0.1", 8765, root=str(self.root), timeout=2.0)
            self.assertEqual(res["method"], "detached")
            m_inst.assert_not_called()
            m_det.assert_called_once_with("127.0.0.1", 8765, root=str(self.root))

        # 5) hellgate open & toggle invoke ensure_service_running cleanly unless --no-auto-start
        with mock.patch.object(cli, "ensure_service_running", return_value={"ok": True}) as m_ens, \
             mock.patch.object(cli, "open_webapp", return_value="brave") as m_open, \
             mock.patch.object(cli, "toggle_webapp", return_value="reopened") as m_tog, \
             mock.patch("sys.stdout"):
            self.assertEqual(cli.main(["open"]), 0)
            m_ens.assert_called_once_with("127.0.0.1", 8765, root=None, allow_install_service=True)
            if os.name == "nt":
                m_tog.assert_called_once()
                self.assertFalse(m_tog.call_args.kwargs.get("minimize_if_active", True))
                m_tog.reset_mock()
            else:
                m_open.assert_called_once()

            m_ens.reset_mock()
            self.assertEqual(cli.main(["--root", str(self.root), "toggle"]), 0)
            m_ens.assert_called_once_with("127.0.0.1", 8765, root=str(self.root), allow_install_service=False)
            m_tog.assert_called_once()

            m_ens.reset_mock()
            self.assertEqual(cli.main(["--root", str(self.root), "open", "--no-auto-start"]), 0)
            self.assertEqual(cli.main(["--root", str(self.root), "toggle", "--no-auto-start"]), 0)
            m_ens.assert_not_called()

        # 6) Website install tabs & docs advertise 1-command auto-setup cleanly
        web_html = (root / "website" / "index.html").read_text(encoding="utf-8")
        web_js = (root / "website" / "app.js").read_text(encoding="utf-8")
        for label in ("One-line (Auto)", "Windows (PS)", "scripts/install.sh"):
            self.assertIn(label, web_html)
        for js_marker in ("scripts/install.sh", "scripts/install.ps1"):
            self.assertIn(js_marker, web_js)
        for doc_rel in ("README.md", "docs/installation.md", "docs/wiki/Home.md", "docs/wiki/Getting-Started-and-Install.md", "src/hellgate/skills/hellsgate/SKILL.md"):
            doc_txt = (root / doc_rel).read_text(encoding="utf-8")
            self.assertIn("scripts/install.sh", doc_txt, f"Missing install.sh in {doc_rel}")
            self.assertIn("scripts/install.ps1", doc_txt, f"Missing install.ps1 in {doc_rel}")

    def test_cli_command_name_standardized_to_hellsgate(self) -> None:
        from hellgate import service as hg_service
        from hellgate.plugins import scaffold_plugin

        root = Path(__file__).resolve().parents[1]

        # 1) pyproject.toml lists hellsgate FIRST and retains hellgate as compatibility alias
        pyproject = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
        scripts = pyproject["project"]["scripts"]
        self.assertEqual(list(scripts.keys()), ["hellsgate", "hellgate"])
        self.assertEqual(scripts["hellsgate"], "hellgate.cli:main")
        self.assertEqual(scripts["hellgate"], "hellgate.cli:main")

        # 2) CLI parser & service exec helper prefer hellsgate cleanly
        self.assertEqual(cli.build_parser().prog, "hellsgate")
        buf_help = io.StringIO()
        with contextlib.redirect_stdout(buf_help), self.assertRaises(SystemExit):
            cli.main(["--help"])
        self.assertIn("usage: hellsgate", buf_help.getvalue())

        with mock.patch.object(hg_service.shutil, "which", side_effect=lambda name: f"/usr/local/bin/{name}"):
            self.assertEqual(hg_service._hellgate_exec_argv("127.0.0.1", 8765)[0], "/usr/local/bin/hellsgate")
        with mock.patch.object(
            hg_service.shutil,
            "which",
            side_effect=lambda name: "/usr/local/bin/hellgate" if name == "hellgate" else None,
        ):
            self.assertEqual(hg_service._hellgate_exec_argv("127.0.0.1", 8765)[0], "/usr/local/bin/hellgate")

        # 3) Scaffolded plugin, bundled example pack & commands dictionary use hellsgate commands
        with tempfile.TemporaryDirectory() as td_plug:
            plug_dir = scaffold_plugin(Path(td_plug), "sample-ops-pack", name="Sample Ops Pack")
            self.assertIn("hellsgate plugin validate", (plug_dir / "plugin.py").read_text(encoding="utf-8"))
            self.assertIn("hellsgate plugin init", (plug_dir / "README.md").read_text(encoding="utf-8"))
            self.assertIn("hellsgate plugin validate", (plug_dir / "README.md").read_text(encoding="utf-8"))

        ex_plug = root / "examples" / "hello-hellgate-plugin"
        self.assertIn("hellsgate plugin validate", (ex_plug / "plugin.py").read_text(encoding="utf-8"))
        self.assertIn("hellsgate plugin init", (ex_plug / "README.md").read_text(encoding="utf-8"))
        pack_plug = root / "src" / "hellgate" / "data" / "plugin_packs" / "hello-hellgate-plugin"
        self.assertIn("hellsgate plugin validate", (pack_plug / "plugin.py").read_text(encoding="utf-8"))

        cmds_dict = json.loads((root / "src" / "hellgate" / "data" / "commands_dictionary.json").read_text(encoding="utf-8"))
        cli_entry = next(c for c in cmds_dict if c["id"] == "cli-hellgate")
        self.assertIn("hellsgate doctor", cli_entry["linux"])
        self.assertIn("hellsgate toggle", cli_entry["windowsCmd"])

        # 4) Website, README, Wiki, docs, installers & bundled skills showcase hellsgate without stale `hellgate <subcmd>` examples
        plugins_html = (root / "website" / "plugins" / "index.html").read_text(encoding="utf-8")
        sdk_html = (root / "website" / "docs" / "plugin-sdk.html").read_text(encoding="utf-8")
        web_js = (root / "website" / "app.js").read_text(encoding="utf-8")
        self.assertIn("hellsgate plugin init", plugins_html)
        self.assertIn("hellsgate plugin init", sdk_html)
        self.assertIn("hellsgate open", web_js)
        self.assertIn("hellsgate plugin install ", web_js)

        stale_cli_re = re.compile(
            r"\bhellgate\s+(?:serve|open|toggle|doctor|install-service|uninstall-service|migrate|agent|cmd|plugin|skills|report|key|study|--root|--help)\b"
        )
        check_files = [
            root / "README.md",
            root / "CHANGELOG.md",
            root / "NOTICE",
            root / "WORKFLOWS.md",
            root / "scripts" / "install.sh",
            root / "scripts" / "install.ps1",
            root / "scripts" / "build_website.py",
            root / "scripts" / "site_content.py",
            *sorted((root / "website").rglob("*.html")),
            root / "website" / "app.js",
            ex_plug / "plugin.py",
            ex_plug / "README.md",
            pack_plug / "plugin.py",
            *sorted((root / "docs").rglob("*.md")),
            *sorted((root / "src" / "hellgate" / "skills" / "hellsgate").rglob("*.md")),
            root / "src" / "hellgate" / "skills" / "hyprland-rice" / "SKILL.md",
            root / "src" / "hellgate" / "skills" / "linux-wayland-rice" / "SKILL.md",
        ]
        stale_hits: list[str] = []
        for path in check_files:
            txt = path.read_text(encoding="utf-8")
            # Allow explicit `python -m hellgate <subcmd>` module examples and explicit compatibility-alias notes
            cleaned = re.sub(r"python3?\s+-m\s+hellgate\b", "PYTHON_M_HELLGATE", txt)
            cleaned = "\n".join(line for line in cleaned.splitlines() if "compatibility alias" not in line)
            m = stale_cli_re.search(cleaned)
            if m:
                stale_hits.append(f"{path.relative_to(root)}: {m.group(0)}")
        self.assertEqual(stale_hits, [], f"Found stale hellgate CLI examples: {stale_hits}")

        for required_doc in (
            root / "README.md",
            root / "docs" / "cli.md",
            root / "docs" / "wiki" / "Home.md",
            root / "docs" / "wiki" / "Getting-Started-and-Install.md",
            root / "docs" / "wiki" / "Docs-and-Architecture.md",
            root / "docs" / "wiki" / "Plugin-Development-Kit.md",
            root / "docs" / "wiki" / "Plugin-Store-and-Distribution.md",
            root / "docs" / "wiki" / "Community-Plugins-Directory.md",
            root / "src" / "hellgate" / "skills" / "hellsgate" / "SKILL.md",
        ):
            self.assertRegex(
                required_doc.read_text(encoding="utf-8"),
                r"\bhellsgate\s+(?:doctor|toggle|open|plugin|cmd|serve|install-service)\b",
                f"Expected primary hellsgate CLI example in {required_doc.relative_to(root)}",
            )

    def test_isolated_webapp_profile_prevents_restore_and_update_nags(self) -> None:
        from hellgate import webapp
        from hellgate.config import DEFAULT_SETTINGS

        self.assertTrue(DEFAULT_SETTINGS["webappIsolatedProfile"])
        self.assertEqual(DEFAULT_SETTINGS["browserProfile"], "")

        # 1) _prepare_webapp_profile_dir resets crashed session state cleanly
        iso_dir = self.root / "data" / "webapp-profile"
        pref_dir = iso_dir / "Default"
        pref_dir.mkdir(parents=True)
        (pref_dir / "Preferences").write_text(
            json.dumps(
                {
                    "profile": {"exit_type": "Crashed", "exited_cleanly": False},
                    "session": {"restore_on_startup": 1},
                    "custom": {"keep": 42},
                }
            ),
            encoding="utf-8",
        )

        with mock.patch.object(webapp, "find_chromium_browser", return_value="/fake/brave"), \
             mock.patch.object(webapp.subprocess, "Popen") as m_popen:
            used = webapp.open_webapp(
                "http://127.0.0.1:8765/",
                profile_directory="Profile 1",
                user_data_dir=iso_dir,
            )
            self.assertEqual(used, "brave")
            cmd = m_popen.call_args[0][0]
            self.assertIn(f"--user-data-dir={iso_dir}", cmd)
            self.assertNotIn("--profile-directory=Profile 1", cmd)
            self.assertIn("--no-first-run", cmd)
            self.assertIn("--no-default-browser-check", cmd)
            self.assertIn("--hide-crash-restore-bubble", cmd)
            self.assertIn("--disable-session-crashed-bubble", cmd)
            self.assertTrue(any(a.startswith("--simulate-outdated-no-au=") for a in cmd))
            self.assertIn("--app=http://127.0.0.1:8765/", cmd)

        cleaned = json.loads((pref_dir / "Preferences").read_text(encoding="utf-8"))
        self.assertEqual(cleaned["profile"]["exit_type"], "Normal")
        self.assertTrue(cleaned["profile"]["exited_cleanly"])
        self.assertEqual(cleaned["session"]["restore_on_startup"], 5)
        self.assertEqual(cleaned["custom"]["keep"], 42)

        # 2) cli.main open/toggle passes isolated user_data_dir when webappIsolatedProfile=True, else None
        with mock.patch.object(cli, "ensure_service_running", return_value={"ok": True}), \
             mock.patch.object(cli, "open_webapp", return_value="brave") as m_open, \
             mock.patch.object(cli, "toggle_webapp", return_value="reopened") as m_tog, \
             mock.patch("sys.stdout"):
            self.assertEqual(cli.main(["--root", str(self.root), "open"]), 0)
            open_mock = m_tog if os.name == "nt" else m_open
            self.assertEqual(open_mock.call_args.kwargs.get("user_data_dir"), self.paths.data_dir / "webapp-profile")
            if os.name == "nt":
                self.assertFalse(open_mock.call_args.kwargs.get("minimize_if_active", True))
            self.assertEqual(cli.main(["--root", str(self.root), "toggle"]), 0)
            self.assertEqual(m_tog.call_args.kwargs.get("user_data_dir"), self.paths.data_dir / "webapp-profile")

            save_settings(self.paths, {"webappIsolatedProfile": False, "browserProfile": "Profile 1"})
            self.assertEqual(cli.main(["--root", str(self.root), "open"]), 0)
            self.assertIsNone(open_mock.call_args.kwargs.get("user_data_dir"))
            self.assertEqual(open_mock.call_args.kwargs.get("profile_directory"), "Profile 1")

        html = (Path(__file__).resolve().parents[1] / "src" / "hellgate" / "static" / "index.html").read_text(encoding="utf-8")
        self.assertIn('id="set-webapp-isolated"', html)

    def test_auto_crash_submission_relay_gh_dedup_and_privacy(self) -> None:
        from hellgate.config import load_settings
        from hellgate.db import Database
        from hellgate.telemetry import compute_fingerprint

        # 1) Legacy DB migration adds fingerprint/submit_status/issue_url safely
        with self.app.db.connect() as conn:
            conn.execute("DROP TABLE crash_reports")
            conn.execute(
                """
                CREATE TABLE crash_reports (
                    id TEXT PRIMARY KEY,
                    source TEXT NOT NULL,
                    error_type TEXT NOT NULL,
                    message TEXT NOT NULL,
                    stack_trace TEXT NOT NULL DEFAULT '',
                    app_tab TEXT NOT NULL DEFAULT '',
                    os_info TEXT NOT NULL DEFAULT '',
                    sanitized_json TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL
                )
                """
            )
        migrated_db = Database(self.paths)
        with migrated_db.connect() as conn:
            cols = {r["name"] for r in conn.execute("PRAGMA table_info(crash_reports)").fetchall()}
        self.assertTrue({"fingerprint", "submit_status", "issue_url"}.issubset(cols))

        # 2) Fingerprint ignores volatile addresses/line numbers
        fp1 = compute_fingerprint("backend", "KeyError", "Missing obj at 0x7ff1234", 'File "a.py", line 14')
        fp2 = compute_fingerprint("backend", "KeyError", "Missing obj at 0x7ff9999", 'File "a.py", line 88')
        self.assertEqual(fp1, fp2)
        self.assertEqual(len(fp1), 12)

        # 3) Settings validation rejects non-HTTPS crashRelayUrl
        with self.assertRaises(ValueError):
            save_settings(self.paths, {"crashRelayUrl": "http://insecure.example/report"})
        save_settings(self.paths, {"crashRelayUrl": "", "autoSubmitCrashReports": True})
        self.assertTrue(load_settings(self.paths)["autoSubmitCrashReports"])

        fake_home = str(Path.home())
        c1 = self.app.crashes.record_crash(
            source="http-get",
            error_type="RuntimeError",
            message=f"Broken pipe for user@example.com at {fake_home}/vault with sk-proj-secret1234567890",
            stack=f'File "{fake_home}/src/server.py", line 101',
            app_tab="agents",
        )
        assert c1 is not None

        # 3b) Before Terms & Conditions are accepted, crash reports queue locally as queued_terms
        with mock.patch.dict(os.environ, {"HELLGATE_ACCEPT_TERMS": ""}, clear=False):
            res_terms = self.app.crashes.auto_submit_crash(c1["id"], installed_cli_ids=["agy"])
        self.assertFalse(res_terms["ok"])
        self.assertEqual(res_terms["status"], "queued_terms")
        self.assertEqual(self.app.crashes.get_crash(c1["id"])["submitStatus"], "queued_terms")

        # Accepting Terms via config helper enables automatic submission cleanly
        from hellgate.config import accept_terms

        accept_terms(self.paths)
        self.assertTrue(load_settings(self.paths)["termsAccepted"])

        # 4) No relay + no token + no gh auth -> queued_no_auth cleanly without raising
        with mock.patch("hellgate.telemetry.DEFAULT_CRASH_RELAY_URL", ""), \
             mock.patch.dict(os.environ, {"HELLGATE_CRASH_RELAY_URL": "", "GITHUB_TOKEN": "", "GH_TOKEN": "", "HELLGATE_GITHUB_TOKEN": ""}, clear=False), \
             mock.patch("shutil.which", return_value=None):
            res_no_auth = self.app.crashes.auto_submit_crash(c1["id"], installed_cli_ids=["agy"])
        self.assertFalse(res_no_auth["ok"])
        self.assertEqual(res_no_auth["status"], "queued_no_auth")
        self.assertEqual(self.app.crashes.get_crash(c1["id"])["submitStatus"], "queued_no_auth")

        # 5) Configured HTTPS relay submits 0-PII payload and deduplicates repeats locally
        save_settings(self.paths, {"crashRelayUrl": "https://relay.example.invalid/report"})
        posted_payloads: list[dict] = []

        class _FakeResp:
            def __init__(self, body: dict) -> None:
                self._raw = json.dumps(body).encode("utf-8")

            def read(self) -> bytes:
                return self._raw

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        def _fake_urlopen(req, timeout=8):
            posted_payloads.append(json.loads(req.data.decode("utf-8")))
            return _FakeResp({"ok": True, "issueUrl": "https://github.com/Madboy11/Hells-Gate/issues/99"})

        with mock.patch("urllib.request.urlopen", side_effect=_fake_urlopen):
            res_relay = self.app.crashes.auto_submit_crash(c1["id"], installed_cli_ids=["agy"])
        self.assertTrue(res_relay["ok"])
        self.assertEqual(res_relay["status"], "submitted")
        self.assertEqual(res_relay["via"], "relay")
        self.assertEqual(len(posted_payloads), 1)
        sent = posted_payloads[0]
        self.assertNotIn("user@example.com", sent["body"])
        self.assertNotIn("sk-proj-secret", sent["body"])
        self.assertNotIn(fake_home, sent["body"])
        self.assertIn(sent["fingerprint"], sent["body"])
        stored1 = self.app.crashes.get_crash(c1["id"])
        self.assertEqual(stored1["submitStatus"], "submitted")
        self.assertEqual(stored1["issueUrl"], "https://github.com/Madboy11/Hells-Gate/issues/99")

        # Duplicate crash with same fingerprint is linked locally without issuing second HTTP call
        c_dup = self.app.crashes.record_crash(
            source="http-get",
            error_type="RuntimeError",
            message=f"Broken pipe for user@example.com at {fake_home}/vault with sk-proj-secret1234567890",
            stack=f'File "{fake_home}/src/server.py", line 202',
            app_tab="agents",
        )
        assert c_dup is not None
        with mock.patch("urllib.request.urlopen", side_effect=AssertionError("Should deduplicate locally")):
            res_dup = self.app.crashes.auto_submit_crash(c_dup["id"])
        self.assertTrue(res_dup["ok"])
        self.assertEqual(res_dup["status"], "duplicate")
        self.assertEqual(res_dup["issueUrl"], "https://github.com/Madboy11/Hells-Gate/issues/99")

        # 6) Direct GITHUB_TOKEN REST API fallback + deduplication
        save_settings(self.paths, {"crashRelayUrl": ""})
        c_api = self.app.crashes.record_crash(
            source="cli",
            error_type="PermissionError",
            message="Direct REST token test error",
            stack="at cli.py:99",
        )
        assert c_api is not None
        api_calls: list[tuple[str, str]] = []

        def _fake_api_urlopen(req, timeout=10):
            api_calls.append((req.get_method(), req.full_url))
            if "/search/issues" in req.full_url:
                first_search = sum(1 for _, u in api_calls if "/search/issues" in u) == 1
                items = [] if first_search else [{"html_url": "https://github.com/Madboy11/Hells-Gate/issues/103"}]
                return _FakeResp({"items": items})
            if req.full_url.endswith("/issues"):
                return _FakeResp({"html_url": "https://github.com/Madboy11/Hells-Gate/issues/103"})
            raise AssertionError(f"Unexpected API URL: {req.full_url}")

        with mock.patch("hellgate.telemetry.DEFAULT_CRASH_RELAY_URL", ""), \
             mock.patch.dict(os.environ, {"HELLGATE_CRASH_RELAY_URL": "", "GITHUB_TOKEN": "ghp_test_token_1234567890abcdef", "GH_TOKEN": "", "HELLGATE_GITHUB_TOKEN": ""}, clear=False), \
             mock.patch("urllib.request.urlopen", side_effect=_fake_api_urlopen):
            res_api = self.app.crashes.auto_submit_crash(c_api["id"], installed_cli_ids=["agy"])
        self.assertTrue(res_api["ok"])
        self.assertEqual(res_api["status"], "submitted")
        self.assertEqual(res_api["via"], "github-api")
        self.assertEqual(res_api["issueUrl"], "https://github.com/Madboy11/Hells-Gate/issues/103")

        # 6b) Authenticated gh CLI fallback + open issue deduplication
        c2 = self.app.crashes.record_crash(
            source="frontend",
            error_type="TypeError",
            message="Cannot read properties of null (reading render)",
            stack="at renderGraph (app.js:404)",
            app_tab="vaults",
        )
        assert c2 is not None
        gh_calls: list[list[str]] = []

        def _fake_gh_run(cmd, **kwargs):
            gh_calls.append(cmd)
            subcmd = cmd[1:3] if len(cmd) >= 3 else cmd[1:]
            if subcmd == ["auth", "status"]:
                return subprocess.CompletedProcess(cmd, 0, stdout="Logged in\n", stderr="")
            if subcmd == ["issue", "list"]:
                # First call returns empty list (no existing open issue)
                first_time = sum(1 for c in gh_calls if c[1:3] == ["issue", "list"]) == 1
                out = "[]" if first_time else json.dumps([{"url": "https://github.com/Madboy11/Hells-Gate/issues/105"}])
                return subprocess.CompletedProcess(cmd, 0, stdout=out, stderr="")
            if subcmd == ["issue", "create"]:
                return subprocess.CompletedProcess(cmd, 0, stdout="https://github.com/Madboy11/Hells-Gate/issues/105\n", stderr="")
            raise AssertionError(f"Unexpected gh command: {cmd}")

        with mock.patch("hellgate.telemetry.DEFAULT_CRASH_RELAY_URL", ""), \
             mock.patch.dict(os.environ, {"HELLGATE_CRASH_RELAY_URL": "", "GITHUB_TOKEN": "", "GH_TOKEN": "", "HELLGATE_GITHUB_TOKEN": ""}, clear=False), \
             mock.patch("shutil.which", return_value="/usr/bin/gh"), \
             mock.patch("subprocess.run", side_effect=_fake_gh_run):
            res_gh = self.app.crashes.auto_submit_crash(c2["id"], installed_cli_ids=["agy", "opencode"])
        self.assertTrue(res_gh["ok"])
        self.assertEqual(res_gh["status"], "submitted")
        self.assertEqual(res_gh["via"], "gh")
        self.assertEqual(res_gh["issueUrl"], "https://github.com/Madboy11/Hells-Gate/issues/105")

        # Subsequent open issue match via gh issue list avoids duplicate issue create
        c3 = self.app.crashes.record_crash(
            source="cli",
            error_type="OSError",
            message="Unique error not yet seen locally",
            stack="at cli.py:12",
        )
        assert c3 is not None
        with mock.patch("hellgate.telemetry.DEFAULT_CRASH_RELAY_URL", ""), \
             mock.patch.dict(os.environ, {"HELLGATE_CRASH_RELAY_URL": "", "GITHUB_TOKEN": "", "GH_TOKEN": "", "HELLGATE_GITHUB_TOKEN": ""}, clear=False), \
             mock.patch("shutil.which", return_value="/usr/bin/gh"), \
             mock.patch("subprocess.run", side_effect=_fake_gh_run):
            res_gh_dup = self.app.crashes.auto_submit_crash(c3["id"])
        self.assertEqual(res_gh_dup["status"], "duplicate")
        self.assertEqual(res_gh_dup["via"], "gh-dedup")
        self.assertEqual(len([c for c in gh_calls if c[1:3] == ["issue", "create"]]), 1)

        # 7) Opt-out toggle stops auto submission unless explicitly forced via retry
        save_settings(self.paths, {"autoSubmitCrashReports": False, "crashRelayUrl": "https://relay.example.invalid/report"})
        c4 = self.app.crashes.record_crash(source="backend", error_type="ValueError", message="Opt-out test error")
        assert c4 is not None
        self.assertEqual(self.app.crashes.auto_submit_crash(c4["id"])["status"], "disabled")
        with mock.patch("urllib.request.urlopen", side_effect=_fake_urlopen):
            res_retry = self.app.crashes.retry_pending_crashes(crash_id=c4["id"], force=True)
        self.assertEqual(res_retry["submitted"], 1)

        # 8) schedule_auto_submit runs on daemon thread cleanly when allowed, and HTTP endpoints work
        called_sched = threading.Event()
        with mock.patch.object(self.app.crashes, "is_auto_submit_enabled", return_value=True), \
             mock.patch.object(self.app.crashes, "auto_submit_crash", side_effect=lambda *a, **kw: called_sched.set()) as m_auto:
            self.assertTrue(self.app.crashes.schedule_auto_submit(c4["id"], allow_in_tests=True))
            self.assertTrue(called_sched.wait(timeout=3.0))
            m_auto.assert_called_once()

        srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(HellGateRequestHandler, self.app))
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            req = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/support/crashes",
                data=json.dumps({"source": "frontend", "errorType": "UIError", "message": "HTTP test"}).encode("utf-8"),
                method="POST",
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=5) as r:
                body = json.loads(r.read().decode("utf-8"))
            self.assertTrue(body["ok"])
            self.assertIn("fingerprint", body["crash"])

            req_retry = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/support/crashes/retry",
                data=json.dumps({"id": body["crash"]["id"], "force": False}).encode("utf-8"),
                method="POST",
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req_retry, timeout=5) as r:
                r_body = json.loads(r.read().decode("utf-8"))
            self.assertTrue(r_body["ok"])
            self.assertEqual(r_body["result"]["disabled"], 1)
        finally:
            srv.shutdown()
            srv.server_close()

        with mock.patch("sys.stdout"):
            self.assertEqual(cli.main(["--root", str(self.root), "report", "list"]), 0)
            self.assertEqual(cli.main(["--root", str(self.root), "report", "submit"]), 0)

        html = (Path(__file__).resolve().parents[1] / "src" / "hellgate" / "static" / "index.html").read_text(encoding="utf-8")
        app_js = (Path(__file__).resolve().parents[1] / "src" / "hellgate" / "static" / "app.js").read_text(encoding="utf-8")
        self.assertIn('id="set-crash-autosubmit"', html)
        self.assertIn('id="set-crash-relay"', html)
        self.assertIn('id="btn-crash-retry-all"', html)
        self.assertIn('id="terms-modal"', html)
        self.assertIn('id="btn-terms-accept"', html)
        self.assertNotIn(".innerHTML", app_js)

    def test_apache_license_terms_installers_and_github_dedup_script(self) -> None:
        import importlib.util

        from hellgate.config import load_settings
        from hellgate.telemetry import install_exception_hooks, load_terms_text

        root = Path(__file__).resolve().parents[1]

        # 1) Apache License 2.0 + NOTICE mandatory attribution + pyproject.toml + TERMS.md parity
        lic_txt = (root / "LICENSE").read_text(encoding="utf-8")
        notice_txt = (root / "NOTICE").read_text(encoding="utf-8")
        terms_root = (root / "TERMS.md").read_text(encoding="utf-8")
        terms_pkg = (root / "src" / "hellgate" / "data" / "TERMS.md").read_text(encoding="utf-8")
        pyproj = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))

        self.assertIn("Apache License", lic_txt)
        self.assertIn("Version 2.0, January 2004", lic_txt)
        self.assertIn("Copyright 2026 MadBoy11", lic_txt)
        self.assertIn("MadBoy11", notice_txt)
        self.assertIn("Apache License 2.0", notice_txt)
        self.assertIn("https://github.com/Madboy11/Hells-Gate", notice_txt)
        self.assertEqual(pyproj["project"]["license"], "Apache-2.0")
        self.assertIn("NOTICE", pyproj["project"]["license-files"])
        self.assertIn("TERMS.md", pyproj["project"]["license-files"])
        self.assertIn("anonymous crash reports", terms_root.lower())
        self.assertEqual(terms_pkg, load_terms_text())

        # 2) Installers enforce Terms & Conditions + support CI acceptance flags
        install_sh = (root / "scripts" / "install.sh").read_text(encoding="utf-8")
        install_ps1 = (root / "scripts" / "install.ps1").read_text(encoding="utf-8")
        self.assertIn("confirm_terms", install_sh)
        self.assertIn("--accept-terms", install_sh)
        self.assertIn("terms accept", install_sh)
        self.assertIn("Confirm-Terms", install_ps1)
        self.assertIn("-AcceptTerms", install_ps1)
        self.assertIn("terms accept", install_ps1)
        bash = shutil.which("bash")
        if bash:
            chk_sh = subprocess.run([bash, "-n", str(root / "scripts" / "install.sh")], capture_output=True, text=True, check=False)
            self.assertEqual(chk_sh.returncode, 0, chk_sh.stderr)

        # 3) Cloudflare Worker relay + GitHub Actions deduplication workflow exist & parse cleanly
        worker_js = root / "workers" / "crash-relay" / "worker.js"
        self.assertTrue(worker_js.is_file())
        self.assertTrue((root / ".github" / "workflows" / "crash-dedup.yml").is_file())
        node = shutil.which("node")
        if node:
            chk_w = subprocess.run([node, "--check", str(worker_js)], capture_output=True, text=True, check=False)
            self.assertEqual(chk_w.returncode, 0, chk_w.stderr)

        # 4) CLI terms commands & HTTP /api/terms + /api/terms/accept
        with mock.patch("sys.stdout"):
            self.assertEqual(cli.main(["--root", str(self.root), "terms", "show"]), 0)
            self.assertEqual(cli.main(["--root", str(self.root), "terms", "status", "--json"]), 0)
        self.assertFalse(load_settings(self.paths)["termsAccepted"])

        srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(HellGateRequestHandler, self.app))
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/terms", timeout=5) as r:
                t_get = json.loads(r.read().decode("utf-8"))
            self.assertTrue(t_get["ok"])
            self.assertFalse(t_get["accepted"])
            self.assertIn("Apache License", t_get["text"])

            req_acc = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/terms/accept",
                data=json.dumps({"crashCollectionEnabled": True, "autoSubmitCrashReports": True}).encode("utf-8"),
                method="POST",
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req_acc, timeout=5) as r:
                t_acc = json.loads(r.read().decode("utf-8"))
            self.assertTrue(t_acc["ok"])
            self.assertTrue(t_acc["terms"]["accepted"])
            self.assertTrue(load_settings(self.paths)["termsAccepted"])
        finally:
            srv.shutdown()
            srv.server_close()

        # 5) Global exception hook records & submits uncaught errors cleanly (restore hooks after)
        orig_sys_hook = sys.excepthook
        orig_thr_hook = getattr(threading, "excepthook", None)
        try:
            with mock.patch.dict(os.environ, {"HELLGATE_DISABLE_AUTO_CRASH_SUBMIT": "0"}, clear=False), \
                 mock.patch("sys.stderr", new=io.StringIO()), \
                 mock.patch.object(self.app.crashes, "auto_submit_crash", return_value={"ok": True, "status": "submitted"}) as m_sub:
                hooked = install_exception_hooks(lambda: (self.app.crashes, ["agy"]), source="cli", allow_in_tests=True)
                self.assertTrue(hooked)
                try:
                    raise RuntimeError("Simulated uncaught crash for global hook")
                except RuntimeError as exc:
                    sys.excepthook(type(exc), exc, exc.__traceback__)
                self.assertTrue(m_sub.called)
        finally:
            sys.excepthook = orig_sys_hook
            if orig_thr_hook is not None and hasattr(threading, "excepthook"):
                threading.excepthook = orig_thr_hook

        # 6) GitHub duplicate crash cleanup script closes duplicates and spares non-crash issues
        dedup_path = root / ".github" / "scripts" / "dedup_crashes.py"
        spec = importlib.util.spec_from_file_location("dedup_crashes", dedup_path)
        assert spec and spec.loader
        dedup_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(dedup_mod)

        self.assertEqual(dedup_mod.extract_crash_dedup_key("[Auto-Crash] Test", "<!-- hellsgate-fingerprint: abcdef123456 -->"), "fp:abcdef123456")
        self.assertIsNone(dedup_mod.extract_crash_dedup_key("[Feature] Dark theme improvements", "Please add more themes"))

        fake_issues = [
            {"id": 1001, "number": 10, "title": "[Auto-Crash] KeyError: missing", "body": "<!-- hellsgate-fingerprint: deadbeef1234 -->"},
            {"id": 1002, "number": 11, "title": "[Feature] Add Nix pack", "body": "Normal feature issue"},
            {"id": 1003, "number": 12, "title": "[Auto-Crash] KeyError: missing", "body": "<!-- hellsgate-fingerprint: deadbeef1234 -->"},
            {"id": 1004, "number": 13, "title": "[Auto-Crash] ValueError: bad arg at line 12", "body": "- **Error:** `ValueError: bad arg at line 12`"},
            {"id": 1005, "number": 14, "title": "[Auto-Crash] ValueError: bad arg at line 88", "body": "- **Error:** `ValueError: bad arg at line 88`"},
        ]

        class _FakeGH:
            def __init__(self) -> None:
                self.actions: list[tuple] = []

            def list_open_issues(self):
                return list(fake_issues)

            def ensure_duplicate_label(self):
                self.actions.append(("ensure_label",))

            def list_comments(self, num: int):
                return []

            def add_comment(self, num: int, body: str):
                self.actions.append(("comment", num, body))

            def add_labels(self, num: int, labels: list[str]):
                self.actions.append(("label", num, labels))

            def close_as_duplicate(self, num: int, canonical_id: int):
                self.actions.append(("close", num, canonical_id))

        gh_mock = _FakeGH()
        dedup_res = dedup_mod.deduplicate_open_issues(gh_mock)
        self.assertEqual(dedup_res["closedCount"], 2)
        self.assertIn(("close", 12, 1001), gh_mock.actions)
        self.assertIn(("close", 14, 1004), gh_mock.actions)
        self.assertFalse(any(a[0] == "close" and a[1] in (10, 11, 13) for a in gh_mock.actions))

    def test_client_disconnect_and_agy_timeout_do_not_record_crashes(self) -> None:
        from hellgate.platforms import PlatformManager
        from hellgate.server import HellGateApp, HellGateRequestHandler

        # 1) agy-cli-manager TimeoutExpired raises clean RuntimeError (HTTP 409), not unhandled crash
        app = HellGateApp(self.paths)
        pm = PlatformManager(app.paths, app.db)
        with mock.patch.object(pm, "agy_manager_bin", return_value="/fake/agy-cli-manager"), \
             mock.patch("hellgate.platforms.subprocess.run", side_effect=subprocess.TimeoutExpired(["/fake/agy-cli-manager"], 25)):
            with self.assertRaisesRegex(RuntimeError, "timed out after 25s"):
                pm.set_agy_failover(mode="manual")
            with self.assertRaisesRegex(RuntimeError, "timed out after 25s"):
                pm.set_agy_failover(strategy="highest-short")

        # 2) Client BrokenPipeError in HTTP GET handler is ignored silently with zero crash records
        handler = object.__new__(HellGateRequestHandler)
        handler.app = app
        handler.path = "/api/state"
        handler.headers = {}
        handler._dispatch_get = mock.Mock(side_effect=BrokenPipeError(32, "Broken pipe"))
        handler._schedule_crash_submit = mock.Mock()
        handler.do_GET()
        self.assertEqual(app.crashes.list_crashes(limit=10), [])
        handler._schedule_crash_submit.assert_not_called()

        # 3) _send_json swallows BrokenPipeError without raising
        handler.send_response = mock.Mock()
        handler.send_header = mock.Mock()
        handler.end_headers = mock.Mock()
        handler._send_security_headers = mock.Mock()
        handler._send_cors = mock.Mock()
        handler.wfile = mock.Mock()
        handler.wfile.write.side_effect = BrokenPipeError(32, "Broken pipe")
        handler._send_json(200, {"ok": True})

    def test_windows_startup_apps_shortcuts_hotkey_and_window_toggle(self) -> None:
        import base64

        from hellgate import service as hg_service
        from hellgate import terminal, webapp
        from hellgate.config import (
            DEFAULT_WINDOWS_HOTKEY,
            load_settings,
            normalize_windows_hotkey,
            save_settings,
            windows_no_window_kwargs,
        )

        # 0) Shared Windows no-window helper sets CREATE_NO_WINDOW without DETACHED_PROCESS
        self.assertEqual(windows_no_window_kwargs(enabled=False), {})
        win_kw = windows_no_window_kwargs(new_process_group=True, enabled=True)
        self.assertTrue(win_kw["creationflags"] & 0x08000000)
        self.assertTrue(win_kw["creationflags"] & 0x00000200)
        self.assertFalse(win_kw["creationflags"] & 0x00000008)

        # Background subprocess helpers suppress console flashes on Windows (platforms / secrets)
        from hellgate import platforms as hg_platforms
        from hellgate.secrets import SecretStore

        with mock.patch("hellgate.config._is_windows", return_value=True), \
             mock.patch.object(hg_platforms.subprocess, "run", return_value=mock.Mock(returncode=0, stdout="{}", stderr="")) as m_run:
            hg_platforms._run_mgr_cmd(["agy-cli-manager", "status"], label="status")
            self.assertTrue(m_run.call_args.kwargs.get("creationflags", 0) & 0x08000000)
        with mock.patch("hellgate.config._is_windows", return_value=True), \
             mock.patch("hellgate.secrets.os.name", "nt"), \
             mock.patch("hellgate.secrets.sys.platform", "win32"), \
             mock.patch("hellgate.secrets.shutil.which", return_value="powershell.exe"), \
             mock.patch("hellgate.secrets.subprocess.run", return_value=mock.Mock(returncode=0, stdout="enc123\n", stderr="")) as m_ps:
            backend = SecretStore(self.paths, allow_os_keyring=True).set_secret("k1", "super-secret-value")
            self.assertEqual(backend, "windows-dpapi")
            self.assertEqual(m_ps.call_args[0][0][0], "powershell")
            self.assertTrue(m_ps.call_args.kwargs.get("creationflags", 0) & 0x08000000)

        # 1) Hotkey validation & canonicalization (blocks Alt+Space / Win+ / single-modifier / non-key)
        self.assertEqual(DEFAULT_WINDOWS_HOTKEY, "Ctrl+Alt+Shift+G")
        self.assertEqual(normalize_windows_hotkey("shift + control + alt + g"), "Ctrl+Alt+Shift+G")
        self.assertEqual(normalize_windows_hotkey("ctrl+alt+f9"), "Ctrl+Alt+F9")
        self.assertEqual(normalize_windows_hotkey("none"), "")
        self.assertEqual(normalize_windows_hotkey(""), "")
        for bad in ("Alt+Space", "Ctrl+Space", "Win+G", "Alt+G", "Ctrl+G", "Ctrl+Alt+Enter", "Ctrl+Alt+", "Shift+Alt+G"):
            with self.assertRaises(ValueError, msg=f"Expected ValueError for hotkey '{bad}'"):
                normalize_windows_hotkey(bad)
        with self.assertRaises(ValueError):
            save_settings(self.paths, {"windowsHotkey": "Alt+Space"})
        saved_cfg = save_settings(self.paths, {"windowsHotkey": "ctrl + alt + h", "windowsOpenOnLogon": False})
        self.assertEqual(saved_cfg["windowsHotkey"], "Ctrl+Alt+H")
        self.assertFalse(saved_cfg["windowsOpenOnLogon"])
        save_settings(self.paths, {"windowsHotkey": DEFAULT_WINDOWS_HOTKEY, "windowsOpenOnLogon": True})

        # 2) PowerShell shortcut script escaping & properties (safe against quotes like O'Brien / Hell'sGate)
        ps_src = hg_service._build_windows_shortcut_ps(
            Path(r"C:\Users\O'Brien\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\Hell'sGate.lnk"),
            target=r"C:\Users\O'Brien\uv\pythonw.exe",
            arguments="-m hellgate toggle --no-install-service --host 127.0.0.1 --port 8765",
            working_dir=r"C:\Users\O'Brien",
            description="Open Hell'sGate",
            icon_path=r"C:\Users\O'Brien\hellsgate.ico",
            hotkey="Ctrl+Alt+Shift+G",
        )
        self.assertIn("O''Brien", ps_src)
        self.assertIn("Hell''sGate.lnk", ps_src)
        self.assertIn("$s.WindowStyle = 7", ps_src)
        self.assertIn("$s.Hotkey = 'Ctrl+Alt+Shift+G'", ps_src)
        self.assertIn("hellsgate.ico,0", ps_src)

        # 3) install_service on simulated Windows creates Startup/Start Menu/Desktop .lnk, clears legacy task & starts server
        with tempfile.TemporaryDirectory() as td_win:
            win_root = Path(td_win)
            appdata = win_root / "AppData" / "Roaming"
            desktop = win_root / "Desktop"
            desktop.mkdir(parents=True, exist_ok=True)
            created_calls: list[tuple[Path, str, str]] = []
            task_cmds: list[list[str]] = []

            def fake_create(link_path: Path, *, target: str, arguments: str, working_dir: str, description: str, icon_path: str = "", hotkey: str = "") -> None:
                link_path.parent.mkdir(parents=True, exist_ok=True)
                link_path.write_text(f"{target} {arguments} hk={hotkey}", encoding="utf-8")
                created_calls.append((link_path, arguments, hotkey))

            def fake_run(cmd: list[str], **_kwargs: object):
                task_cmds.append(cmd)
                return mock.Mock(returncode=0, stdout="", stderr="")

            with mock.patch.dict(os.environ, {"APPDATA": str(appdata)}, clear=False), \
                 mock.patch.object(hg_service.sys, "platform", "win32"), \
                 mock.patch.object(hg_service, "_is_windows", return_value=True), \
                 mock.patch.object(hg_service, "resolve_paths", return_value=self.paths), \
                 mock.patch.object(hg_service, "install_bundled_skills"), \
                 mock.patch.object(hg_service, "_windows_desktop_dir", return_value=desktop), \
                 mock.patch.object(hg_service, "_create_windows_shortcut", side_effect=fake_create), \
                 mock.patch.object(hg_service.subprocess, "run", side_effect=fake_run), \
                 mock.patch.object(hg_service, "is_service_healthy", return_value=False), \
                 mock.patch.object(hg_service, "_spawn_detached_server") as m_spawn:
                msg = hg_service.install_service(host="127.0.0.1", port=8777, hotkey="Ctrl+Alt+G", open_on_logon=True)
                self.assertIn("Startup app", msg)
                self.assertIn("Ctrl+Alt+G", msg)
                m_spawn.assert_called_once_with("127.0.0.1", 8777)

                startup_lnk = hg_service.windows_startup_shortcut_path()
                menu_lnk = hg_service.windows_start_menu_shortcut_path()
                desk_lnk = desktop / hg_service.WINDOWS_SHORTCUT_NAME
                self.assertTrue(startup_lnk.is_file())
                self.assertTrue(menu_lnk.is_file())
                self.assertTrue(desk_lnk.is_file())
                self.assertTrue(any("/Delete" in c and "HellGateDashboard" in c for c in task_cmds))

                by_path = {p: (args, hk) for p, args, hk in created_calls}
                self.assertIn("--startup", by_path[startup_lnk][0])
                self.assertIn("--no-install-service", by_path[startup_lnk][0])
                self.assertEqual(by_path[startup_lnk][1], "")
                self.assertIn("toggle --no-install-service", by_path[menu_lnk][0])
                self.assertEqual(by_path[menu_lnk][1], "Ctrl+Alt+G")
                self.assertEqual(by_path[desk_lnk][1], "")  # no duplicate hotkey on Desktop .lnk

                # Status reflects installed shortcuts & hotkey
                st = hg_service.windows_startup_status()
                self.assertTrue(st["startupExists"])
                self.assertTrue(st["startMenuExists"])
                self.assertTrue(st["desktopExists"])
                self.assertEqual(st["hotkey"], "Ctrl+Alt+G")

                # Hotkey sync updates ONLY Start Menu .lnk without rewriting Startup .lnk (preserves Task Manager toggle)
                created_calls.clear()
                sync_res = hg_service.sync_windows_shortcuts(
                    host="127.0.0.1",
                    port=8777,
                    hotkey="Ctrl+Alt+Shift+G",
                    desktop_shortcut=False,
                    create_startup=False,
                    only_if_installed=True,
                )
                self.assertTrue(sync_res["synced"])
                self.assertEqual([p for p, _, _ in created_calls], [menu_lnk])
                self.assertEqual(created_calls[0][2], "Ctrl+Alt+Shift+G")

                # uninstall_service removes all three .lnk files and legacy task
                task_cmds.clear()
                rm_msg = hg_service.uninstall_service()
                self.assertIn("Removed Windows Startup entry", rm_msg)
                self.assertFalse(startup_lnk.exists())
                self.assertFalse(menu_lnk.exists())
                self.assertFalse(desk_lnk.exists())
                self.assertTrue(any("/Delete" in c and "HellGateDashboard" in c for c in task_cmds))

                # only_if_installed skips when shortcuts were uninstalled
                created_calls.clear()
                noop_res = hg_service.sync_windows_shortcuts(host="127.0.0.1", port=8777, hotkey="Ctrl+Alt+G", only_if_installed=True)
                self.assertFalse(noop_res["synced"])
                self.assertEqual(created_calls, [])

        # Encoded PowerShell command helper decodes back to UTF-16LE cleanly
        encoded = hg_service._encode_ps_script("Write-Output 'ok'")
        self.assertEqual(base64.b64decode(encoded).decode("utf-16le"), "Write-Output 'ok'")

        # 4) Windows single-instance window toggle matches app windows, ignores browser tabs, minimizes/reopens/launches
        win_items = [
            {"hwnd": 101, "class": "Chrome_WidgetWin_1", "title": "Hell'sGate - Google Chrome", "minimized": False},
            {"hwnd": 102, "class": "CabinetWClass", "title": "Hell'sGate", "minimized": False},
            {"hwnd": 103, "class": "Chrome_WidgetWin_1", "title": "Hell'sGate - Microsoft\u200b Edge", "minimized": False},
            {"hwnd": 204, "class": "Chrome_WidgetWin_1", "title": "Hell'sGate", "minimized": False},
        ]
        matched = webapp._matching_windows_webapp_entries(win_items, "127.0.0.1")
        self.assertEqual([m["hwnd"] for m in matched], [204])

        actions: list[tuple[int, str]] = []
        with mock.patch.object(webapp.sys, "platform", "win32"), \
             mock.patch.object(webapp, "_is_windows", return_value=True), \
             mock.patch.object(webapp, "_windows_query_webapp_windows", return_value=(win_items, 204)), \
             mock.patch.object(webapp, "_windows_window_action", side_effect=lambda h, a: actions.append((h, a))):
            self.assertEqual(webapp.toggle_webapp("http://127.0.0.1:8765/"), "minimized")
            self.assertEqual(actions, [(204, "minimize")])

            actions.clear()
            self.assertEqual(webapp.toggle_webapp("http://127.0.0.1:8765/", minimize_if_active=False), "reopened")
            self.assertEqual(actions, [(204, "focus")])

        actions.clear()
        win_bg = [{"hwnd": 204, "class": "Chrome_WidgetWin_1", "title": "Hell'sGate", "minimized": True}]
        with mock.patch.object(webapp.sys, "platform", "win32"), \
             mock.patch.object(webapp, "_is_windows", return_value=True), \
             mock.patch.object(webapp, "_windows_query_webapp_windows", return_value=(win_bg, 999)), \
             mock.patch.object(webapp, "_windows_window_action", side_effect=lambda h, a: actions.append((h, a))):
            self.assertEqual(webapp.toggle_webapp("http://127.0.0.1:8765/"), "reopened")
            self.assertEqual(actions, [(204, "focus")])

        with mock.patch.object(webapp.sys, "platform", "win32"), \
             mock.patch.object(webapp, "_is_windows", return_value=True), \
             mock.patch.object(webapp, "_windows_query_webapp_windows", return_value=([], 0)), \
             mock.patch.object(webapp.tempfile, "gettempdir", return_value=str(self.root)), \
             mock.patch.object(webapp, "open_webapp", return_value="msedge.exe") as m_open:
            self.assertEqual(webapp.toggle_webapp("http://127.0.0.1:8765/", launch_cooldown=5.0), "launched:msedge.exe")
            self.assertEqual(webapp.toggle_webapp("http://127.0.0.1:8765/", launch_cooldown=5.0), "debounced")
            m_open.assert_called_once()

        # 5) terminal.spawn_detached uses DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP on Windows
        with mock.patch.object(terminal, "_is_windows", return_value=True), \
             mock.patch.object(terminal.subprocess, "Popen") as m_popen:
            terminal.spawn_detached(["msedge.exe", "--app=http://127.0.0.1:8765/"], cwd=self.root)
            kw = m_popen.call_args.kwargs
            self.assertNotIn("start_new_session", kw)
            self.assertTrue(kw.get("creationflags", 0) & getattr(terminal.subprocess, "DETACHED_PROCESS", 0x00000008))

        # 6) CLI --startup honors windowsOpenOnLogon, uses --no-install-service, and rejects Alt+Space on install-service
        save_settings(self.paths, {"windowsOpenOnLogon": False})
        with mock.patch.object(cli, "ensure_service_running", return_value={"ok": True}) as m_ens, \
             mock.patch.object(cli, "toggle_webapp") as m_tog, \
             mock.patch("sys.stdout"):
            rc = cli.main(["--root", str(self.root), "open", "--startup", "--no-install-service", "--host", "127.0.0.1", "--port", "8799"])
            self.assertEqual(rc, 0)
            m_ens.assert_called_once_with("127.0.0.1", 8799, root=str(self.root), allow_install_service=False, timeout=15.0)
            m_tog.assert_not_called()

        save_settings(self.paths, {"windowsOpenOnLogon": True})
        with mock.patch.object(cli, "ensure_service_running", return_value={"ok": True}), \
             mock.patch.object(cli, "toggle_webapp", return_value="launched:msedge.exe") as m_tog, \
             mock.patch("sys.stdout"):
            rc = cli.main(["--root", str(self.root), "open", "--startup", "--no-install-service", "--host", "127.0.0.1", "--port", "8799"])
            self.assertEqual(rc, 0)
            self.assertFalse(m_tog.call_args.kwargs.get("minimize_if_active", True))

        with mock.patch("sys.stderr"), \
             mock.patch.object(hg_service, "install_bundled_skills"), \
             mock.patch.object(hg_service.subprocess, "run") as m_sub:
            self.assertEqual(cli.main(["--root", str(self.root), "install-service", "--hotkey", "Alt+Space"]), 2)
            m_sub.assert_not_called()

        # _open_when_healthy waits for /api/health before opening browser
        with mock.patch.object(cli, "is_service_healthy", side_effect=[False, True]) as m_hlth, \
             mock.patch.object(cli, "open_webapp", return_value="brave") as m_open, \
             mock.patch.object(cli.time, "sleep"):
            cli._open_when_healthy("127.0.0.1", 8765, "http://127.0.0.1:8765/", {}, timeout=2.0)
            self.assertEqual(m_hlth.call_count, 2)
            m_open.assert_called_once()

        # 7) install.ps1 flags, doctor Windows check, and Settings UI controls
        root_repo = Path(__file__).resolve().parents[1]
        ps_txt = (root_repo / "scripts" / "install.ps1").read_text(encoding="utf-8")
        for marker in ("[switch]$NoOpenOnLogon", "[switch]$NoDesktopShortcut", '[string]$Hotkey = ""', "Startup apps", "Ctrl+Alt+Shift+G", r"uv\tools\hellgate\Scripts\pythonw.exe"):
            self.assertIn(marker, ps_txt)

        buf = io.StringIO()
        with mock.patch.object(cli, "_is_windows", return_value=True), \
             mock.patch.object(cli, "windows_startup_status", return_value={"startupExists": True, "startMenuExists": True, "openOnLogon": True, "hotkey": "Ctrl+Alt+Shift+G"}), \
             contextlib.redirect_stdout(buf):
            self.assertEqual(cli.main(["--root", str(self.root), "doctor", "--json"]), 0)
        doc_data = json.loads(buf.getvalue())
        win_chk = next(c for c in doc_data["checks"] if c["name"] == "windows_startup")
        self.assertTrue(win_chk["ok"])
        self.assertIn("Ctrl+Alt+Shift+G", win_chk["detail"])

        html = (root_repo / "src" / "hellgate" / "static" / "index.html").read_text(encoding="utf-8")
        app_js = (root_repo / "src" / "hellgate" / "static" / "app.js").read_text(encoding="utf-8")
        self.assertIn('id="set-windows-open-on-logon"', html)
        self.assertIn('id="set-windows-hotkey"', html)
        self.assertIn("set-windows-open-on-logon", app_js)
        self.assertIn("set-windows-hotkey", app_js)
        self.assertEqual(load_settings(self.paths)["windowsHotkey"], "Ctrl+Alt+G")

    def test_bare_cli_invocation_defaults_to_serve_without_missing_host_error(self) -> None:
        from hellgate import server as hg_server

        with mock.patch.object(hg_server, "serve") as m_serve:
            self.assertEqual(cli.main(["--root", str(self.root)]), 0)
            m_serve.assert_called_once_with(host="127.0.0.1", port=8765, root=str(self.root))

            m_serve.reset_mock()
            self.assertEqual(cli.main(["--root", str(self.root), "serve", "--host", "127.0.0.1", "--port", "8799"]), 0)
            m_serve.assert_called_once_with(host="127.0.0.1", port=8799, root=str(self.root))

    def test_auto_updater_and_windows_file_lock_prevention(self) -> None:
        from hellgate import updater
        from hellgate.config import load_settings, save_settings

        root_repo = Path(__file__).resolve().parents[1]

        # 1) install.ps1 stops running Hell'sGate processes before uv tool install --force and retries on os error 5
        ps_txt = (root_repo / "scripts" / "install.ps1").read_text(encoding="utf-8")
        for marker in (
            "function Stop-RunningHellGate",
            "Win32_Process",
            "os error 5",
            "Access is denied",
            "update --channel main --record-current",
        ):
            self.assertIn(marker, ps_txt)
        sh_txt = (root_repo / "scripts" / "install.sh").read_text(encoding="utf-8")
        self.assertIn("update --channel main --record-current", sh_txt)

        # 2) Version parsing, ordering & strict validation
        self.assertTrue(updater.is_newer_version("0.2.1", "0.2.0"))
        self.assertTrue(updater.is_newer_version("0.2.0", "0.2.0rc1"))
        self.assertTrue(updater.is_newer_version("0.2.0rc1", "0.2.0b1"))
        self.assertTrue(updater.is_newer_version("0.2.0b1", "0.2.0a1"))
        self.assertFalse(updater.is_newer_version("0.2.0", "0.2.0"))
        self.assertFalse(updater.is_newer_version("0.1.9", "0.2.0"))
        self.assertTrue(updater.is_valid_version("1.2.3rc1"))
        self.assertFalse(updater.is_valid_version("1.2.3; rm -rf /"))
        self.assertTrue(updater.is_valid_sha("a" * 40))
        self.assertFalse(updater.is_valid_sha("not-a-sha"))

        # 3) Config validation for update settings
        with self.assertRaises(ValueError):
            save_settings(self.paths, {"updateChannel": "nightly"})
        saved_u = save_settings(self.paths, {"autoUpdateEnabled": True, "updateChannel": "stable", "updateCheckIntervalHours": 12})
        self.assertEqual(saved_u["updateChannel"], "stable")
        self.assertEqual(saved_u["updateCheckIntervalHours"], 12)

        # 4) check_for_update skips editable dev checkouts
        with mock.patch.object(updater, "_is_editable_checkout", return_value=True):
            dev_res = updater.check_for_update(self.paths, force=True)
            self.assertEqual(dev_res["status"], "skipped-dev")
            self.assertFalse(dev_res["updateAvailable"])

        # 5) stable channel detects newer release & falls back to cached within cooldown
        with mock.patch.object(updater, "_is_editable_checkout", return_value=False), \
             mock.patch.object(updater, "_fetch_latest_stable_version", return_value=("9.9.9", "pypi")) as m_fetch:
            res = updater.check_for_update(self.paths, channel="stable", force=True)
            self.assertTrue(res["ok"])
            self.assertTrue(res["updateAvailable"])
            self.assertEqual(res["latestVersion"], "9.9.9")
            self.assertEqual(m_fetch.call_count, 1)

            cached = updater.check_for_update(self.paths, channel="stable", force=False)
            self.assertEqual(cached["status"], "cached")
            self.assertTrue(cached["updateAvailable"])
            self.assertEqual(m_fetch.call_count, 1)

        # 6) main channel establishes baseline SHA first, then detects new commit
        fresh_paths = self.paths
        updater.update_state_path(fresh_paths).unlink(missing_ok=True)
        sha1 = "1" * 40
        sha2 = "2" * 40
        with mock.patch.object(updater, "_is_editable_checkout", return_value=False), \
             mock.patch.object(updater, "_fetch_latest_main_commit", side_effect=[sha1, sha2]):
            first = updater.check_for_update(fresh_paths, channel="main", force=False)
            self.assertFalse(first["updateAvailable"])
            self.assertEqual(first["currentCommit"], sha1)
            second = updater.check_for_update(fresh_paths, channel="main", force=True)
            self.assertTrue(second["updateAvailable"])
            self.assertEqual(second["latestCommit"], sha2)

        # 7) Offline error handled gracefully
        with mock.patch.object(updater, "_is_editable_checkout", return_value=False), \
             mock.patch.object(updater, "_fetch_latest_stable_version", side_effect=OSError("offline")):
            err_res = updater.check_for_update(self.paths, channel="stable", force=True)
            self.assertFalse(err_res["ok"])
            self.assertEqual(err_res["status"], "error")

        # 8) Updater script builders reject bad inputs and generate valid syntax
        with self.assertRaises(ValueError):
            updater._build_windows_updater_script(
                parent_pid=100,
                install_method="uv",
                channel="stable",
                target_version="1.0.0;calc.exe",
                target_commit="",
                uv_bin="uv.exe",
                pipx_bin="",
                python_bin="python.exe",
                host="127.0.0.1",
                port=8765,
                state_path=self.root / "state.json",
                lock_path=self.root / "update.lock",
                log_path=self.root / "update.log",
                self_path=self.root / "self.ps1",
            )
        win_ps = updater._build_windows_updater_script(
            parent_pid=100,
            install_method="uv",
            channel="stable",
            target_version="9.9.9",
            target_commit="",
            uv_bin=r"C:\Users\O'Brien\.local\bin\uv.exe",
            pipx_bin="",
            python_bin=r"C:\Users\O'Brien\pythonw.exe",
            host="127.0.0.1",
            port=8765,
            state_path=self.root / "state.json",
            lock_path=self.root / "update.lock",
            log_path=self.root / "update.log",
            self_path=self.root / "self.ps1",
        )
        self.assertIn("Stop-HGProcesses", win_ps)
        self.assertIn("O''Brien", win_ps)
        self.assertIn("hellgate==9.9.9", win_ps)
        self.assertIn("install-service", win_ps)

        sh_script = updater._build_posix_updater_script(
            install_method="uv",
            channel="stable",
            target_version="9.9.9",
            target_commit="",
            uv_bin="/usr/bin/uv",
            pipx_bin="",
            python_bin="/usr/bin/python3",
            host="127.0.0.1",
            port=8765,
            state_path=self.root / "state.json",
            lock_path=self.root / "update.lock",
            log_path=self.root / "update.log",
            self_path=self.root / "self.sh",
        )
        if os.name != "nt" and shutil.which("sh"):
            tmp_sh = self.root / "upd_check.sh"
            tmp_sh.write_text(sh_script, encoding="utf-8")
            chk = subprocess.run(["sh", "-n", str(tmp_sh)], capture_output=True, text=True, check=False)
            self.assertEqual(chk.returncode, 0, f"sh -n failed: {chk.stderr}")

        # 9) apply_update_detached blocks editable checkouts, deduplicates lock, and spawns cleanly
        with mock.patch.object(updater, "_is_editable_checkout", return_value=True):
            skip_ap = updater.apply_update_detached(self.paths, {"channel": "stable", "latestVersion": "9.9.9"})
            self.assertFalse(skip_ap["started"])
            self.assertEqual(skip_ap["status"], "skipped-dev")

        spawned_paths: list[Path] = []

        def fake_popen(cmd: list[str], **_kw: object):
            spawned_paths.append(Path(cmd[-1]))
            return mock.Mock()

        updater.update_lock_path(self.paths).unlink(missing_ok=True)
        with mock.patch.object(updater, "_is_editable_checkout", return_value=False), \
             mock.patch.object(updater, "_is_windows", return_value=True), \
             mock.patch.object(updater.shutil, "which", return_value="powershell.exe"), \
             mock.patch.object(updater.subprocess, "Popen", side_effect=fake_popen) as m_popen:
            ap = updater.apply_update_detached(self.paths, {"channel": "stable", "latestVersion": "9.9.9"}, host="127.0.0.1", port=8765)
            self.assertTrue(ap["ok"])
            self.assertTrue(ap["started"])
            flags = m_popen.call_args.kwargs.get("creationflags", 0)
            self.assertTrue(flags & 0x08000000)  # CREATE_NO_WINDOW
            # Second concurrent call sees lock
            ap2 = updater.apply_update_detached(self.paths, {"channel": "stable", "latestVersion": "9.9.9"})
            self.assertFalse(ap2["started"])
            self.assertEqual(ap2["status"], "already-updating")
        for sp in spawned_paths:
            sp.unlink(missing_ok=True)
        updater.update_lock_path(self.paths).unlink(missing_ok=True)

        # 10) CLI update & Settings UI controls
        buf = io.StringIO()
        with mock.patch.object(updater, "check_for_update", return_value={"ok": True, "status": "update-available", "currentVersion": "0.2.0", "latestVersion": "9.9.9", "channel": "stable", "updateAvailable": True, "isEditable": False}), \
             contextlib.redirect_stdout(buf):
            self.assertEqual(cli.main(["--root", str(self.root), "update", "--check", "--json"]), 0)
        self.assertEqual(json.loads(buf.getvalue())["latestVersion"], "9.9.9")

        html = (root_repo / "src" / "hellgate" / "static" / "index.html").read_text(encoding="utf-8")
        app_js = (root_repo / "src" / "hellgate" / "static" / "app.js").read_text(encoding="utf-8")
        for dom_id in ("set-auto-update", "set-update-channel", "set-update-interval", "update-status-text", "btn-check-update", "btn-apply-update"):
            self.assertIn(dom_id, html)
            self.assertIn(dom_id, app_js)
        self.assertTrue(load_settings(self.paths)["autoUpdateEnabled"])


if __name__ == "__main__":
    unittest.main()

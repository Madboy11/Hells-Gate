"""Cross-platform Pomodoro focus tracker with optional Linux Ryoku bar & Focus Guard sync."""
from __future__ import annotations

import contextlib
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import uuid
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from .config import AppPaths, atomic_write_text
from .schedule import ScheduleStore
from .terminal import build_gui_env


class FocusTracker:
    """Tracks Pomodoro focus state across Hell'sGate and syncs with Linux Ryoku plugin if present."""

    def __init__(self, paths: AppPaths, schedule: ScheduleStore) -> None:
        self.paths = paths
        self.schedule = schedule
        self._lock = threading.RLock()
        self._last_manual_log = 0.0
        self.focus_file = paths.data_dir / "focus.json"
        self.ryoku_dir = Path.home() / ".local" / "state" / "ryoku" / "plugins" / "gate-focus"
        self.shell_json = Path.home() / ".config" / "ryoku" / "shell.json"
        self.plugins_json = Path.home() / ".config" / "ryoku" / "plugins.json"

    def _ryoku_active(self) -> bool:
        if not sys.platform.startswith("linux") or os.environ.get("HELLGATE_DISABLE_RYOKU") == "1":
            return False
        return self.ryoku_dir.is_dir()

    def _is_qsbar_focus_active(self) -> bool:
        if not self._ryoku_active():
            return False
        try:
            if self.shell_json.is_file():
                bar = json.loads(self.shell_json.read_text(encoding="utf-8")).get("barStyle")
                if bar != "qsbar":
                    return False
            if self.plugins_json.is_file():
                p = json.loads(self.plugins_json.read_text(encoding="utf-8"))
                return bool(p.get("gate-focus", {}).get("enabled", False))
        except Exception:
            pass
        return False

    def _read_unlocked(self) -> dict[str, Any]:
        prog: dict[str, Any] = {}
        live: dict[str, Any] = {}
        if self._ryoku_active():
            pf = self.ryoku_dir / "progress.json"
            lf = self.ryoku_dir / "live.json"
            if pf.is_file():
                with contextlib.suppress(Exception):
                    prog = json.loads(pf.read_text(encoding="utf-8"))
            if lf.is_file():
                with contextlib.suppress(Exception):
                    live = json.loads(lf.read_text(encoding="utf-8"))
        if not prog and self.focus_file.is_file():
            try:
                loaded = json.loads(self.focus_file.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    prog = loaded
                    live = loaded
            except Exception:
                pass

        today_s = date.today().isoformat()
        fm = max(5, int(live.get("focusMinutes", prog.get("focusMinutes", 50))))
        bm = max(1, int(live.get("breakMinutes", 10)))
        is_brk = bool(live.get("isBreak", False))
        rem = int(live.get("remainingSec", fm * 60))
        same_day = prog.get("date") == today_s
        mins_today = int(prog.get("minutesToday", live.get("minutesToday", 0))) if same_day else 0
        sess_today = int(prog.get("sessionsToday", live.get("sessionsToday", 0))) if same_day else 0
        streak = int(prog.get("streakDays", live.get("streakDays", 0)))
        guard = live.get("guardEnabled")
        if guard is None:
            guard = prog.get("guardEnabled", True)
        total_block = max(1, (bm if is_brk else fm) * 60)
        return {
            "running": bool(live.get("running", False)),
            "isBreak": is_brk,
            "remainingSec": rem,
            "timeText": f"{rem // 60:02d}:{rem % 60:02d}",
            "fraction": max(0.0, min(1.0, 1.0 - (rem / total_block))),
            "focusMinutes": fm,
            "breakMinutes": bm,
            "guardEnabled": bool(guard),
            "sessionsToday": sess_today,
            "minutesToday": mins_today,
            "streakDays": streak,
            "bestStreak": max(streak, int(prog.get("bestStreak", live.get("bestStreak", 0)))),
            "totalSessions": int(prog.get("totalSessions", live.get("totalSessions", 0))),
            "lastStudyDate": str(prog.get("lastStudyDate", "")),
            "history": prog.get("history") if isinstance(prog.get("history"), dict) else {},
            "updatedAt": int(live.get("updatedAt", int(time.time() * 1000))),
        }

    def read_live(self) -> dict[str, Any]:
        with self._lock:
            return self._read_unlocked()

    def _save_unlocked(self, st: dict[str, Any]) -> None:
        today_s = date.today().isoformat()
        fm = max(1, int(st.get("focusMinutes", 50)))
        bm = max(1, int(st.get("breakMinutes", 10)))
        is_brk = bool(st.get("isBreak", False))
        rem = max(0, int(st.get("remainingSec", fm * 60)))
        total_block = max(1, (bm if is_brk else fm) * 60)
        st["timeText"] = f"{rem // 60:02d}:{rem % 60:02d}"
        st["fraction"] = max(0.0, min(1.0, 1.0 - (rem / total_block)))
        st["updatedAt"] = int(time.time() * 1000)

        hist = dict(st.get("history") or {})
        st["history"] = {k: hist[k] for k in sorted(hist.keys())[-35:]}
        atomic_write_text(self.focus_file, json.dumps({**st, "date": today_s}, indent=2) + "\n")

        if self._ryoku_active():
            prog_payload = {
                "date": today_s,
                "sessionsToday": int(st.get("sessionsToday", 0)),
                "minutesToday": int(st.get("minutesToday", 0)),
                "totalSessions": int(st.get("totalSessions", 0)),
                "streakDays": int(st.get("streakDays", 0)),
                "bestStreak": int(st.get("bestStreak", 0)),
                "lastStudyDate": str(st.get("lastStudyDate", "")),
                "guardEnabled": bool(st.get("guardEnabled", True)),
                "focusMinutes": fm,
                "history": st["history"],
                "savedAt": st["updatedAt"],
            }
            atomic_write_text(self.ryoku_dir / "progress.json", json.dumps(prog_payload))
            atomic_write_text(self.ryoku_dir / "live.json", json.dumps(st))

    def _record_minutes_unlocked(self, st: dict[str, Any], mins: int) -> None:
        today_s = date.today().isoformat()
        yday_s = (date.today() - timedelta(days=1)).isoformat()
        streak = int(st.get("streakDays", 0))
        if str(st.get("lastStudyDate", "")) != today_s:
            streak = (streak + 1) if st.get("lastStudyDate") == yday_s else 1
            st["lastStudyDate"] = today_s
            st["streakDays"] = streak
        st["bestStreak"] = max(streak, int(st.get("bestStreak", 0)))
        st["sessionsToday"] = int(st.get("sessionsToday", 0)) + 1
        st["totalSessions"] = int(st.get("totalSessions", 0)) + 1
        st["minutesToday"] = int(st.get("minutesToday", 0)) + mins
        hist = dict(st.get("history") or {})
        hist[today_s] = int(hist.get(today_s, 0)) + mins
        st["history"] = hist
        try:
            snap = self.schedule.get_compact_summary()
            active_t = snap.get("currentDirective") or (snap["scheduledTasks"][0] if snap["scheduledTasks"] else None)
            if active_t and active_t.get("id"):
                self.schedule.log_task_time(today_s, active_t["id"], mins)
        except Exception:
            pass

    def _apply_direct(self, action: str) -> str | None:
        with self._lock:
            st = self._read_unlocked()
            if action == "toggle":
                st["running"] = not st["running"]
            elif action == "reset":
                st["running"] = False
                st["remainingSec"] = (st["breakMinutes"] if st["isBreak"] else st["focusMinutes"]) * 60
            elif action == "skip":
                st["running"] = False
                st["isBreak"] = not st["isBreak"]
                st["remainingSec"] = (st["breakMinutes"] if st["isBreak"] else st["focusMinutes"]) * 60
            elif action == "toggleGuard":
                st["guardEnabled"] = not st["guardEnabled"]
            elif action in ("preset15", "preset25", "preset50", "preset90"):
                mins = int(action.replace("preset", ""))
                st.update({"running": False, "isBreak": False, "focusMinutes": mins, "remainingSec": mins * 60})
            elif action == "plus5":
                st["remainingSec"] = min(180 * 60, int(st["remainingSec"]) + 300)
            elif action == "quickLog15":
                self._record_minutes_unlocked(st, 15)
            elif action == "undo15":
                today_s = date.today().isoformat()
                st["minutesToday"] = max(0, int(st.get("minutesToday", 0)) - 15)
                st["sessionsToday"] = max(0, int(st.get("sessionsToday", 0)) - 1)
                hist = dict(st.get("history") or {})
                if today_s in hist:
                    rem = max(0, int(hist[today_s]) - 15)
                    if rem > 0:
                        hist[today_s] = rem
                    else:
                        hist.pop(today_s, None)
                st["history"] = hist
            elif action == "resetToday":
                st["minutesToday"] = 0
                st["sessionsToday"] = 0
                hist = dict(st.get("history") or {})
                hist.pop(date.today().isoformat(), None)
                st["history"] = hist
            self._save_unlocked(st)
        return None

    def send_command(self, action: str) -> str | None:
        if action not in ("toggle", "reset", "skip", "toggleGuard", "preset15", "preset25", "preset50", "preset90", "plus5", "quickLog15", "undo15", "resetToday"):
            raise ValueError("Invalid focus action")
        if action == "quickLog15":
            now = time.monotonic()
            if now - self._last_manual_log < 5.0:
                return "Wait 5s between manual +15m logs."
            self._last_manual_log = now
        if self._is_qsbar_focus_active():
            before = self.read_live().get("updatedAt", 0)
            cmd_file = self.ryoku_dir / "cmd.json"
            atomic_write_text(cmd_file, json.dumps({"seq": uuid.uuid4().hex[:10], "action": action, "ts": datetime.now().isoformat()}))
            for _ in range(10):
                time.sleep(0.05)
                if self.read_live().get("updatedAt", 0) != before:
                    return None
        return self._apply_direct(action)

    def _check_linux_guard(self, st: dict[str, Any]) -> None:
        if not (sys.platform.startswith("linux") and shutil.which("hyprctl") and st.get("running") and not st.get("isBreak") and st.get("guardEnabled")):
            return
        blocked = ["steam", "heroic", "lutris", "tlauncher", "minecraft"]
        try:
            env = build_gui_env()
            res = subprocess.run(["hyprctl", "-j", "activewindow"], env=env, capture_output=True, text=True, timeout=1.5, check=False)
            if res.returncode == 0 and res.stdout.strip():
                win = json.loads(res.stdout)
                cls = str(win.get("class") or win.get("initialClass") or "").lower()
                addr = str(win.get("address") or "").strip()
                if cls and addr and any(b in cls for b in blocked):
                    subprocess.run(["hyprctl", "dispatch", "movetoworkspacesilent", f"special:distraction,address:{addr}"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=1.5, check=False)
        except Exception:
            pass

    def tick_once(self) -> None:
        if self._is_qsbar_focus_active():
            return
        snap: dict[str, Any] | None = None
        with self._lock:
            st = self._read_unlocked()
            if not st.get("running"):
                return
            rem = int(st.get("remainingSec", 0))
            if rem > 1:
                st["remainingSec"] = rem - 1
                self._save_unlocked(st)
                snap = dict(st)
            else:
                st["running"] = False
                if not st.get("isBreak"):
                    self._record_minutes_unlocked(st, int(st.get("focusMinutes", 50)))
                    st["isBreak"] = True
                    st["remainingSec"] = int(st.get("breakMinutes", 10)) * 60
                else:
                    st["isBreak"] = False
                    st["remainingSec"] = int(st.get("focusMinutes", 50)) * 60
                self._save_unlocked(st)
        if snap:
            self._check_linux_guard(snap)

    def start_background_loop(self) -> None:
        def loop() -> None:
            while True:
                time.sleep(1.0)
                with contextlib.suppress(Exception):
                    self.tick_once()

        threading.Thread(target=loop, daemon=True).start()

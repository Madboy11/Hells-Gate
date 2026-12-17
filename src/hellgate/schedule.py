"""Cross-platform Routine Tracker, To-Do List, Habit Streaks, History & Time Audit."""
from __future__ import annotations

import json
import re
import threading
import uuid
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from .config import atomic_write_text

DAY_KEYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
DAY_NAMES = {
    "mon": "Monday",
    "tue": "Tuesday",
    "wed": "Wednesday",
    "thu": "Thursday",
    "fri": "Friday",
    "sat": "Saturday",
    "sun": "Sunday",
}
DEFAULT_CATEGORIES = [
    {"id": "gate", "label": "Exam / Sprint", "color": "#f97316"},
    {"id": "study", "label": "Study Pathway", "color": "#e59f3e"},
    {"id": "work", "label": "Deep Work", "color": "#38bdf8"},
    {"id": "workout", "label": "Workout", "color": "#4ade80"},
    {"id": "leisure", "label": "Break / Life", "color": "#c084fc"},
]


def today_str() -> str:
    return date.today().isoformat()


def day_key_for_date(d: date | None = None) -> str:
    target = d or date.today()
    return DAY_KEYS[target.weekday()]


def date_for_day_key(day_key: str, base: date | None = None) -> str:
    b = base or date.today()
    monday = b - timedelta(days=b.weekday())
    idx = DAY_KEYS.index(day_key) if day_key in DAY_KEYS else b.weekday()
    return (monday + timedelta(days=idx)).isoformat()


def parse_start_time_minutes(time_str: str | None) -> int:
    if not time_str:
        return 10**9
    s = time_str.strip()
    if not s:
        return 10**9

    m = re.match(r"^(\d{1,2})(?::(\d{2}))?\s*(am|pm)", s, re.I)
    if m:
        h = int(m.group(1))
        mins = int(m.group(2) or 0)
        is_pm = m.group(3).lower() == "pm"
        if is_pm and h < 12:
            h += 12
        if not is_pm and h == 12:
            h = 0
        return h * 60 + mins

    m = re.match(r"^(\d{1,2}):(\d{2})", s)
    if m:
        return int(m.group(1)) * 60 + int(m.group(2))

    m = re.match(r"^(\d{2})(\d{2})", s)
    if m:
        h, mins = int(m.group(1)), int(m.group(2))
        if 0 <= h <= 24 and 0 <= mins < 60:
            return h * 60 + mins

    m = re.match(r"^(\d{1,2})(?:\s*[-–—]|\s+to\b|\s*$)", s, re.I)
    if m:
        h = int(m.group(1))
        if 0 <= h <= 24:
            return h * 60

    first = re.split(r"[-–—]|\s+to\s+", s, flags=re.I)[0].strip()
    m = re.search(r"(\d{1,2}):(\d{2})", first)
    if m:
        return int(m.group(1)) * 60 + int(m.group(2))
    return 10**9


def sort_tasks_by_start_time(tasks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    def key_fn(t: dict[str, Any]) -> int:
        ts = t.get("time") or t.get("timeSlot") or ""
        if t.get("taskType") == "timed_note" and (not ts or ts.strip().upper() == "ANYTIME"):
            ts = "14:00"
        return parse_start_time_minutes(ts)

    return sorted(tasks, key=key_fn)


def parse_time_slot_range(time_str: str | None, default_dur: int = 60) -> tuple[int, int] | None:
    if not time_str or not time_str.strip():
        return None
    parts = re.split(r"\s*[-–—]\s*|\s+to\s+", time_str.strip(), flags=re.I)
    if len(parts) >= 2:
        st = parse_start_time_minutes(parts[0])
        en = parse_start_time_minutes(parts[1])
        if st < 10**8 and en < 10**8 and en > st:
            return (st, en)
        if st < 10**8:
            return (st, min(1439, st + default_dur))
    st = parse_start_time_minutes(time_str)
    if st < 10**8:
        return (st, min(1439, st + default_dur))
    return None


def is_task_active_for_date(task: dict[str, Any], date_str: str) -> bool:
    if task.get("oneTimeDate"):
        return task["oneTimeDate"] == date_str
    return task.get("isRepetitive") is not False


def infer_category(text: str) -> str:
    low = text.lower()
    if re.search(r"\b(gate|pyq|algo|algorithms|dbms|os|toc|compiler|coa|digital logic|network|aptitude|discrete|mock|revision)\b", low):
        return "gate"
    if re.search(r"\b(study|course|chapter|unit|roadmap|lecture|notes)\b", low):
        return "study"
    if re.search(r"\b(workout|gym|lift|cardio|run|running|bench|squat|deadlift|push|pull|legs|stretch|training|fitness)\b", low):
        return "workout"
    if re.search(r"\b(relax|break|dinner|lunch|breakfast|meal|coffee|tea|walk|nap|movie|chill|gaming|friends|game|music)\b", low):
        return "leisure"
    return "work"


def parse_recurrence_tag(text: str, default_day: str) -> tuple[list[str], bool, str]:
    m = re.search(r"\[([a-zA-Z0-9,\s\-]+)\]", text)
    if not m:
        return ([default_day], True, text.strip())
    raw_tag = m.group(1).lower().strip()
    clean = re.sub(r"\s+", " ", text.replace(m.group(0), "")).strip()

    if raw_tag in ("daily", "everyday", "all", "all days"):
        return (list(DAY_KEYS), True, clean)
    if raw_tag in ("weekdays", "m-f", "mon-fri"):
        return (["mon", "tue", "wed", "thu", "fri"], True, clean)
    if raw_tag in ("weekends", "sat-sun", "sat,sun"):
        return (["sat", "sun"], True, clean)
    if raw_tag in ("once", "today", "single"):
        return ([default_day], False, clean)
    if raw_tag == "mwf":
        return (["mon", "wed", "fri"], True, clean)
    if raw_tag in ("tts", "tth"):
        return (["tue", "thu", "sat"], True, clean)

    matched: list[str] = []
    for tok in [t.strip() for t in re.split(r"[,\s]+", raw_tag) if t.strip()]:
        for dk, prefix in [("mon", "m"), ("tue", "tu"), ("wed", "w"), ("thu", "th"), ("fri", "f"), ("sat", "sa"), ("sun", "su")]:
            if (tok.startswith(dk) or tok == prefix) and dk not in matched:
                matched.append(dk)
                break
    return (matched or [default_day], True, clean)


def parse_bulk_line(raw_line: str, default_day: str) -> dict[str, Any]:
    repeat_days, is_rep, clean_text = parse_recurrence_tag(raw_line, default_day)
    line = clean_text.strip()
    if not line:
        return {"rawLine": raw_line, "isValid": False, "errorMessage": "Empty line"}

    m = re.match(r"^(\d{1,2}):(\d{2})\s*(?:[-–—]|to)\s*(\d{1,2}):(\d{2})\s*[:\s-]*(.*)$", line, re.I)
    if m:
        sh, sm, eh, em = int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4))
        title = m.group(5).strip()
        if not (0 <= sh <= 23 and 0 <= sm <= 59 and 0 <= eh <= 23 and 0 <= em <= 59):
            return {"rawLine": raw_line, "isValid": False, "errorMessage": "Invalid 24h time"}
        start_m = sh * 60 + sm
        end_m = eh * 60 + em
        dur = end_m - start_m
        if dur <= 0:
            dur += 1440
        slot = f"{sh:02d}:{sm:02d} - {eh:02d}:{em:02d}"
    else:
        m2 = re.match(r"^(\d{1,2}):(\d{2})\s*(?:\((\d+)\s*(?:m|min|mins)?\)|(\d+)\s*(?:m|min|mins))\s*[:\s-]*(.*)$", line, re.I)
        if m2:
            sh, sm = int(m2.group(1)), int(m2.group(2))
            dur = int(m2.group(3) or m2.group(4) or 60)
            title = m2.group(5).strip()
            if not (0 <= sh <= 23 and 0 <= sm <= 59):
                return {"rawLine": raw_line, "isValid": False, "errorMessage": "Invalid 24h time"}
            start_m = sh * 60 + sm
            end_m = (start_m + dur) % 1440
            slot = f"{sh:02d}:{sm:02d} - {end_m // 60:02d}:{end_m % 60:02d}"
        else:
            m3 = re.match(r"^(\d{1,2}):(\d{2})\s*[:\s-]*(.*)$", line, re.I)
            if m3:
                sh, sm = int(m3.group(1)), int(m3.group(2))
                title = m3.group(3).strip()
                if not (0 <= sh <= 23 and 0 <= sm <= 59):
                    return {"rawLine": raw_line, "isValid": False, "errorMessage": "Invalid 24h time"}
                start_m = sh * 60 + sm
                dur = 45
                end_m = (start_m + dur) % 1440
                slot = f"{sh:02d}:{sm:02d} - {end_m // 60:02d}:{end_m % 60:02d}"
            else:
                slot = "19:00 - 20:00"
                start_m, end_m, dur = 1140, 1200, 60
                title = line

    return {
        "rawLine": raw_line,
        "isValid": bool(title),
        "title": title or "Untitled Task",
        "timeSlot": slot,
        "startMinutes": start_m,
        "endMinutes": end_m,
        "durationMinutes": dur,
        "category": infer_category(title),
        "isRepetitive": is_rep,
        "repeatDays": repeat_days,
        "errorMessage": None if title else "Missing task title",
    }


def parse_bulk_text(raw_text: str, default_day: str) -> list[dict[str, Any]]:
    return [parse_bulk_line(ln.strip(), default_day) for ln in raw_text.splitlines() if ln.strip()]


def is_same_routine(a: dict[str, Any], b: dict[str, Any]) -> bool:
    if a.get("id") and a.get("id") == b.get("id"):
        return True
    return (
        (a.get("title") or "").strip().lower() == (b.get("title") or "").strip().lower()
        and (a.get("category") or "") == (b.get("category") or "")
    )


def apply_task_scope_action(schedules: dict[str, Any], target_task: dict[str, Any], action: str, scope: str, day_key: str) -> dict[str, Any]:
    days_to_touch = [day_key] if scope == "today" else list(DAY_KEYS)
    for dk in days_to_touch:
        sched = schedules.get(dk)
        if not sched:
            continue
        tasks = sched.get("tasks", [])
        if action == "delete":
            sched["tasks"] = [t for t in tasks if not is_same_routine(t, target_task)]
        elif action == "park":
            for t in tasks:
                if is_same_routine(t, target_task):
                    t["isScheduled"] = False
        elif action == "restore":
            for t in tasks:
                if is_same_routine(t, target_task):
                    t["isScheduled"] = True
    return schedules


def is_loggable_routine_task(task: dict[str, Any]) -> bool:
    tt = task.get("taskType")
    if tt in ("untimed_checklist", "untimed_note", "timed_note"):
        return False
    if task.get("isUntimed") is True:
        return False
    t_str = (task.get("time") or task.get("timeSlot") or "").strip().upper()
    if t_str in ("", "ANYTIME"):
        return False
    return task.get("details") not in ("Daily reference note.", "Untimed to-do item.", "Scratchpad item.")


def get_week_info_for_date(date_str: str) -> dict[str, Any]:
    parts = date_str.split("-")
    year = parts[0] if len(parts) >= 1 else "2026"
    month = parts[1] if len(parts) >= 2 else "12"
    day = int(parts[2]) if len(parts) >= 3 else 1
    y, m = int(year), int(month)
    next_m = date(y + (1 if m == 12 else 0), 1 if m == 12 else m + 1, 1)
    last_day = (next_m - timedelta(days=1)).day

    if day <= 7:
        wn, sd, ed = 1, 1, 7
    elif day <= 14:
        wn, sd, ed = 2, 8, 14
    elif day <= 21:
        wn, sd, ed = 3, 15, 21
    elif day <= 28:
        wn, sd, ed = 4, 22, 28
    else:
        wn, sd, ed = 5, 29, last_day

    mk = f"{year}-{month}"
    return {
        "weekId": f"{mk}-W{wn}",
        "weekNumber": wn,
        "label": f"Week {wn} ({month}/{sd:02d} to {month}/{ed:02d})",
        "startDate": f"{mk}-{sd:02d}",
        "endDate": f"{mk}-{ed:02d}",
    }


def _clean_schedules() -> dict[str, Any]:
    return {
        dk: {"dayKey": dk, "dayName": DAY_NAMES[dk], "code": dk.upper(), "tasks": []}
        for dk in DAY_KEYS
    }


def default_store() -> dict[str, Any]:
    return {
        "version": 1,
        "schedules": _clean_schedules(),
        "completedByDate": {},
        "trackedTimeByDate": {},
        "dayLogs": {},
        "todos": [],
        "habits": [],
        "habitLogs": {},
        "categories": list(DEFAULT_CATEGORIES),
        "activeTaskId": "",
        "stopwatch": {"running": False, "taskId": "", "startedAtMs": 0},
    }


def _recompute_day_record(date_str: str, store: dict[str, Any], day_key: str | None = None) -> dict[str, Any]:
    d_obj = date.fromisoformat(date_str)
    dk = day_key or day_key_for_date(d_obj)
    completed_ids = set(store["completedByDate"].get(date_str, []))
    time_map = store["trackedTimeByDate"].get(date_str, {})
    sched_tasks = (store["schedules"].get(dk) or {}).get("tasks", [])

    existing = store["dayLogs"].get(date_str)
    logs_by_id: dict[str, dict[str, Any]] = {}
    if existing:
        for lt in existing.get("tasks", []):
            if is_loggable_routine_task(lt):
                logs_by_id[lt["taskId"]] = dict(lt)

    for st in sched_tasks:
        if not is_task_active_for_date(st, date_str) or not is_loggable_routine_task(st):
            continue
        if st.get("isScheduled", True) is False and time_map.get(st["id"], 0) == 0 and st["id"] not in completed_ids:
            continue
        tid = st["id"]
        spent = int(time_map.get(tid, (logs_by_id.get(tid) or {}).get("timeSpentMinutes", 0)))
        done = (tid in completed_ids) or bool((logs_by_id.get(tid) or {}).get("completed", False))
        logs_by_id[tid] = {
            "taskId": tid,
            "title": st["title"],
            "category": st.get("category", "work"),
            "timeSpentMinutes": max(0, spent),
            "completed": done,
            "isScheduled": st.get("isScheduled", True),
            "isRepetitive": st.get("isRepetitive", True),
            "timeSlot": st.get("time", ""),
            "details": st.get("details", ""),
            "taskType": st.get("taskType", "timed_routine"),
        }

    tasks_list = sorted(logs_by_id.values(), key=lambda x: parse_start_time_minutes(x.get("timeSlot", "")))
    rec = {
        "date": date_str,
        "dayKey": dk,
        "dayName": DAY_NAMES.get(dk, dk),
        "tasks": tasks_list,
        "totalTimeMinutes": sum(int(t.get("timeSpentMinutes", 0)) for t in tasks_list),
        "completedCount": sum(1 for t in tasks_list if t.get("completed")),
        "totalTasksCount": len(tasks_list),
    }
    store["dayLogs"][date_str] = rec
    return rec


def build_hierarchy_metrics(store: dict[str, Any]) -> list[dict[str, Any]]:
    _recompute_day_record(today_str(), store)
    months: dict[str, dict[str, Any]] = {}
    for d_str in sorted(store["dayLogs"].keys()):
        day_rec = store["dayLogs"][d_str]
        if not day_rec.get("tasks") and day_rec.get("totalTimeMinutes", 0) == 0:
            continue
        dt = date.fromisoformat(d_str)
        mk = f"{dt.year:04d}-{dt.month:02d}"
        if mk not in months:
            months[mk] = {
                "monthKey": mk,
                "monthName": dt.strftime("%B %Y"),
                "year": dt.year,
                "monthIndex": dt.month - 1,
                "weeksMap": {},
            }
        wi = get_week_info_for_date(d_str)
        wid = wi["weekId"]
        wmap = months[mk]["weeksMap"]
        if wid not in wmap:
            wmap[wid] = {
                "weekId": wid,
                "weekNumber": wi["weekNumber"],
                "label": wi["label"],
                "startDate": wi["startDate"],
                "endDate": wi["endDate"],
                "days": [],
                "totalTimeMinutes": 0,
                "completedCount": 0,
                "totalTasksCount": 0,
            }
        wmap[wid]["days"].append(day_rec)

    out_months = []
    for mk in sorted(months.keys(), reverse=True):
        m = months[mk]
        weeks = []
        for wk in sorted(m["weeksMap"].values(), key=lambda w: w["weekNumber"], reverse=True):
            wk["days"].sort(key=lambda d: d["date"], reverse=True)
            wk["totalTimeMinutes"] = sum(d["totalTimeMinutes"] for d in wk["days"])
            wk["completedCount"] = sum(d["completedCount"] for d in wk["days"])
            wk["totalTasksCount"] = sum(d["totalTasksCount"] for d in wk["days"])
            weeks.append(wk)
        out_months.append(
            {
                "monthKey": mk,
                "monthName": m["monthName"],
                "weeks": weeks,
                "totalTimeMinutes": sum(w["totalTimeMinutes"] for w in weeks),
                "completedCount": sum(w["completedCount"] for w in weeks),
                "totalTasksCount": sum(w["totalTasksCount"] for w in weeks),
            }
        )
    return out_months


def build_task_time_audit(store: dict[str, Any]) -> list[dict[str, Any]]:
    _recompute_day_record(today_str(), store)
    agg: dict[str, dict[str, Any]] = {}
    for d_str in sorted(store["dayLogs"].keys()):
        day_rec = store["dayLogs"][d_str]
        for t in day_rec.get("tasks", []):
            if not is_loggable_routine_task(t):
                continue
            mins = int(t.get("timeSpentMinutes", 0))
            done = bool(t.get("completed"))
            if mins <= 0 and not done:
                continue
            key = (t.get("title") or "").strip().lower() + "::" + (t.get("category") or "work")
            if key not in agg:
                agg[key] = {
                    "taskId": t.get("taskId", key),
                    "title": t.get("title", "Untitled"),
                    "category": t.get("category", "work"),
                    "isRepetitive": bool(t.get("isRepetitive", True)),
                    "totalTimeMinutes": 0,
                    "completedSessionsCount": 0,
                    "totalSessionsCount": 0,
                    "firstTrackedDate": d_str,
                    "lastTrackedDate": d_str,
                }
            a = agg[key]
            a["totalTimeMinutes"] += mins
            a["totalSessionsCount"] += 1
            if done:
                a["completedSessionsCount"] += 1
            if d_str > a["lastTrackedDate"]:
                a["lastTrackedDate"] = d_str
    items = list(agg.values())
    items.sort(key=lambda x: (-x["totalTimeMinutes"], -x["completedSessionsCount"], x["title"].lower()))
    return items


def _monday_of_week(d_str: str) -> date:
    d = date.fromisoformat(d_str)
    return d - timedelta(days=d.weekday())


def calculate_habit_stats(habit: dict[str, Any], logs: dict[str, list[str]], ref_date_str: str | None = None) -> dict[str, Any]:
    hid = habit["id"]
    target = max(1, min(7, int(habit.get("targetDaysPerWeek", 7))))
    t_str = ref_date_str or today_str()
    today_done = hid in logs.get(t_str, [])

    curr_mon = _monday_of_week(t_str)
    curr_week_dates = [(curr_mon + timedelta(days=i)).isoformat() for i in range(7)]
    curr_week_done = sum(1 for d in curr_week_dates if hid in logs.get(d, []))

    running_streak = curr_week_done
    created_at = habit.get("createdAt") or "2026-09-01"
    created_mon = _monday_of_week(created_at)

    week_off = -1
    while week_off >= -104:
        past_mon = curr_mon + timedelta(days=week_off * 7)
        past_sun = past_mon + timedelta(days=6)
        if past_sun.isoformat() < created_at and past_mon < created_mon:
            break
        past_dates = [(past_mon + timedelta(days=i)).isoformat() for i in range(7)]
        cnt = sum(1 for d in past_dates if hid in logs.get(d, []))
        if cnt >= target:
            running_streak += cnt
            week_off -= 1
        else:
            break

    all_logged = sorted(d for d, ids in logs.items() if hid in ids)
    best_streak = running_streak
    if all_logged:
        earliest = min(all_logged[0], created_at)
        cur = _monday_of_week(earliest)
        acc = 0
        comp_best = 0
        while cur <= curr_mon:
            wdates = [(cur + timedelta(days=i)).isoformat() for i in range(7)]
            c = sum(1 for d in wdates if hid in logs.get(d, []))
            if cur == curr_mon:
                comp_best = max(comp_best, acc + c)
            else:
                if c >= target:
                    acc += c
                    comp_best = max(comp_best, acc)
                else:
                    acc = 0
            cur += timedelta(days=7)
        best_streak = max(comp_best, running_streak)

    letters = ["M", "T", "W", "T", "F", "S", "S"]
    t_date = date.fromisoformat(t_str)
    trail_7d = [
        {"dateStr": (t_date + timedelta(days=i)).isoformat(), "dayLabel": letters[(t_date + timedelta(days=i)).weekday()], "completed": hid in logs.get((t_date + timedelta(days=i)).isoformat(), [])}
        for i in range(-6, 1)
    ]
    done_30 = sum(1 for i in range(-29, 1) if hid in logs.get((t_date + timedelta(days=i)).isoformat(), []))

    return {
        "currentStreak": running_streak,
        "bestStreak": best_streak,
        "totalCompletions": len(all_logged),
        "completionRate30d": round((done_30 / 30) * 100),
        "currentWeekCompleted": curr_week_done,
        "targetDaysPerWeek": target,
        "isTargetMetThisWeek": curr_week_done >= target,
        "historyTrail7d": trail_7d,
        "isCompletedToday": today_done,
    }


def build_template_schedules(name: str) -> dict[str, Any]:
    scheds = _clean_schedules()
    if name == "clean_slate":
        return scheds

    blocks = [
        ("07:00 - 09:00", "Core Study Concept Block (Lectures + Notes)", "study", 120, DAY_KEYS),
        ("09:30 - 11:30", "Problem Drill + Error Log Analysis", "study", 120, DAY_KEYS),
        ("14:00 - 15:30", "Deep Work / Active Project Execution", "work", 90, ["mon", "tue", "wed", "thu", "fri"]),
        ("18:30 - 19:30", "Workout / Walk & Recovery", "workout", 60, DAY_KEYS),
        ("20:30 - 21:30", "Notes Review + Spaced Revision", "study", 60, DAY_KEYS),
        ("10:00 - 13:00", "Full-Length Practice Assessment + Audit", "gate", 180, ["sun"]),
    ]
    for slot, title, cat, dur, rdays in blocks:
        tid = f"tpl-{uuid.uuid4().hex[:8]}"
        for dk in rdays:
            scheds[dk]["tasks"].append(
                {
                    "id": tid,
                    "time": slot,
                    "title": title,
                    "category": cat,
                    "details": "Sprint template block",
                    "durationMinutes": dur,
                    "isScheduled": True,
                    "isRepetitive": True,
                    "repeatDays": list(rdays),
                    "isCustom": False,
                    "taskType": "timed_routine",
                    "isCheckable": True,
                    "isUntimed": False,
                }
            )
    for dk in DAY_KEYS:
        scheds[dk]["tasks"] = sort_tasks_by_start_time(scheds[dk]["tasks"])
    return scheds


class ScheduleStore:
    """Thread-safe JSON-backed Routine, Habit, To-Do, and Stopwatch store."""

    def __init__(self, store_path: Path) -> None:
        self.store_path = store_path
        self._lock = threading.RLock()

    def _load_unlocked(self) -> dict[str, Any]:
        if self.store_path.is_file():
            try:
                d = json.loads(self.store_path.read_text(encoding="utf-8"))
                if isinstance(d, dict) and isinstance(d.get("schedules"), dict):
                    base = default_store()
                    base.update(d)
                    for dk in DAY_KEYS:
                        if dk not in base["schedules"]:
                            base["schedules"][dk] = {"dayKey": dk, "dayName": DAY_NAMES[dk], "code": dk.upper(), "tasks": []}
                    return base
            except (OSError, ValueError):
                pass
        return default_store()

    def _save_unlocked(self, store: dict[str, Any]) -> None:
        atomic_write_text(self.store_path, json.dumps(store, indent=2) + "\n")

    def get_day_snapshot(self, day_key: str | None = None, target_date: str | None = None) -> dict[str, Any]:
        with self._lock:
            store = self._load_unlocked()
            dk = day_key if day_key in DAY_KEYS else day_key_for_date()
            d_str = target_date or date_for_day_key(dk)
            now = datetime.now()
            now_mins = now.hour * 60 + now.minute

            raw_tasks = (store["schedules"].get(dk) or {}).get("tasks", [])
            active_tasks = sort_tasks_by_start_time([t for t in raw_tasks if is_task_active_for_date(t, d_str)])
            completed_set = set(store["completedByDate"].get(d_str, []))
            time_map = store["trackedTimeByDate"].get(d_str, {})

            scheduled, parked, scratchpad = [], [], []
            current_directive, next_directive = None, None

            for t in active_tasks:
                item = dict(t)
                item["completed"] = t["id"] in completed_set
                item["timeSpentMinutes"] = int(time_map.get(t["id"], 0))
                if t.get("taskType") in ("untimed_checklist", "untimed_note") or t.get("isUntimed"):
                    scratchpad.append(item)
                    continue
                if t.get("isScheduled", True) is False:
                    parked.append(item)
                    continue
                scheduled.append(item)
                if d_str == today_str():
                    rng = parse_time_slot_range(t.get("time"), int(t.get("durationMinutes", 60)))
                    if rng:
                        if rng[0] <= now_mins < rng[1] and current_directive is None:
                            current_directive = {**item, "minutesRemaining": rng[1] - now_mins}
                        elif rng[0] > now_mins and next_directive is None:
                            next_directive = {**item, "startsInMinutes": rng[0] - now_mins}

            habits_out = [{**h, "stats": calculate_habit_stats(h, store["habitLogs"], today_str())} for h in store["habits"]]
            todos_sorted = sorted(store["todos"], key=lambda x: (bool(x.get("completed")), not bool(x.get("pinned")), x.get("createdAt", "")))

            return {
                "todayStr": today_str(),
                "todayKey": day_key_for_date(),
                "selectedDay": dk,
                "selectedDate": d_str,
                "categories": store["categories"],
                "scheduledTasks": scheduled,
                "parkedTasks": parked,
                "scratchpad": scratchpad,
                "totalLoggedToday": sum(t["timeSpentMinutes"] for t in scheduled if is_loggable_routine_task(t)),
                "completedCountToday": sum(1 for t in scheduled if t["completed"] and is_loggable_routine_task(t)),
                "totalCountToday": sum(1 for t in scheduled if is_loggable_routine_task(t)),
                "currentDirective": current_directive,
                "nextDirective": next_directive,
                "activeTaskId": store.get("activeTaskId", ""),
                "stopwatch": store.get("stopwatch", {"running": False, "taskId": "", "startedAtMs": 0}),
                "todos": todos_sorted,
                "habits": habits_out,
                "hierarchy": build_hierarchy_metrics(store),
                "audit": build_task_time_audit(store),
            }

    def get_compact_summary(self) -> dict[str, Any]:
        snap = self.get_day_snapshot()
        undone_todos = [t for t in snap["todos"] if not t.get("completed")]
        return {
            "todayStr": snap["todayStr"],
            "selectedDay": snap["todayKey"],
            "totalLoggedToday": snap["totalLoggedToday"],
            "completedCountToday": snap["completedCountToday"],
            "totalCountToday": snap["totalCountToday"],
            "currentDirective": snap["currentDirective"],
            "nextDirective": snap["nextDirective"],
            "scheduledTasks": snap["scheduledTasks"][:8],
            "todos": undone_todos[:8],
            "undoneTodoCount": len(undone_todos),
            "habits": [
                {
                    "id": h["id"],
                    "title": h["title"],
                    "category": h.get("category", "work"),
                    "streak": h["stats"]["currentStreak"],
                    "bestStreak": h["stats"]["bestStreak"],
                    "doneToday": h["stats"]["isCompletedToday"],
                    "target": h["stats"]["targetDaysPerWeek"],
                    "weekDone": h["stats"]["currentWeekCompleted"],
                    "trail7d": h["stats"]["historyTrail7d"],
                }
                for h in snap["habits"][:8]
            ],
        }

    def add_task(self, day_key: str, target_date: str, payload: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            store = self._load_unlocked()
            dk = day_key if day_key in DAY_KEYS else day_key_for_date()
            d_str = target_date or date_for_day_key(dk)
            title = str(payload.get("title") or "").strip()
            if not title:
                raise ValueError("Task title is required.")
            tt = str(payload.get("taskType") or "timed_routine")
            is_untimed = tt in ("untimed_checklist", "untimed_note")
            time_str = "ANYTIME" if is_untimed else str(payload.get("time") or "09:00 - 10:00").strip()
            dur = 0 if is_untimed else max(5, min(720, int(payload.get("durationMinutes", 60))))
            cat = str(payload.get("category") or infer_category(title)).strip()
            details = str(payload.get("details") or "").strip()
            is_rep = bool(payload.get("isRepetitive", True))
            repeat_days = [d for d in (payload.get("repeatDays") or [dk]) if d in DAY_KEYS] or [dk]
            one_date = None if is_rep else d_str

            task_obj = {
                "id": f"task-{uuid.uuid4().hex[:8]}",
                "time": time_str,
                "title": title,
                "category": cat,
                "details": details,
                "durationMinutes": dur,
                "isScheduled": True,
                "isRepetitive": is_rep,
                "repeatDays": repeat_days if is_rep else [dk],
                "oneTimeDate": one_date,
                "isCustom": True,
                "taskType": tt,
                "isCheckable": tt not in ("untimed_note", "timed_note"),
                "isUntimed": is_untimed,
            }
            for d in (task_obj["repeatDays"] if is_rep else [dk]):
                sched = store["schedules"].get(d)
                if sched is not None:
                    sched["tasks"].append(dict(task_obj))
                    sched["tasks"] = sort_tasks_by_start_time(sched["tasks"])
            _recompute_day_record(d_str, store, dk)
            self._save_unlocked(store)
            return task_obj

    def toggle_task_done(self, date_str: str, task_id: str) -> bool:
        with self._lock:
            store = self._load_unlocked()
            d_str = date_str or today_str()
            lst = list(store["completedByDate"].get(d_str, []))
            if task_id in lst:
                lst = [x for x in lst if x != task_id]
                now_done = False
            else:
                lst.append(task_id)
                now_done = True
            store["completedByDate"][d_str] = lst
            _recompute_day_record(d_str, store)
            self._save_unlocked(store)
            return now_done

    def log_task_time(self, date_str: str, task_id: str, delta_minutes: int) -> int:
        with self._lock:
            store = self._load_unlocked()
            d_str = date_str or today_str()
            tmap = dict(store["trackedTimeByDate"].get(d_str, {}))
            nxt = max(0, int(tmap.get(task_id, 0)) + int(delta_minutes))
            tmap[task_id] = nxt
            store["trackedTimeByDate"][d_str] = tmap
            store["activeTaskId"] = task_id
            _recompute_day_record(d_str, store)
            self._save_unlocked(store)
            return nxt

    def scope_task_action(self, action: str, scope: str, day_key: str, task_id: str) -> None:
        with self._lock:
            store = self._load_unlocked()
            dk = day_key if day_key in DAY_KEYS else day_key_for_date()
            target = next((t for t in (store["schedules"].get(dk) or {}).get("tasks", []) if t.get("id") == task_id), None)
            if not target:
                for d in DAY_KEYS:
                    target = next((t for t in (store["schedules"].get(d) or {}).get("tasks", []) if t.get("id") == task_id), None)
                    if target:
                        break
            if target:
                apply_task_scope_action(store["schedules"], target, action, scope, dk)
                _recompute_day_record(date_for_day_key(dk), store, dk)
                self._save_unlocked(store)

    def day_park_restore(self, day_key: str, action: str) -> None:
        with self._lock:
            store = self._load_unlocked()
            dk = day_key if day_key in DAY_KEYS else day_key_for_date()
            sched = store["schedules"].get(dk)
            if sched:
                for t in sched.get("tasks", []):
                    if not t.get("isUntimed"):
                        t["isScheduled"] = (action == "restoreAll")
                _recompute_day_record(date_for_day_key(dk), store, dk)
                self._save_unlocked(store)

    def bulk_commit(self, raw_text: str, default_day: str) -> int:
        with self._lock:
            store = self._load_unlocked()
            dk = default_day if default_day in DAY_KEYS else day_key_for_date()
            drafts = [d for d in parse_bulk_text(raw_text, dk) if d.get("isValid")]
            for d in drafts:
                tid = f"task-{uuid.uuid4().hex[:8]}"
                is_rep = bool(d.get("isRepetitive", True))
                rdays = [x for x in (d.get("repeatDays") or [dk]) if x in DAY_KEYS] or [dk]
                task_obj = {
                    "id": tid,
                    "time": d["timeSlot"],
                    "title": d["title"],
                    "category": d["category"],
                    "details": "Bulk ingested schedule task.",
                    "durationMinutes": int(d["durationMinutes"]),
                    "isScheduled": True,
                    "isRepetitive": is_rep,
                    "repeatDays": rdays,
                    "oneTimeDate": None if is_rep else date_for_day_key(rdays[0]),
                    "isCustom": True,
                    "taskType": "timed_routine",
                    "isCheckable": True,
                    "isUntimed": False,
                }
                for target_day in (rdays if is_rep else [rdays[0]]):
                    store["schedules"][target_day]["tasks"].append(dict(task_obj))
                    store["schedules"][target_day]["tasks"] = sort_tasks_by_start_time(store["schedules"][target_day]["tasks"])
            _recompute_day_record(today_str(), store)
            self._save_unlocked(store)
            return len(drafts)

    def apply_template(self, name: str) -> None:
        with self._lock:
            store = self._load_unlocked()
            store["schedules"] = build_template_schedules(name)
            _recompute_day_record(today_str(), store)
            self._save_unlocked(store)

    def edit_history_task(self, date_str: str, task_id: str, delta_minutes: int = 0, toggle_done: bool = False) -> None:
        with self._lock:
            store = self._load_unlocked()
            rec = store["dayLogs"].get(date_str)
            tmap = dict(store["trackedTimeByDate"].get(date_str, {}))
            clist = list(store["completedByDate"].get(date_str, []))
            if delta_minutes != 0:
                prev = int(tmap.get(task_id, 0))
                if rec and task_id not in tmap:
                    for lt in rec.get("tasks", []):
                        if lt.get("taskId") == task_id:
                            prev = int(lt.get("timeSpentMinutes", 0))
                            break
                tmap[task_id] = max(0, prev + int(delta_minutes))
                store["trackedTimeByDate"][date_str] = tmap
            if toggle_done:
                if task_id in clist:
                    clist = [x for x in clist if x != task_id]
                else:
                    clist.append(task_id)
                store["completedByDate"][date_str] = clist
            if rec:
                for lt in rec.get("tasks", []):
                    if lt.get("taskId") == task_id:
                        if delta_minutes != 0:
                            lt["timeSpentMinutes"] = tmap.get(task_id, 0)
                        if toggle_done:
                            lt["completed"] = not bool(lt.get("completed"))
                rec["totalTimeMinutes"] = sum(int(t.get("timeSpentMinutes", 0)) for t in rec.get("tasks", []))
                rec["completedCount"] = sum(1 for t in rec.get("tasks", []) if t.get("completed"))
            _recompute_day_record(date_str, store)
            self._save_unlocked(store)

    def todo_action(self, action: str, payload: dict[str, Any]) -> list[dict[str, Any]]:
        with self._lock:
            store = self._load_unlocked()
            todos = list(store["todos"])
            if action == "add":
                title = str(payload.get("title") or "").strip()
                if not title:
                    raise ValueError("To-Do title is required.")
                todos.insert(
                    0,
                    {
                        "id": f"todo-{uuid.uuid4().hex[:8]}",
                        "title": title,
                        "notes": str(payload.get("notes") or "").strip(),
                        "completed": False,
                        "pinned": bool(payload.get("pinned", False)),
                        "createdAt": datetime.now().isoformat(timespec="seconds"),
                        "completedAt": None,
                    },
                )
            elif action == "toggle":
                tid = str(payload.get("id") or "")
                for it in todos:
                    if it["id"] == tid:
                        it["completed"] = not bool(it.get("completed"))
                        it["completedAt"] = datetime.now().isoformat(timespec="seconds") if it["completed"] else None
                        break
            elif action == "pin":
                tid = str(payload.get("id") or "")
                for it in todos:
                    if it["id"] == tid:
                        it["pinned"] = not bool(it.get("pinned"))
                        break
            elif action == "delete":
                tid = str(payload.get("id") or "")
                todos = [it for it in todos if it["id"] != tid]
            elif action == "clearDone":
                todos = [it for it in todos if not it.get("completed")]
            store["todos"] = todos
            self._save_unlocked(store)
            return todos

    def habit_action(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            store = self._load_unlocked()
            if action == "add":
                title = str(payload.get("title") or "").strip()
                if not title:
                    raise ValueError("Habit title is required.")
                target = max(1, min(7, int(payload.get("targetDaysPerWeek", 7))))
                cat = str(payload.get("category") or infer_category(title)).strip()
                store["habits"].append(
                    {"id": f"habit-{uuid.uuid4().hex[:8]}", "title": title, "category": cat, "targetDaysPerWeek": target, "createdAt": today_str()}
                )
            elif action == "toggleDate":
                hid = str(payload.get("id") or "")
                d_str = str(payload.get("date") or today_str())
                cur = list(store["habitLogs"].get(d_str, []))
                cur = [x for x in cur if x != hid] if hid in cur else [*cur, hid]
                if cur:
                    store["habitLogs"][d_str] = cur
                else:
                    store["habitLogs"].pop(d_str, None)
            elif action == "delete":
                hid = str(payload.get("id") or "")
                store["habits"] = [h for h in store["habits"] if h["id"] != hid]
                for dk in list(store["habitLogs"].keys()):
                    lst = [x for x in store["habitLogs"][dk] if x != hid]
                    if lst:
                        store["habitLogs"][dk] = lst
                    else:
                        del store["habitLogs"][dk]
            self._save_unlocked(store)
            return {"ok": True}

    def stopwatch_action(self, action: str, task_id: str = "") -> dict[str, Any]:
        with self._lock:
            store = self._load_unlocked()
            sw = dict(store.get("stopwatch") or {"running": False, "taskId": "", "startedAtMs": 0})
            now_ms = int(datetime.now().timestamp() * 1000)
            added_mins = 0
            if action == "start":
                tid = task_id or store.get("activeTaskId") or ""
                sw = {"running": True, "taskId": tid, "startedAtMs": now_ms}
                if tid:
                    store["activeTaskId"] = tid
            elif action == "stop":
                if sw.get("running") and sw.get("startedAtMs"):
                    elapsed_min = max(1, round((now_ms - int(sw["startedAtMs"])) / 60000))
                    tid = sw.get("taskId") or task_id
                    if tid:
                        d_str = today_str()
                        tmap = dict(store["trackedTimeByDate"].get(d_str, {}))
                        tmap[tid] = int(tmap.get(tid, 0)) + elapsed_min
                        store["trackedTimeByDate"][d_str] = tmap
                        _recompute_day_record(d_str, store)
                        added_mins = elapsed_min
                sw = {"running": False, "taskId": "", "startedAtMs": 0}
            store["stopwatch"] = sw
            self._save_unlocked(store)
            return {"stopwatch": sw, "addedMinutes": added_mins}

    def export_backup(self) -> dict[str, Any]:
        with self._lock:
            return {"exportedAt": datetime.now().isoformat(), "source": "hellgate-schedule", "store": self._load_unlocked()}

    def import_backup(self, raw_obj: dict[str, Any]) -> None:
        with self._lock:
            store = self._load_unlocked()
            if "store" in raw_obj and isinstance(raw_obj["store"], dict):
                incoming = raw_obj["store"]
                for k in ("schedules", "completedByDate", "trackedTimeByDate", "dayLogs", "todos", "habits", "habitLogs", "categories"):
                    if k in incoming:
                        store[k] = incoming[k]
            else:
                if isinstance(raw_obj.get("schedules"), dict):
                    for dk in DAY_KEYS:
                        if dk in raw_obj["schedules"]:
                            store["schedules"][dk] = raw_obj["schedules"][dk]
                for k in ("todos", "habits", "habitLogs"):
                    if k in raw_obj:
                        store[k] = raw_obj[k]
            self._save_unlocked(store)

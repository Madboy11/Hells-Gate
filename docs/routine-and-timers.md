# Routine, Habits & Focus Chronometer

**Routine & Habits** (`#routine`, [`src/hellgate/schedule.py`](../src/hellgate/schedule.py)) and the **Focus Chronometer** ([`src/hellgate/linux_ryoku.py`](../src/hellgate/linux_ryoku.py)) track daily time blocks, weekly recurring plans, habits, to-dos, and deep-work focus blocks inside a portable `schedule-store.json` datastore.

---

## 1. Focus Chronometer (`#overview` & Sidebar Rail)

Displayed both prominently on **Command Overview** and persistently in the bottom-left sidebar rail:

- **Presets:** One-click `15m`, `25m`, `50m`, and `90m` sessions alongside the 60-tick SVG dial.
- **Controls (`POST /api/focus`):** **Start**, **Pause**, **Reset**, **Skip**, **Log 15m**, **Undo**, and **Focus Guard** toggle (locks break notifications/status across integrated tools).
- **Telemetry:** Tracks `Focus today` minutes, completed blocks, and active daily streak cleanly across sessions.
- **Optional Linux Ryoku Bar Sync (`linux_ryoku.py`):** When running under a Ryoku desktop shell on Linux, Hell'sGate synchronizes active countdown, pause state, and completion status cleanly with the external Ryoku status bar (`gate-focus`). Disable anytime via `HELLGATE_DISABLE_RYOKU=1`.

---

## 2. Weekly Schedule (`mon`–`sun`) & Bulk Parser

Plan every day of the week cleanly (`ScheduleStore`):

- **Time-Range & Category Parsing (`parse_bulk_text`, `infer_category`):** Add lines such as `08:30-10:00 Study: Graph Theory #deepwork` — Hell'sGate automatically parses start/end slots, sorts tasks chronologically (`sort_tasks_by_start_time`), infers categories, and supports weekly recurrence tags.
- **Routine Actions (`POST /api/schedule/task`, `/api/schedule/day`, `/api/schedule/template`):**
  - Check off blocks cleanly or log spent duration (`log_task_time`).
  - Park/restore day blocks, edit specific task scopes (`this day` vs `template`), or apply reusable schedule templates (`build_template_schedules`).
- **Stopwatch Mode (`POST /api/schedule/stopwatch`):** Attach live stopwatch timers directly to routine tasks.

---

## 3. To-Dos, Weekly Habits & Time Audit

- **Pinned To-Dos (`POST /api/todos`):** Maintain actionable backlog tasks and pin priority items directly onto **Overview -> Current directive & pinned to-dos**.
- **Weekly Habits (`POST /api/habits`):** Set weekly target counts (e.g., `Deep Focus 5/wk`, `Revision 6/wk`) and track streaks (`calculate_habit_stats`).
- **Execution History & Time Audit (`POST /api/schedule/history-edit`):** Inspect multi-day/week completion percentages, edit historical entries cleanly, and inspect hours invested by category (`build_task_time_audit`).

---

## 4. Backup Export & Restore

Export your complete routine, template, to-do, and habit dataset cleanly as JSON (`GET /api/schedule/export`) or restore from a backup (`POST /api/schedule/import`). If migrating from legacy Linux `gate-studio`, `hellsgate migrate` imports your existing `schedule-store.json` automatically.

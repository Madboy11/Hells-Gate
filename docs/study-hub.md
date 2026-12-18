# Study Hub & AI Syllabus Engine

The **Study Hub** (`#study`, [`src/hellgate/study.py`](../src/hellgate/study.py)) organizes structured learning tracks (`pathways` -> `pathway_units` -> `pathway_topics`) in SQLite alongside built-in AI tutoring, PYQ/quiz generation, solution grading, and optional Markdown roadmap export.

<img src="media/study-hub.png" alt="Hell'sGate Study Hub showing structured syllabus pathways" width="100%" />

---

## 1. Clean Start & Interactive Syllabus Onboarding

Fresh installations launch with a completely **clean Study Hub** (zero preloaded personal exam tracks or clutter) so every user curates only their own roadmaps:

- Click **`+ Drop syllabus`** or **`Try sample template`** right from the Study Hub empty state to preview and customize units, chapters, and descriptions in seconds.
- Real-time unit completion bars synchronize directly with the **Mastery horizon** chart on **Overview** (clicking any section column jumps straight to that unit).
- Press `/` inside Study Hub to filter units or topics instantly, **Expand all** / **Collapse all** sections, or click **Learn** / **Quiz** right beside any topic.
- Manage, reset, or remove pathways cleanly anytime via `POST /api/study/pathway/reset` or `POST /api/study/pathway/delete` (`StudyManager.delete_pathway`).

---

## 2. Drop-Syllabus: Turn Any Subject Outline Into a Trackable Roadmap

Click **`+ Drop syllabus`** on **Overview** or inside **Study Hub** (`#study`) to build any exam curriculum, university course, engineering track, or certification roadmap:

1. **Title & Metadata:** Give the pathway a title (e.g., *Distributed Systems*, *OS Internals*, *Linear Algebra*), category badge (`exam`, `engineering`, `course`, `skill`), optional target date, and optional description.
2. **Drop Raw Syllabus Input:** Paste units, modules, numbered chapters, Markdown headings, bullet lists, or `Topic: details` lines.
3. **Choose Structuring Engine (`POST /api/study/pathways/generate`):**
   - **Auto (Routed Agent / External Key):** Dispatches a structured JSON extraction prompt through whatever target is bound to **`pathway_builder`** inside the **Task Routing Matrix** (`agy`, `opencode`, `claude`, `codex`, or `Gemini`/`OpenAI`/`Anthropic`/`OpenRouter`), falling back smoothly if needed.
   - **Explicit Override:** Pick any connected agent CLI, saved External API Key, or **Offline Deterministic Parser** directly before generating.
   - **Zero-Token Offline Parser (`parse_outline_text`):** Recognizes Markdown headings (`#`, `##`), `Unit N:` / `Module N:` headers, numbered outlines (`1.`, `1.1`), and bullet lists cleanly without external API calls.
4. **Editable Preview & Save (`POST /api/study/pathways/save`):** Review and adjust units, titles, or topics interactively before saving cleanly into SQLite.

---

## 3. Two-Way Obsidian / Markdown Sync

When **`Auto-export study pathways to Markdown checklists`** (`syncPathwaysToMarkdown`, enabled by default in **Settings**) is active:

- Exporting or toggling topic checkboxes writes/updates a structured Markdown checklist file inside your default registered workspace (`<workspace>/pathways/<slug>.md`) using atomic writes (`atomic_write_text`).
- You can inspect, search, or link generated roadmaps inside **Notes & Inbox** or open them directly in Obsidian (`[[pathways/...]]`).

---

## 4. Per-Pathway AI Study Tabs

Inside Study Hub, switch across four focused subviews for the currently selected pathway:

| Subview | Purpose | HTTP Route | Task Route Slot |
|---|---|---|---|
| **Syllabus checklist** | Topic checkboxes, search (`/`), **Learn** & **Quiz** shortcuts | `POST /api/study/topic/toggle` | — |
| **AI tutor** | Interactive concept explanations, analogies, edge cases & worked examples | `POST /api/tutor` | `tutor` |
| **Quiz & PYQ generator** | Generates difficulty-adjusted MCQ / MSQ / NAT practice sets | `POST /api/generate-pyq` | `quiz_pyq` |
| **Solution grader** | Evaluates uploaded/typed solutions and logs conceptual gaps | `POST /api/check-solution` | `solution_grader` |

- Actions targeting CLI agents run asynchronously under the backend **`JobRunner`**, streaming live status into the **Overview** job log strip.
- You can also log study progress notes cleanly to your daily study log via `POST /api/log-study`.

---

## CLI Shortcut

```bash
# List all saved pathways, unit counts, and completion percentages
hellsgate study list
```

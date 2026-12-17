---
name: self-learning
description: Procedure for capturing repeatable multi-step workflows as reusable skills and updating existing skills or rules whenever mistakes, edge cases, or user corrections occur. Activate before creating or updating any customization across AI agent skill folders (`~/.agents/skills/`, `~/.gemini/config/skills/`, `~/.claude/skills/`, `~/.codex/skills/`).
---

# Self-Learning Skill Maintenance

Use this skill whenever:
- A task produced a repeatable multi-step workflow worth automating or standardizing.
- A tool call, script, API, or assumption failed and you discovered the real root cause.
- The user corrected your behavior, preference, or output.
- An existing skill proved incomplete, outdated, or misleading.

## 1. Decide: Update Existing vs. Create New

1. Check existing skills in `~/.gemini/config/skills/` and workspace `.agents/skills/` (never overwrite built-in skills under `~/.gemini/antigravity-cli/builtin/` or installed third-party plugin directories).
2. **Prefer updating an existing skill** if the workflow or pitfall belongs to the same domain.
3. **Rule vs. Skill:**
   - Save **short cross-cutting invariants** (style, tool constraints, user preferences) in `~/.gemini/config/rules/<topic>.md` (`trigger: always_on` or `model_decision`).
   - Save **multi-step procedures, checklists, and troubleshooting steps** in `~/.gemini/config/skills/<kebab-case-name>/SKILL.md`.
4. **Filter out noise:** Skip one-off trivial tasks (typos, single status checks, simple `git push`) to preserve the 20,000-token customization budget.

## 2. Authoring & Schema Standards

- **Skill location:** `~/.gemini/config/skills/<skill-name>/SKILL.md` (unless workspace-scoped `.agents/skills/` is requested).
- **Frontmatter (required):**
  - `name`: lowercase kebab-case matching the folder name (`<= 64` chars).
  - `description`: third-person summary stating **what** it does and **when** to trigger (`<= 1,024` chars).
- **Size & progressive disclosure:** Keep `SKILL.md` concise (under 500 lines and well under 24,000 bytes). Offload lengthy templates or scripts into `references/`, `scripts/`, or `examples/` inside the skill folder and link to them relatively.
- **Fact-only lessons:** Record only verified commands, paths, API flags, and pitfalls directly observed to work in this session. Never include secrets, tokens, or `.env` values.

## 3. Mistake-to-Skill Update Checklist

When fixing a mistake or user correction:
1. Identify the exact wrong assumption or failure mode (e.g., "used X flag which fails on Y; use Z instead").
2. Open the relevant `SKILL.md` (or create one if this is a repeatable workflow).
3. Add or refine:
   - The corrected step in the main workflow so future runs succeed on the first try.
   - A concise bullet under `## Pitfalls & Verified Fixes` explaining the symptom, root cause, and fix.
4. Keep existing accurate instructions intact; replace outdated steps rather than appending contradictory notes.

## 4. Verification

After creating or updating any rule or skill:
- Confirm valid YAML frontmatter (`name` + `description` for skills; `trigger` + `description` for `rules/*.md`, using `always_on` / `model_decision` / `glob` / `manual` in snake_case).
- Confirm file size is well below `24,000` bytes.
- Mention the updated/created file path and summary in the final response to the user.

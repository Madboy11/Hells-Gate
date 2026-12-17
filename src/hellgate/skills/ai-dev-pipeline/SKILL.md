---
name: ai-dev-pipeline
description: End-to-end agentic AI software development pipeline from discovery and scaffolding through SOLID/OWASP/A11Y quality gates, 5 specialized agent roles, CI/CD, and Obsidian Agent-Memory logging. Use when starting a new software project, scaffolding a repository, setting up engineering standards, or running a structured multi-agent build workflow.
---

# Agentic AI Development Pipeline

A 7-stage engineering pipeline combining structured specs, anti-hallucination reference pinning, automated quality gates, independent QA verification, and cross-session Obsidian logging.

## Pipeline Overview

| Stage | Goal | Key Artifacts / Commands |
|---|---|---|
| **0. Discovery & PRD** | Resolve ambiguity before coding (`grill-me` → `prd-creator`) | `PRD.md` (goals, flows, non-goals, acceptance criteria) |
| **1. Foundation & Docs** | Clean workspace + core agent brain + Obsidian project log | `AGENTS.md`, `MEMORY.md`, `DECISIONS.md`, `WORKFLOWS.md`, `Agent-Memory/logs/projects/<Project>.md` |
| **2. Tools & Reference Audit** | Audit real CLIs/MCPs/skills; pin verified docs locally | `references/` (official API specs, DB schemas, SDK docs) |
| **3. Quality & Security Gates** | Wire automated checks before writing product features | `lint`, `typecheck`, `test`, `build`, `security-audit` scripts + CI |
| **4. 5-Role Agent Execution** | Modular builds with explicit handoffs & independent QA | Design → Architect → Developer → QA (fresh context) → Deploy |
| **5. Pre-Code / Pre-Ship Validation** | Verify scaffold, secrets hygiene, and gates pass | `python3 ~/.gemini/config/skills/ai-dev-pipeline/scripts/scaffold.py validate <dir>` |
| **6. Post-Task Logging & Learning** | Persist work logs & technical lessons across sessions | `Agent-Memory/logs/YYYY-MM-DD.md`, `Agent-Memory/logs/projects/<Project>.md`, `DECISIONS.md` |

## Stage 0 — Discovery & PRD
- For ambiguous or non-trivial ideas, run `grill-me` first to stress-test requirements, data boundaries, auth, and edge cases.
- Write `PRD.md` (use `prd-creator` when useful) with: problem statement, user roles, core flows, non-goals, data/API boundary summary, and testable acceptance criteria.

## Stage 1 — Project Foundation & Core Docs
- Initialize project in a clean workspace (e.g. `~/Projects/<ProjectName>`, avoiding `~/Downloads/` for real repos) with `git init`, `.gitignore` (excluding `.env*`, keys, build artifacts), and `.env.example`.
- Bootstrap the 4 core docs + `./references/` + Obsidian project log with one command:
  ```bash
  python3 ~/.gemini/config/skills/ai-dev-pipeline/scripts/scaffold.py init <project-dir> --name "<ProjectName>"
  ```
- Keep each doc single-purpose:
  - `AGENTS.md` (<150 lines): stack, exact test/lint/build commands, SOLID/OWASP/A11Y rules, hard prohibitions.
  - `MEMORY.md`: repo-specific architecture map, environment quirks, key entry points.
  - `DECISIONS.md`: numbered Architecture Decision Records (`ADR-001`, context, options, trade-offs, outcome).
  - `WORKFLOWS.md`: branching (`feature/*` → PR/checks → `dev`/`main`), testing, debugging, and release steps.

## Stage 2 — Tools, Skills & `./references/` Audit
- Run `python3 ~/.gemini/config/skills/ai-dev-pipeline/scripts/scaffold.py audit <project-dir>` to inventory **actually installed** local CLIs (`git`, `gh`, `node`, `npm`, `python3`, `uv`, `pytest`, `docker`, etc.), active MCP servers (`clerk_clerk`, `supabase`, `rea`), and matching skills (`~/.gemini/config/skills/`).
- Download or record verified library docs, API contracts, and schemas in `./references/` before coding so agents cite exact verified behavior instead of guessing.

## Stage 3 — Non-Negotiable Quality, Security & A11Y Gates
- **Architecture (SOLID & Clean Code):** Single-responsibility modules, dependency inversion at I/O boundaries, shallow nesting, early returns, no duplicated logic.
- **Security (OWASP):** Schema-validate all external inputs, parameterized queries/ORM only, enforce authN/authZ on every protected handler, zero hardcoded secrets, run dependency audit (`npm audit` / `pip-audit`).
- **Accessibility & UI (`A11Y` + `unslop`):** Semantic landmarks/headings, keyboard-reachable controls with visible focus rings, WCAG AA contrast, form labels/error announcements, zero generic AI-slop styling.
- **Automated Gate:** Every PR/milestone must pass `lint`, `typecheck`, `test`, `build`, and `security-audit`.

## Stage 4 — 5-Role Multi-Agent Execution & Handoffs

Use `invoke_subagent` / `run_workflow` (or `opencode`) with strict separation between builders and verifiers:

1. **Design (`Product & UX`)** — Owns `PRD.md`, screen/user flows, design tokens, and A11Y checklist (`grill-me`, `prd-creator`, `unslop`).
2. **Architecture (`Systems & Data`)** — Owns DB schema, API contracts, module layout, `./references/`, and `DECISIONS.md` ADRs. *Gate: no implementation starts until contracts & ADRs are written.*
3. **Development (`Implementer`)** — Implements features on `feature/*` branches with unit/integration tests, strict types, and zero unrelated refactors.
4. **QA (`Independent Verifier & Security`)** — Runs in a **fresh subagent context** (never self-approved by the author). Reviews diff against `PRD.md` + `DECISIONS.md`, audits OWASP/A11Y, and executes the full test/lint/typecheck/build suite. *Has veto power until all checks pass.*
5. **Deployment (`Release & Ops`)** — Owns CI/CD (`.github/workflows/`), env separation, staging/preview smoke tests, rollback plan, and release notes.

## Stage 5 — Validation Gate
Before writing feature code (and before shipping), run:
```bash
python3 ~/.gemini/config/skills/ai-dev-pipeline/scripts/scaffold.py validate <project-dir>
```
Checks git initialization, `.gitignore` secret hygiene, required core docs, `./references/`, test/lint/CI wiring, and Obsidian project changelog registration.

## Stage 6 — Post-Task Logging & Self-Learning
- Append every meaningful work session to `<Obsidian-Vault>/Agent-Memory/logs/YYYY-MM-DD.md` and `<Obsidian-Vault>/Agent-Memory/logs/projects/<ProjectName>.md`.
- Record technical trade-offs in `DECISIONS.md` and capture repeatable workflow lessons via `self-learning`.

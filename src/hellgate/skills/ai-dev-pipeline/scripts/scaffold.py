#!/usr/bin/env python3
"""
scaffold.py — Initialize, audit tools/skills/MCPs, and validate projects
following the ai-dev-pipeline standard.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import date

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TMPL_DIR = os.path.join(SKILL_DIR, "templates")
OBSIDIAN_ROOT = os.environ.get("OBSIDIAN_VAULT_ROOT", os.path.expanduser("~/Documents/Obsidian Vault"))
PROJ_LOG_DIR = os.path.join(OBSIDIAN_ROOT, "Agent-Memory", "logs", "projects")

CORE_FILES = ["AGENTS.md", "MEMORY.md", "DECISIONS.md", "WORKFLOWS.md"]

TOOL_CANDIDATES = [
    "git", "gh", "node", "npm", "pnpm", "bun", "tsc", "eslint", "prettier",
    "python3", "uv", "pytest", "ruff", "mypy", "docker", "playwright",
]


def slugify(name: str) -> str:
    s = re.sub(r"[^A-Za-z0-9._-]+", "-", name.strip()).strip("-")
    return s or "Project"


def render_template(tmpl_name: str, project_name: str, slug: str) -> str:
    with open(os.path.join(TMPL_DIR, tmpl_name), encoding="utf-8") as handle:
        src = handle.read()
    today = date.today().isoformat()
    return (
        src.replace("{{PROJECT_NAME}}", project_name)
        .replace("{{PROJECT_SLUG}}", slug)
        .replace("{{DATE}}", today)
    )


def ensure_obsidian_project_log(project_dir: str, project_name: str, slug: str) -> str:
    os.makedirs(PROJ_LOG_DIR, exist_ok=True)
    log_path = os.path.join(PROJ_LOG_DIR, f"{slug}.md")
    if not os.path.exists(log_path):
        today = date.today().isoformat()
        content = f"""---
created: {today}
updated: {today}
vault: Agent-Memory
type: project-changelog
project: {project_name}
tags: [agent-log, project-changelog]
---
# Project Changelog — {project_name}

- **Repository / Path:** `{os.path.abspath(project_dir)}`
- **Related Project Note:** `[[Projects/active/{slug}]]`

## Change History

### {today} — Initial Scaffold
- Initialized project workspace via `ai-dev-pipeline` (`AGENTS.md`, `MEMORY.md`, `DECISIONS.md`, `WORKFLOWS.md`, `references/`).
"""
        with open(log_path, "w", encoding="utf-8") as f:
            f.write(content)
    return log_path


def cmd_init(args):
    pdir = os.path.abspath(args.path)
    name = args.name or os.path.basename(pdir)
    slug = slugify(name)
    os.makedirs(pdir, exist_ok=True)
    os.makedirs(os.path.join(pdir, "references"), exist_ok=True)

    # Git init if needed
    if not os.path.isdir(os.path.join(pdir, ".git")) and shutil.which("git"):
        subprocess.run(["git", "init", "-b", "main"], cwd=pdir, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)

    # .gitignore
    gi_path = os.path.join(pdir, ".gitignore")
    if not os.path.exists(gi_path):
        with open(gi_path, "w", encoding="utf-8") as f:
            f.write(".env\n.env.*\n!.env.example\nnode_modules/\n.venv/\n__pycache__/\ndist/\nbuild/\n.DS_Store\n")

    # .env.example
    env_ex = os.path.join(pdir, ".env.example")
    if not os.path.exists(env_ex):
        with open(env_ex, "w", encoding="utf-8") as f:
            f.write("# Copy to .env and fill real values (never commit .env)\n")

    # Core markdown brain
    for fname in CORE_FILES:
        out_p = os.path.join(pdir, fname)
        if not os.path.exists(out_p) or args.force:
            with open(out_p, "w", encoding="utf-8") as f:
                f.write(render_template(fname + ".tmpl", name, slug))

    # references/README.md
    ref_readme = os.path.join(pdir, "references", "README.md")
    if not os.path.exists(ref_readme):
        with open(ref_readme, "w", encoding="utf-8") as f:
            f.write(f"# Verified References — {name}\n\nStore pinned official API docs, database schemas, and SDK contracts here so agents never rely on stale or guessed behavior.\n")

    # PRD.md stub
    prd_p = os.path.join(pdir, "PRD.md")
    if not os.path.exists(prd_p):
        with open(prd_p, "w", encoding="utf-8") as f:
            f.write(f"# PRD — {name}\n\n## 1. Problem & Goal\n- \n\n## 2. Users & Core Flows\n- \n\n## 3. Non-Goals (Out of Scope)\n- \n\n## 4. Acceptance Criteria (Verifiable)\n- [ ] \n")

    log_path = ensure_obsidian_project_log(pdir, name, slug)
    print(f"[ok] Initialized {pdir}")
    print(f"[ok] Obsidian project changelog: {log_path}")


def gather_audit() -> dict:
    tools = {t: shutil.which(t) for t in TOOL_CANDIDATES if shutil.which(t)}
    mcp_dir = os.path.expanduser("~/.gemini/antigravity-cli/mcp")
    mcps = sorted(os.listdir(mcp_dir)) if os.path.isdir(mcp_dir) else []
    skills = []
    for base in (os.path.expanduser("~/.gemini/config/skills"), os.path.expanduser("~/.agents/skills")):
        if os.path.isdir(base):
            for entry in sorted(os.listdir(base)):
                if os.path.exists(os.path.join(base, entry, "SKILL.md")):
                    skills.append(entry)
    return {"tools": tools, "mcps": mcps, "skills_count": len(set(skills)), "skills": sorted(set(skills))}


def cmd_audit(args):
    pdir = os.path.abspath(args.path)
    info = gather_audit()
    print("=== Installed CLIs ===")
    for k, v in info["tools"].items():
        print(f"  {k:<12} {v}")
    print("=== Configured MCP Servers ===")
    print(" ", ", ".join(info["mcps"]) or "none")
    print(f"=== Available Local Skills ({info['skills_count']}) ===")
    print(" ", ", ".join(info["skills"][:25]) + (" ..." if info["skills_count"] > 25 else ""))
    if os.path.isdir(os.path.join(pdir, "references")):
        refs = [f for f in os.listdir(os.path.join(pdir, "references")) if not f.startswith(".")]
        print(f"=== Repo ./references/ ({len(refs)} files) ===")
        for r in sorted(refs):
            print(" ", r)


def cmd_validate(args):
    pdir = os.path.abspath(args.path)
    name = args.name or os.path.basename(pdir)
    slug = slugify(name)
    failures = []
    warnings = []

    if not os.path.isdir(pdir):
        print(f"[FAIL] Directory does not exist: {pdir}")
        sys.exit(1)

    # 1. Git & secrets hygiene
    if not os.path.isdir(os.path.join(pdir, ".git")):
        warnings.append("Missing .git repository (run: git init)")
    gi = os.path.join(pdir, ".gitignore")
    if not os.path.isfile(gi):
        failures.append("Missing .gitignore")
    else:
        with open(gi, encoding="utf-8", errors="ignore") as handle:
            gi_txt = handle.read()
        if ".env" not in gi_txt:
            failures.append(".gitignore does not exclude .env files")

    # 2. Core docs + PRD
    for f in CORE_FILES + ["PRD.md"]:
        fp = os.path.join(pdir, f)
        if not os.path.isfile(fp) or os.path.getsize(fp) < 20:
            failures.append(f"Missing or empty {f}")

    # 3. References dir
    ref_dir = os.path.join(pdir, "references")
    if not os.path.isdir(ref_dir):
        failures.append("Missing ./references/ directory")

    # 4. Quality gates present in package.json or pyproject.toml or Makefile
    has_gate = False
    pkg_json = os.path.join(pdir, "package.json")
    if os.path.isfile(pkg_json):
        try:
            with open(pkg_json, encoding="utf-8") as handle:
                scripts = json.load(handle).get("scripts", {})
            if any(k in scripts for k in ("test", "lint", "typecheck", "check")):
                has_gate = True
            else:
                warnings.append("package.json has no test/lint/typecheck scripts yet")
        except Exception:
            warnings.append("Could not parse package.json")
    elif os.path.isfile(os.path.join(pdir, "pyproject.toml")) or os.path.isfile(os.path.join(pdir, "Makefile")):
        has_gate = True
    if not has_gate and not os.path.isfile(pkg_json):
        warnings.append("No package.json / pyproject.toml / Makefile detected yet (wire tests & lint before feature code)")

    # 5. Obsidian project changelog
    proj_log = os.path.join(PROJ_LOG_DIR, f"{slug}.md")
    if not os.path.isfile(proj_log):
        warnings.append(f"Missing Obsidian project changelog at {proj_log}")

    for w in warnings:
        print(f"[WARN] {w}")
    for f in failures:
        print(f"[FAIL] {f}")

    if failures:
        print(f"\nValidation FAILED ({len(failures)} error(s), {len(warnings)} warning(s)).")
        sys.exit(1)
    print(f"\nValidation PASSED ({len(warnings)} warning(s)). Ready for development.")


def main():
    ap = argparse.ArgumentParser(description="AI Development Pipeline scaffold & validator")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="Scaffold project documentation, references/, gitignore, and Obsidian changelog")
    p_init.add_argument("path", help="Project directory path")
    p_init.add_argument("--name", help="Human-readable project name")
    p_init.add_argument("--force", action="store_true", help="Overwrite existing core docs")
    p_init.set_defaults(func=cmd_init)

    p_aud = sub.add_parser("audit", help="Audit installed tools, MCP servers, skills, and ./references/")
    p_aud.add_argument("path", nargs="?", default=".", help="Project directory path")
    p_aud.set_defaults(func=cmd_audit)

    p_val = sub.add_parser("validate", help="Validate project scaffold & quality gates")
    p_val.add_argument("path", nargs="?", default=".", help="Project directory path")
    p_val.add_argument("--name", help="Project name (for Obsidian changelog lookup)")
    p_val.set_defaults(func=cmd_validate)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()

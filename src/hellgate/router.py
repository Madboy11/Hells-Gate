"""Task Routing Matrix resolver dispatching prompts to connected agents or external API keys."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from .keys import ExternalKeyManager
from .platforms import PlatformManager


class TaskRouter:
    """Resolves workflow slots to either a connected Agentic CLI or an External API Key."""

    def __init__(self, platforms: PlatformManager, keys: ExternalKeyManager) -> None:
        self.platforms = platforms
        self.keys = keys

    def resolve_target(self, task_key: str, override: dict[str, Any] | None = None) -> dict[str, Any]:
        if override and override.get("targetType") and override.get("targetId"):
            return {
                "taskKey": task_key,
                "targetType": str(override["targetType"]).strip().lower(),
                "targetId": str(override["targetId"]).strip(),
                "accountName": str(override.get("accountName") or "").strip(),
                "model": str(override.get("model") or "").strip(),
            }
        route = self.keys.get_route(task_key)
        if not route:
            raise ValueError(f"Unknown workflow slot '{task_key}'.")
        return route

    def execute_text(
        self,
        task_key: str,
        prompt: str,
        *,
        override: dict[str, Any] | None = None,
        cwd: Path | str | None = None,
        timeout: int = 180,
    ) -> tuple[str, dict[str, Any]]:
        """Execute a headless text prompt using the configured API key or connected agent CLI."""
        target = self.resolve_target(task_key, override)
        ttype = target["targetType"]
        tid = target["targetId"]

        if ttype == "key":
            reply = self.keys.call_llm(tid, prompt, model_override=target.get("model", ""), timeout=timeout)
            return reply, target

        if ttype == "agent":
            reply = self.platforms.run_headless(
                tid,
                prompt,
                account_name=target.get("accountName", ""),
                cwd=cwd,
                timeout=timeout,
            )
            return reply, target

        raise ValueError(f"Route '{task_key}' is set to local tool '{tid}' and does not accept generic prompts.")

    def launch_interactive(
        self,
        task_key: str,
        prompt: str,
        *,
        title: str,
        cwd: Path | str | None = None,
        override: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Launch an interactive terminal session for a workflow task via a connected agent platform."""
        target = self.resolve_target(task_key, override)
        if target["targetType"] != "agent":
            raise ValueError(
                f"Interactive terminal sessions require an agent CLI route (slot '{task_key}' is bound to {target['targetType']}:{target['targetId']})."
            )
        return self.platforms.launch_terminal_session(
            target["targetId"],
            account_name=target.get("accountName", ""),
            prompt=prompt,
            cwd=cwd,
            title=title,
        )

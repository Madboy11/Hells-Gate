"""External API Key Vault, LLM provider callers, and Task Routing Matrix."""
from __future__ import annotations

import json
import re
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from .db import Database, utc_iso
from .secrets import SecretStore, mask_secret

PROVIDERS: dict[str, dict[str, Any]] = {
    "gemini": {
        "label": "Google Gemini (AI Studio)",
        "base_url": "https://generativelanguage.googleapis.com/v1beta",
        "default_model": "gemini-2.5-flash",
        "models": ["gemini-2.5-flash", "gemini-2.5-pro", "gemini-2.0-flash"],
    },
    "openai": {
        "label": "OpenAI",
        "base_url": "https://api.openai.com/v1",
        "default_model": "gpt-4o-mini",
        "models": ["gpt-4o-mini", "gpt-4o", "o3-mini"],
    },
    "anthropic": {
        "label": "Anthropic (Claude)",
        "base_url": "https://api.anthropic.com/v1",
        "default_model": "claude-3-5-sonnet-latest",
        "models": ["claude-3-5-sonnet-latest", "claude-3-5-haiku-latest"],
    },
    "openrouter": {
        "label": "OpenRouter",
        "base_url": "https://openrouter.ai/api/v1",
        "default_model": "google/gemini-2.5-flash",
        "models": ["google/gemini-2.5-flash", "anthropic/claude-3.5-sonnet", "openai/gpt-4o-mini"],
    },
    "openai-compatible": {
        "label": "Custom OpenAI-Compatible",
        "base_url": "",
        "default_model": "",
        "models": [],
    },
}


def _slug_id(raw: str, prefix: str = "key") -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9._-]+", "-", (raw or "").strip().lower()).strip("-.")
    if not cleaned:
        raise ValueError("Identifier cannot be empty.")
    return cleaned[:48]


def _validate_base_url(url: str, *, required: bool = False) -> str:
    clean = (url or "").strip().rstrip("/")
    if not clean:
        if required:
            raise ValueError("Base URL is required for custom OpenAI-compatible provider.")
        return ""
    parsed = urllib.parse.urlparse(clean)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("Base URL must be a valid http:// or https:// URL.")
    return clean


class ExternalKeyManager:
    """Manages named external API keys (with masked output) and workflow task routing."""

    def __init__(self, db: Database, secrets: SecretStore) -> None:
        self.db = db
        self.secrets = secrets

    def list_keys(self) -> list[dict[str, Any]]:
        with self.db.connect() as conn:
            rows = conn.execute(
                "SELECT id, label, provider, base_url, default_model, masked_preview, backend, enabled, created_at "
                "FROM external_keys ORDER BY created_at ASC, id ASC"
            ).fetchall()
        return [
            {
                "id": r["id"],
                "label": r["label"],
                "provider": r["provider"],
                "providerLabel": PROVIDERS.get(r["provider"], {}).get("label", r["provider"]),
                "baseUrl": r["base_url"],
                "defaultModel": r["default_model"],
                "maskedPreview": r["masked_preview"],
                "backend": r["backend"],
                "enabled": bool(r["enabled"]),
                "createdAt": r["created_at"],
            }
            for r in rows
        ]

    def get_key_meta(self, key_id: str) -> dict[str, Any] | None:
        with self.db.connect() as conn:
            r = conn.execute("SELECT * FROM external_keys WHERE id = ?", (key_id,)).fetchone()
        return dict(r) if r else None

    def save_key(
        self,
        *,
        key_id: str = "",
        label: str,
        provider: str,
        secret: str = "",
        base_url: str = "",
        default_model: str = "",
        enabled: bool = True,
    ) -> dict[str, Any]:
        prov = (provider or "").strip().lower()
        if prov not in PROVIDERS:
            raise ValueError(f"Unsupported provider '{provider}'. Choose one of: {', '.join(PROVIDERS)}")
        clean_label = (label or "").strip()
        if not clean_label:
            raise ValueError("Key label is required.")
        kid = _slug_id(key_id or clean_label)
        burl = _validate_base_url(base_url, required=(prov == "openai-compatible")) or PROVIDERS[prov]["base_url"]
        model = (default_model or "").strip() or PROVIDERS[prov]["default_model"]

        existing = self.get_key_meta(kid)
        now = utc_iso()
        if secret.strip():
            backend = self.secrets.set_secret(kid, secret.strip())
            preview = mask_secret(secret.strip())
        elif existing:
            backend = existing["backend"]
            preview = existing["masked_preview"]
        else:
            raise ValueError("API key secret is required when creating a new key.")

        with self.db.connect() as conn:
            conn.execute(
                """
                INSERT INTO external_keys
                (id, label, provider, base_url, default_model, masked_preview, backend, enabled, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    label = excluded.label,
                    provider = excluded.provider,
                    base_url = excluded.base_url,
                    default_model = excluded.default_model,
                    masked_preview = excluded.masked_preview,
                    backend = excluded.backend,
                    enabled = excluded.enabled
                """,
                (kid, clean_label, prov, burl, model, preview, backend, int(bool(enabled)), now),
            )
        return next(k for k in self.list_keys() if k["id"] == kid)

    def toggle_key(self, key_id: str, enabled: bool) -> dict[str, Any]:
        with self.db.connect() as conn:
            cur = conn.execute("UPDATE external_keys SET enabled = ? WHERE id = ?", (int(bool(enabled)), key_id))
            if cur.rowcount == 0:
                raise ValueError(f"API key not found: {key_id}")
        return next(k for k in self.list_keys() if k["id"] == key_id)

    def delete_key(self, key_id: str) -> None:
        self.secrets.delete_secret(key_id)
        with self.db.connect() as conn:
            conn.execute("DELETE FROM external_keys WHERE id = ?", (key_id,))
            conn.execute(
                "UPDATE task_routes SET target_type = 'agent', target_id = 'agy', model = '', updated_at = ? "
                "WHERE target_type = 'key' AND target_id = ?",
                (utc_iso(), key_id),
            )

    def call_llm(self, key_id: str, prompt: str, *, model_override: str = "", timeout: int = 90) -> str:
        """Execute a single prompt directly through a saved external API key."""
        meta = self.get_key_meta(key_id)
        if not meta:
            raise ValueError(f"External API key not found: {key_id}")
        if not meta.get("enabled"):
            raise ValueError(f"External API key '{meta['label']}' is currently disabled.")
        secret = self.secrets.get_secret(key_id)
        if not secret:
            raise ValueError(f"Missing secret for API key '{meta['label']}'.")

        prov = meta["provider"]
        base_url = (meta.get("base_url") or PROVIDERS.get(prov, {}).get("base_url") or "").rstrip("/")
        model = (model_override or meta.get("default_model") or PROVIDERS.get(prov, {}).get("default_model") or "").strip()
        if not model:
            raise ValueError(f"No model configured for external API key '{meta['label']}'.")

        if prov == "gemini":
            url = f"{base_url}/models/{urllib.parse.quote(model)}:generateContent"
            headers = {"Content-Type": "application/json", "x-goog-api-key": secret}
            payload = {"contents": [{"role": "user", "parts": [{"text": prompt}]}]}
            data = self._http_json(url, payload, headers, timeout=timeout)
            parts = ((data.get("candidates") or [{}])[0].get("content") or {}).get("parts") or []
            text = "\n".join(p.get("text", "") for p in parts if isinstance(p, dict)).strip()
            if not text:
                raise RuntimeError("Gemini returned an empty response.")
            return text

        if prov == "anthropic":
            url = f"{base_url}/messages"
            headers = {
                "Content-Type": "application/json",
                "x-api-key": secret,
                "anthropic-version": "2023-06-01",
            }
            payload = {"model": model, "max_tokens": 4096, "messages": [{"role": "user", "content": prompt}]}
            data = self._http_json(url, payload, headers, timeout=timeout)
            blocks = data.get("content") or []
            text = "\n".join(b.get("text", "") for b in blocks if isinstance(b, dict) and b.get("type") == "text").strip()
            if not text:
                raise RuntimeError("Anthropic returned an empty response.")
            return text

        # OpenAI / OpenRouter / Custom OpenAI-compatible
        url = f"{base_url}/chat/completions"
        headers = {"Content-Type": "application/json", "Authorization": f"Bearer {secret}"}
        payload = {"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.2}
        data = self._http_json(url, payload, headers, timeout=timeout)
        choices = data.get("choices") or []
        text = (((choices[0] or {}).get("message") or {}).get("content") or "").strip() if choices else ""
        if not text:
            raise RuntimeError(f"{prov} returned an empty response.")
        return text

    def _http_json(self, url: str, payload: dict[str, Any], headers: dict[str, str], *, timeout: int = 90) -> dict[str, Any]:
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", "ignore")[:220].replace("\n", " ")
            raise RuntimeError(f"Provider HTTP {exc.code}: {err_body}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"Provider network error: {exc.reason}") from exc

    def test_key(self, key_id: str) -> dict[str, Any]:
        reply = self.call_llm(key_id, "Reply with the exact word OK.", timeout=25)
        return {"ok": True, "reply": reply[:120]}

    def list_routes(self) -> list[dict[str, Any]]:
        with self.db.connect() as conn:
            rows = conn.execute("SELECT * FROM task_routes ORDER BY task_key ASC").fetchall()
        return [
            {
                "taskKey": r["task_key"],
                "label": r["label"],
                "description": r["description"],
                "targetType": r["target_type"],
                "targetId": r["target_id"],
                "accountName": r["account_name"],
                "model": r["model"],
                "updatedAt": r["updated_at"],
            }
            for r in rows
        ]

    def get_route(self, task_key: str) -> dict[str, Any] | None:
        with self.db.connect() as conn:
            r = conn.execute("SELECT * FROM task_routes WHERE task_key = ?", (task_key,)).fetchone()
        if not r:
            return None
        return {
            "taskKey": r["task_key"],
            "label": r["label"],
            "targetType": r["target_type"],
            "targetId": r["target_id"],
            "accountName": r["account_name"],
            "model": r["model"],
        }

    def set_route(
        self,
        *,
        task_key: str,
        target_type: str,
        target_id: str,
        account_name: str = "",
        model: str = "",
    ) -> dict[str, Any]:
        tt = (target_type or "").strip().lower()
        if tt not in ("agent", "key", "local"):
            raise ValueError("targetType must be 'agent', 'key', or 'local'.")
        tid = (target_id or "").strip()
        if not tid:
            raise ValueError("targetId is required.")
        with self.db.connect() as conn:
            cur = conn.execute(
                """
                UPDATE task_routes
                SET target_type = ?, target_id = ?, account_name = ?, model = ?, updated_at = ?
                WHERE task_key = ?
                """,
                (tt, tid, account_name.strip(), model.strip(), utc_iso(), task_key),
            )
            if cur.rowcount == 0:
                raise ValueError(f"Unknown task route slot: {task_key}")
        route = self.get_route(task_key)
        assert route is not None
        return route
